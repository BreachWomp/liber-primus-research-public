"""E104. Exact conditional count of strictly interior endpoints."""
from itertools import combinations
from math import comb,prod
from marker_scan import DEPS,registered,load,layouts,sources,positions

PLAN = 'experiments/interior_plan.json'
RESULT = 'results/E098-marker-envelope-88c0c9454bec.json'
SECTIONS = 'experiments/section_plan.json'


def hyper(n,m,k):
    return [comb(m,i)*comb(n-m,k-i) for i in range(k+1)]


def combine(a,b):
    out = [0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            out[i+j] += x*y
    return out


def run():
    laws = []
    for m in range(9):
        for k in range(6):
            row = [0]*(k+1)
            for subset in combinations(range(8),k):
                row[sum(i<m for i in subset)] += 1
            assert row==hyper(8,m,k)
            laws.append(row)
    for x in laws:
        for y in laws:
            z = combine(x,y)
            assert sum(z)==sum(x)*sum(y) and z[-1]==x[-1]*y[-1]
    assert combine(hyper(8,8,2),hyper(8,8,3))==[0]*5+[comb(8,2)*comb(8,3)]
    pages = sources()
    data,_ = layouts(pages)
    results = []
    for group in load(SECTIONS)['sections']:
        for delta in (-1,0):
            count = 0
            expected = 0.
            weights = [1]
            factors = []
            for row in load(RESULT)['unknown']['pages']:
                if row['page'] not in group['page_ids'] or not row['kept']:
                    continue
                seq,cuts = data[int(row['page'][-2:])]
                pos = positions(seq,cuts)
                pool = range(cuts[0]+1,cuts[-2])
                inside = {i for i in pool if 0<pos[i+delta][1]<pos[i+delta][0]-1}
                n,m,k = len(pool),len(inside),len(row['kept'])
                count += len(inside.intersection(row['kept']))
                expected += k*m/n
                weights = combine(weights,hyper(n,m,k))
                factors.append([n,m,k])
            assert sum(weights)==prod(comb(n,k) for n,m,k in factors)
            p = sum(weights[count:])/sum(weights)
            results.append(dict(group=group['id'],endpoint=delta,observed=count,expected=expected,
                                counts=weights,factors=factors,p=p,adjusted_p=min(1.,p*20)))
    return dict(gate_passed=True,laws=len(laws),numeric=pages[50],unknown=results,new_decryptions=[])


if __name__=='__main__':
    registered('E104-interior',load(PLAN),DEPS+[PLAN,RESULT,SECTIONS,'experiments/interior.py',
               'results/E102-marker-stress-c778eb86724b.json'],run)
