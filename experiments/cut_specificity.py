"""E113. Conditional repeat counts at cuts and inside words."""
from itertools import combinations
from math import comb,prod
from boundary_transfer import DEPS,groups,layouts,sources,registered,load
from interior import hyper,combine

PLAN = 'experiments/cut_specificity_plan.json'


def test(rows):
    counts = [1]
    observed = expected = 0
    for n,m,k,h in rows:
        law = hyper(n,m,k)
        assert sum(law)==comb(n,k)
        assert sum(i*x for i,x in enumerate(law))*n==m*k*sum(law)
        counts = combine(counts,law)
        expected += k*m/n
        observed += h
    total = sum(counts)
    lo = sum(counts[:observed+1])/total
    hi = sum(counts[observed:])/total
    p = min(1.,2*min(lo,hi))
    return dict(observed=observed,expected=expected,lower=lo,upper=hi,p=p,
                adjusted_p=min(1.,11*p),weights=counts)


def run():
    pages = sources()
    data,_ = layouts(pages)
    for k in range(9):
        for m in range(9):
            counts = [0]*(k+1)
            for x in combinations(range(8),k):
                counts[sum(j<m for j in x)] += 1
            assert counts==hyper(8,m,k)
    trials = []
    for high in (False,True):
        rows = []
        for c,ends in data.values():
            n,m = len(c)-1,len(ends)-1
            k = min(5,m if high else n-m)
            rows.append((n,m,k,k if high else 0))
        trials.append(test(rows))
    gate = all(t['adjusted_p']<=.05 and (t['observed']>t['expected'])==bool(i)
               for i,t in enumerate(trials))
    out = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        out['unknown'] = []
        for alt in (False,True):
            rows = {}
            for n,(c,ends) in data.items():
                cuts = set(ends[:-1])
                if alt and n==35:
                    cuts.remove(80)
                hits = {i for i in range(1,len(c)) if c[i]==c[i-1]}
                rows[f'LP2-{n:02}'] = (len(c)-1,len(cuts),len(hits),len(cuts&hits))
            out['unknown'].append(dict(alternate=alt,rows=rows,groups={g:test(
                [r for pid,r in rows.items() if ids is None or pid in ids]) for g,_,ids in groups()}))
    return out


if __name__=='__main__':
    registered('E113-cut-specificity',load(PLAN),DEPS+[PLAN,'experiments/cut_specificity.py',
               'experiments/interior.py','results/E112-boundary-split-b13937c2e8ba.json'],run)
