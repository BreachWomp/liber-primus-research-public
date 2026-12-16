"""E124. Does the next modular difference fit an encrypted F?"""
from collections import defaultdict
import time
import numpy as np
from word_equality import layouts
from marker_scan import corpus,CORPUS
from hold_gate import DEPS as PRIOR, load, registered, windows, hold_transform, sources

PLAN = 'experiments/hold_delta_plan.json'
GATE = 'results/E123-hold-gate-6d8cc977047c.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/hold_delta.py']


def model():
    counts = defaultdict(lambda:np.zeros(30))
    for row in corpus():
        if row['chapter'] not in load(CORPUS)['training_chapters']:
            continue
        prev = None
        for w in row['words']:
            if prev:
                x = w[0] if not prev[-1] else 29
                counts[1][x] += 1
                counts[1,len(prev),len(w)][x] += 1
            for j,(a,b) in enumerate(zip(w,w[1:])):
                x = b if not a else 29
                counts[0][x] += 1
                counts[0,len(w),j][x] += 1
            prev = w
    def score(context):
        prior = counts[context[0]]
        v = counts[context]+20*prior/prior.sum()
        return np.log((v[-1]+29*v[:29])/v.sum())
    return score


def evaluate(data,score,draws,seed,deadline):
    rng = np.random.default_rng(seed)
    sums = np.zeros((2,2,draws+1))
    sizes = [0,0]
    for pid,(s,e) in data.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('Delta permutations')
        d = np.diff(s)%29
        ids = np.flatnonzero(d)
        positions = {}
        for j in range(1,len(e)-1):
            start,end = e[j-1:j+1]
            for i in range(start,end-1):
                positions[i] = (0,end-start,i-start)
            if j<len(e)-2:
                positions[end-1] = (1,end-start,e[j+1]-end)
        for t in (0,1):
            use = [j for j,i in enumerate(ids) if i in positions and positions[i][0]==t]
            sizes[t] += len(use)
        if not positions:
            continue
        rows = np.array([score(positions[i]) if i in positions else np.zeros(29) for i in ids])
        types = np.array([positions.get(i,(-1,))[0] for i in ids])
        for start in range(0,draws+1,256):
            b = min(256,draws+1-start)
            delta = rng.permuted(np.broadcast_to(d[ids],(b,len(ids))),axis=1)
            if not start:
                delta[0] = d[ids]
            terms = rows[np.arange(len(ids)),delta]
            for t in (0,1):
                sums[pid%2,t,start:start+b] += terms[:,types==t].sum(axis=1)
    pooled = sums.sum(axis=0)
    tests = []
    for v in (pooled.sum(axis=0),*pooled):
        high = int(np.sum(v[1:]>=v[0]-1e-8))
        tests.append(dict(score=float(v[0]),mean=float(np.mean(v[1:])),exceed=high,
                          p=(high+1)/(draws+1),null=v[1:].tolist()))
    return dict(seed=seed,sizes=sizes,parity=sums[:,:,0].tolist(),tests=tests)


def run():
    assert load(GATE)['gate_passed']
    deadline = time.perf_counter()+177
    score = model()
    controls = []
    for i in range(4):
        data = {pid:(hold_transform(p,key,repeat=True,decrypt=False)[0],e)
                for pid,p,key,e in windows(i)}
        controls.append(evaluate(data,score,399,3812401+i,deadline))
    gate = sum(t['tests'][0]['p']<=.05 for t in controls)>=2
    pages = sources()
    out = dict(controls=controls,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        out['unknown'] = evaluate(layouts(pages)[0],score,9999,3812400,deadline)
    return out


if __name__=='__main__':
    registered('E124-hold-delta',load(PLAN)|{'numpy':np.__version__},DEPS,run)
