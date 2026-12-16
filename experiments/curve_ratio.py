"""E153. Successive ratios when the scale follows plaintext."""
from collections import Counter
import random
from curve_bound import (DEPS as PRIOR,registered,load,sources,windows,compare,stats,
                         excess,matches,to_indices)
from liberprimus.curvature import steps

PLAN = 'experiments/curve_ratio_plan.json'
GATE = 'results/E150-curve-bound-2504756250d7.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/curve_ratio.py']


def ratios(seq):
    d = steps(seq)[1:]
    return [b*pow(a,-1,29)%29 if a else 29 for a,b in zip(d,d[1:])]


def control(sample,rng):
    out = [0]*3
    for pid,p,_,_ in sample:
        marker = rng.randrange(29)
        key = [rng.randrange(1,29) for _ in range(29)]
        s = []
        prev = iv = rng.randrange(29)
        scale = init = rng.randrange(1,29)
        c = anchor = rng.randrange(29)
        resets = [rng.randrange(1,29) for x in p]
        for j,x in enumerate(p):
            scale = resets[j] if prev==marker and pid%2 else scale*key[prev]%29
            c = (c+scale*(x-marker))%29
            s.append(c)
            prev = x
        z = [iv]
        scale = init
        for j,d in enumerate(steps(s,anchor)):
            scale = resets[j] if z[-1]==marker and pid%2 else scale*key[z[-1]]%29
            z.append((marker+d*pow(scale,-1,29))%29)
        assert z[1:]==p
        q = ratios(s)
        for k,n in enumerate((4,5,6)):
            cap = stats(q,n)['cap']
            assert cap>=excess(matches(p[1:],n))
            out[k] += cap
    return out


def run():
    base = load(GATE)
    assert base['gate_passed']
    rng = random.Random(4215300)
    ctrl = [control(windows(i),rng) for i in range(4)]
    pages = sources()
    raw = {p['page']:ratios(to_indices(p['runes'])) for p in pages if p['rune_count']}
    tests = []
    for test in base['tests']:
        n = test['length']
        rows = {pid:stats(seq,n) for pid,seq in raw.items()}
        laws = {int(i):Counter({int(k):v for k,v in x.items()}) for i,x in test['laws'].items()}
        tests.append(dict(length=n,rows=rows,cases=compare(rows,laws,33)))
    return dict(gate_passed=True,controls=ctrl,tests=tests,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E153-curve-ratio',load(PLAN),DEPS,run)
