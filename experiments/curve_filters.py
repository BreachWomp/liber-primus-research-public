"""E151. A per-page upper envelope over all two-lag filters."""
import random
from collections import Counter
import numpy as np
from curve_bound import (DEPS as PRIOR,registered,load,sources,windows,compare,stats,
                         excess,matches,to_indices,interior_outputs)

PLAN = 'experiments/curve_filters_plan.json'
GATE = 'results/E150-curve-bound-2504756250d7.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/curve_filters.py']


def grid(seq):
    a,b = np.indices((29,29)).reshape(2,841,1)
    s = np.asarray(seq)
    q = (s[2:]-a*s[1:-1]-b*s[:-2])%29
    v = q
    caps = []
    for r in range(1,5):
        v = 29*v[:,:-1]+q[:,r:]
        if r>=2:
            caps.append((np.diff(np.sort(v,axis=1),axis=1)==0).sum(axis=1))
    return np.array(caps)


def check(pages,rng,full):
    out = []
    for pid,p,_,_ in pages:
        a,b = rng.randrange(29),rng.randrange(29)
        key = [rng.sample(range(29),29) for _ in range(29)]
        s = [rng.randrange(29),rng.randrange(29)]
        prev = first = rng.randrange(29)
        for x in p:
            s.append((a*s[-1]+b*s[-2]+key[prev][x])%29)
            prev = x
        q = interior_outputs(s,a,b)
        dec = [first]
        for x in q:
            dec.append(key[dec[-1]].index(x))
        assert dec[1:]==p
        seq = s[2:]
        assert q[2:]==interior_outputs(seq,a,b)
        actual = [excess(matches(p[1:],n)) for n in (4,5,6)]
        caps = [stats(q[2:],n)['cap'] for n in (4,5,6)]
        assert all(x<=y for x,y in zip(actual,caps))
        if full and pid==0:
            all_caps = grid(seq)
            for i in range(841):
                z = interior_outputs(seq,*divmod(i,29))
                assert [stats(z,n)['cap'] for n in (4,5,6)]==all_caps[:,i].tolist()
        out.append([actual,caps])
    return np.sum(out,axis=0).tolist()


def run():
    base = load(GATE)
    assert base['gate_passed']
    rng = random.Random(4215100)
    ctrl = [check(windows(i),rng,i==0) for i in range(4)]
    pages = sources()
    raw = {p['page']:to_indices(p['runes']) for p in pages if p['rune_count']}
    caps = {pid:grid(s) for pid,s in raw.items()}
    tests = []
    for j,test in enumerate(base['tests']):
        n = test['length']
        rows = {}
        for pid,s in raw.items():
            a,b = divmod(int(caps[pid][j].argmax()),29)
            r = stats(interior_outputs(s,a,b),n)
            assert r['cap']==caps[pid][j].max()
            assert caps[pid][j,2*29+28]==test['rows'][str(pid)]['cap']
            rows[pid] = dict(a=a,b=b,**r)
        laws = {int(i):Counter({int(k):v for k,v in x.items()}) for i,x in test['laws'].items()}
        pooled = sum(v[j] for v in caps.values())
        tests.append(dict(length=n,rows=rows,cases=compare(rows,laws,33),
                          common=pooled.reshape(29,29).tolist(),best_common=int(pooled.max())))
    return dict(gate_passed=True,controls=ctrl,tests=tests,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E151-curve-filters',load(PLAN)|{'numpy':np.__version__},DEPS,run)
