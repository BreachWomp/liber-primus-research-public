"""E140. Cross-page predictions from fixed E139 choices."""
import time
import numpy as np
from word_equality import groups
from mix_feedback import (DEPS as PRIOR,registered,load,sources,layouts,windows,language,transform,to_runes)

PLAN = 'experiments/mix_transfer_plan.json'
GATE = 'results/E139-mix-feedback-3247f35d48dc.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/mix_transfer.py']


def score(seq,cuts,rule,flags,lp,draws,seed):
    k,sign,a,b = rule
    p = transform(seq,flags[k],sign,[a,b])
    assert transform(p,flags[k],sign,[a,b],decrypt=False)==seq
    diff = np.diff([0]+seq)%29
    use = np.flatnonzero(diff[1:])+1
    ds = np.tile(diff,(draws+1,1))
    rng = np.random.default_rng(seed)
    ds[1:,use] = rng.permuted(ds[1:,use],axis=1)
    shifts = np.array([a,b])[flags[k]]
    state = 0
    values = np.zeros(len(ds))
    ends = set(cuts)
    for i,x in enumerate(ds.T):
        y = (sign*x+shifts[state])%29
        assert p[i]==y[0]
        values += lp[29 if not i or i in ends else state,y]
        state = y
    return dict(seed=seed,plain=to_runes(p),score=float(values[0]),mean=float(values[1:].mean())),values


def evaluate(data,rule,flags,lp,draws,base,deadline,truth=None):
    rows = {}
    total = np.zeros(draws+1)
    for j,(s,e) in data.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('Transfer')
        r,values = score(s,e,rule,flags,lp,draws,base+j)
        if truth is not None:
            assert r['plain']==to_runes(truth[j])
        total += values
        rows[j] = r
    return dict(rule=rule,recipients=rows,values=total.tolist(),p=float(np.mean(total>=total[0]-1e-8)))


def run():
    deadline = time.perf_counter()+177
    old = load(GATE)
    assert old['gate_passed']
    flags = old['flags']
    fixed = {int(k):v['rule'] for k,v in old['unknown']['pages'].items()}
    assert fixed[29]==[0,-1,27,3]
    pages = sources()
    lp = language()
    controls = []
    for i in [2,3]:
        data,truth = {},{}
        for j,p,_,e in windows(i):
            if 27<=j<=32 and j!=29:
                data[j] = transform(p,flags[0],-1,[27,3],decrypt=False),e
                truth[j] = p
        assert len(data)==5
        controls.append(evaluate(data,fixed[29],flags,lp,499,4014200+100*i,deadline,truth))
    gate = all(t['p']<=.01 for t in controls)
    out = dict(controls=controls,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        raw,_ = layouts(pages)
        trials = {}
        for name,_,ids in list(groups())[1:10]:
            chunk = {j:w for j,w in raw.items() if f'LP2-{j:02}' in ids}
            for anchor in chunk:
                assert anchor not in trials
                data = {j:w for j,w in chunk.items() if j!=anchor}
                trials[anchor] = evaluate(data,fixed[anchor],flags,lp,4999,4014100,deadline)
        assert len(trials)==55
        out['unknown'] = trials
    return out


if __name__=='__main__':
    registered('E140-mix-transfer',load(PLAN)|{'numpy':np.__version__},DEPS,run)
