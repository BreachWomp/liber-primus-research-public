"""E146. Suffix occupancy bounds for page-specific plaintext feedback."""
from itertools import product
from collections import Counter
import math
import time
import random
from plain_capacity import DEPS as PRIOR,registered,load,sources,layouts,windows,groups,lp1,interior,inputs
from liberprimus.distinct import excess_law

PLAN = 'experiments/plain_distinct_plan.json'
GATE = 'results/E145-plain-capacity-43ed58e81744.json'
DEPS = PRIOR+[PLAN,GATE,'src/liberprimus/distinct.py','experiments/plain_distinct.py']


def stats(data,m,plain=None):
    rows = {}
    for pid,(s,e) in data.items():
        words = interior(s,e)
        row = {}
        for n in range(m+2,9):
            use = [(a,w) for a,w in words if len(w)==n]
            raw = {w[m:] for a,w in use}
            step = {tuple((w[i]-w[i-1])%29 for i in range(m,n)) for a,w in use}
            cap = len(use)-min(len(raw),len(step))
            entry = dict(size=len(use),raw=len(use)-len(raw),step=len(use)-len(step),cap=cap)
            if plain is not None:
                actual = len(use)-len({tuple(plain[pid][a:a+n]) for a,w in use})
                assert actual<=cap
                entry['observed'] = actual
            row[n] = entry
        rows[pid] = row
    return rows


def aggregate(rows,ids,field):
    return sum(v[field] for pid,row in rows.items() if ids is None or f'LP2-{pid:02}' in ids for v in row.values())


def law(rows,bank):
    bound = aggregate(rows,None,'cap')
    table = {}
    for n in next(iter(rows.values())):
        size = max(row[n]['size'] for row in rows.values())
        weights = list(Counter(tuple(w) for w in bank if len(w)==n).values())
        table[n] = excess_law(weights,size,min(size,bound))
    return table


def tests(rows,bank):
    laws = law(rows,bank)
    cases = {}
    for name,_,ids in groups():
        cap = aggregate(rows,ids,'cap')
        acc = [1.]
        for pid,row in rows.items():
            if ids is not None and f'LP2-{pid:02}' not in ids:
                continue
            for n,r in row.items():
                if r['size']<2:
                    continue
                q = laws[n][r['size']]
                out = [0.]*(cap+1)
                for i,x in enumerate(acc):
                    for j,y in enumerate(q[:cap+1-i]):
                        out[i+j] += x*y
                acc = out
        p = min(1.,math.fsum(acc))
        cases[name] = dict(cap=cap,tokens=aggregate(rows,ids,'size'),lower=p,adjusted=min(1.,66*p))
    return cases


def controls(i,pages,m):
    rng = random.Random(4114600+10*i+m)
    data,truth = {},{}
    for pid,p,_,e in pages:
        key = {}
        prev = (0,)*m
        c = []
        for x in p:
            k = key.setdefault(prev,rng.randrange(29))
            c.append((x-k+(c[-1] if pid%2 and c else 0))%29)
            prev = prev[1:]+(x,)
        q = []
        for j,y in enumerate(c):
            state = tuple(([0]*m+q)[-m:])
            q.append((y-(c[j-1] if pid%2 and j else 0)+key[state])%29)
        assert p==q
        data[pid] = c,e
        truth[pid] = p
    st = stats(data,m,truth)
    return {f:aggregate(st,None,f) for f in ('size','observed','cap')}


def run():
    assert load(GATE)['gate_passed']
    deadline = time.perf_counter()+177
    dp = excess_law([1,2,3,4],6,6)
    for n in range(7):
        law0 = [0]*7
        for seq in product(range(1,5),repeat=n):
            law0[n-len(set(seq))] += math.prod(seq)
        assert all(abs(p-k/10**n)<1e-12 for p,k in zip(dp[n],law0))
    ctrl = []
    for i in range(4):
        sample = list(windows(i))
        ctrl.append([controls(i,sample,m) for m in (1,2,3)])
    pages = sources()
    data,_ = layouts(pages)
    alt = data.copy()
    s,e = data[35]
    alt[35] = s,[j for j in e if j!=80]
    banks = [inputs()[0],[w for s,e in lp1().values() for j,w in interior(s,e)]]
    output = []
    for m in range(1,4):
        if time.perf_counter()>deadline:
            raise TimeoutError('Distinct test')
        rows = stats(data,m)
        alternate = stats(alt,m)
        output.append(dict(depth=m,rows=rows,models=[tests(rows,b) for b in banks],
                           alternate=[tests(alternate,b)['pooled'] for b in banks]))
    return dict(gate_passed=True,controls=ctrl,unknown=output,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E146-plain-distinct',load(PLAN),DEPS,run)
