"""E127. Test out-of-crib phase predictions under an explicit relaxation."""
import time
import random
from collections import defaultdict
import numpy as np
from word_equality import layouts, interior
from hold_gate import registered,inputs,sources,load,hold_transform,required_shifts
from hold_cribs import DEPS as PRIOR, samples, PHRASES
from liberprimus.hold_score import ratios

PLAN = 'experiments/hold_predict_plan.json'
CRIBS = 'results/E126-hold-cribs-ba80a717cf46.json'
DEPS = PRIOR+[PLAN,CRIBS,'experiments/hold_predict.py','src/liberprimus/hold_score.py']
TARGET = [3,0,2,18]


def tables(train):
    base = np.bincount([x for w in train for x in w],minlength=29)+1
    base = base/base.sum()
    table = defaultdict(lambda:29*base)
    for w in train:
        for i,x in enumerate(w):
            table[len(w),i][x] += 1
    return base,table


def trial(c,e,j,model,draws,seed,deadline):
    base,table = model
    prior = np.tile(base,(len(c),1))
    items = interior(c,e)
    for a,w in items:
        for i in range(len(w)):
            v = table[len(w),i]
            prior[a+i] = v/v.sum()
    key = required_shifts(TARGET,c[j:j+4])
    assert len(key)==3
    pinned = np.zeros(len(c),dtype=bool)
    for a,w in samples(items,PHRASES['OF THE']):
        pinned[a:a+4] = True
    assert pinned[j:j+4].all()
    rng = np.random.default_rng(seed)
    peaks = []
    for z in range(0,draws+1,250):
        if time.perf_counter()>deadline:
            raise TimeoutError('Phase prediction')
        b = min(250,draws+1-z)
        batch = np.tile(c,(b,1))
        batch[:,~pinned] = rng.permuted(batch[:,~pinned],axis=1)
        if not z:
            batch[0] = c
        scores = ratios(batch,prior,j,key,list(range(3,33)))
        if not z:
            row = scores[0]
        peaks.extend(scores.max(axis=1).tolist())
    high = sum(v>=peaks[0]-1e-8 for v in peaks[1:])
    assert np.isfinite(peaks).all()
    return dict(period=int(row.argmax())+3,start=j,key=key,score=peaks[0],
                curve=[float(v) if np.isfinite(v) else None for v in row],
                null=peaks[1:],seed=seed,exceed=high,p=(1+high)/(1+draws))


def run():
    deadline = time.perf_counter()+177
    cribs = load(CRIBS)
    assert cribs['gate_passed']
    train,s,ends = inputs()
    model = tables(train)
    controls = []
    for i,period in enumerate((5,8,13,19)):
        start = next(j for j in sorted(ends) if j>=500+13000*i and j+2 in ends and j+4 in ends
                     and j+1 not in ends and j+3 not in ends and s[j:j+4]==TARGET)
        p = s[start-100:start+150]
        e = [j for j in range(1,250) if j+start-100 in ends]+[250]
        rng = random.Random(3812700+i)
        key = [rng.randrange(29) for _ in range(period)]
        phase = -sum(x!=0 for x in p[:100])%period
        c,cursor = hold_transform(p,key,repeat=True,decrypt=False,start=phase)
        assert hold_transform(c,key,repeat=True,start=phase)==(p,cursor)
        rec = trial(c,e,100,model,199,3812800+i,deadline)
        rec.update(injected=period,offset=start)
        controls.append(rec)
    gate = sum(t['period']==t['injected'] and t['p']<=.05 for t in controls)>=2
    pages = sources()
    out = dict(controls=controls,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        data,_ = layouts(pages)
        out['unknown'] = {h['page']:trial(*data[h['page']],h['start'],model,1999,
                                         3812700+h['page'],deadline)
                          for h in cribs['cases']['OF THE']['hits']}
    return out


if __name__=='__main__':
    registered('E127-hold-predict',load(PLAN)|{'numpy':np.__version__},DEPS,run)
