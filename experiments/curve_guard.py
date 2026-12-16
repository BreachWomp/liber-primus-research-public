"""E152. Mask transitions around one possible plaintext interruption symbol."""
from collections import Counter
import random
import numpy as np
from curve_bound import (DEPS as PRIOR,registered,load,inputs,windows,sources,lp1,stats,
                         matches,tail,interior_outputs)

PLAN = 'experiments/curve_guard_plan.json'
BASE = 'results/E150-curve-bound-2504756250d7.json'
GRID = 'results/E151-curve-filters-195bef0e6a02.json'
DEPS = PRIOR+[PLAN,BASE,GRID,'experiments/curve_guard.py']


def direct(p,n):
    counts = []
    for mark in range(29):
        grams = [tuple(p[i:i+n]) for i in range(1,len(p)-n+1) if mark not in p[i-1:i+n]]
        counts.append(len(grams)-len(set(grams)))
    return counts


def swap(x,history,mark):
    if mark in history[-2:] and x in (0,1):
        return 1-x
    return x


def verify(p,n,mark,rng):
    key = [rng.randrange(29) for _ in range(29)]
    c = [rng.randrange(29),rng.randrange(29)]
    u = [0,0]
    for x in p:
        k = key[u[-1]] if mark not in u[-2:] else (u[-2]+7)%29
        c.append((2*c[-1]-c[-2]+swap(x,u,mark)-k)%29)
        u.append(x)
    dec = [0,0]
    for q in interior_outputs(c):
        k = key[dec[-1]] if mark not in dec[-2:] else (dec[-2]+7)%29
        dec.append(swap((q+k)%29,dec,mark))
    assert dec[2:]==p
    counts = direct(p,n)
    assert counts[mark]<=stats(interior_outputs(c[2:]),n)['cap']
    return counts


def histogram(v):
    return Counter({j:int(x) for j,x in enumerate(np.bincount(v)) if x})


def distributions(held,sizes,n,checks):
    # For equal grams the internal marker mask is identical, the left guard can differ.
    duplicates = matches(held[1:],n)
    best = {}
    fixed = {}
    for mark in range(29):
        pairs = []
        for g in duplicates:
            if mark in held[g[0]+1:g[0]+n+1]:
                continue
            use = [i for i in g if held[i]!=mark]
            pairs.extend(zip(use,use[1:]))
        a,b = np.array(pairs,dtype=int).reshape(-1,2).T
        for size in set(sizes.values()):
            stop = len(held)-size
            lo,hi = np.maximum(0,b+n+1-size),np.minimum(a,stop)
            v = lo<=hi
            change = np.bincount(lo[v],minlength=stop+2)-np.bincount(hi[v]+1,minlength=stop+2)
            dist = change[:-1].cumsum(dtype=np.int32)
            for i,expected in checks[size]:
                assert dist[i]==expected[mark]
            if mark==0:
                fixed[size] = histogram(dist)
                best[size] = dist
            else:
                np.minimum(best[size],dist,out=best[size])
    return fixed,{size:histogram(v) for size,v in best.items()}


def run():
    from collections import defaultdict
    rng = random.Random(4215200)
    _,held,_ = inputs()
    samples = [list(windows(i)) for i in range(4)]
    sizes = {pid:len(p) for pid,p,_,_ in samples[0]}
    tests = []
    for n in (4,5,6):
        checks = defaultdict(list)
        controls = []
        for sample,start in zip(samples,[271,13480,26530,40111]):
            a = b = 0
            for pid,p,_,_ in sample:
                val = verify(p,n,rng.randrange(29) if pid%2 else 0,rng)
                checks[len(p)].append((start,val))
                a += val[0]
                b += min(val)
                start += len(p)
            controls.append([a,b])
        laws = distributions(held,sizes,n,checks)
        known = [direct(p,n) for p,_ in lp1().values()]
        tests.append(dict(length=n,controls=controls,lp1=[sum(v[0] for v in known),sum(map(min,known))],
                          laws=[{pid:law[size] for pid,size in sizes.items()} for law in laws]))
    for j,test in enumerate(tests):
        results = []
        for path in (BASE,GRID):
            rows = {int(k):v for k,v in load(path)['tests'][j]['rows'].items()}
            results.append([tail(rows,law,list(rows)) for law in test['laws']])
            for r in results[-1]:
                r['adjusted'] = min(1.,12*r['lower'])
        test['cases'] = results
    return dict(gate_passed=True,tests=tests,numeric=sources()[50],new_decryptions=[])


if __name__=='__main__':
    registered('E152-curve-guard',load(PLAN)|{'numpy':np.__version__},DEPS,run)
