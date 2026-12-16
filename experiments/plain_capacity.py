"""E145. Necessary suffix signatures even if no key can be fitted."""
from collections import Counter
import math
import random
from word_equality import groups,lp1,interior
from plain_front import DEPS as PRIOR,load,sources,layouts,windows,inputs,registered

PLAN = 'experiments/plain_capacity_plan.json'
GATE = 'results/E142-plain-front-398d3d44967f.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/plain_capacity.py']
AND = (24,9,23)


def signature(w,diff):
    if diff:
        return tuple((y-x)%29 for x,y in zip(w,w[1:]))
    return w[1:]


def tokens(data,n):
    return {pid:[w for _,w in interior(s,e) if len(w)==n] for pid,(s,e) in data.items()}


def limits(words):
    tables = [Counter(signature(w,mode) for w in words) for mode in (False,True)]
    return [max(t.values(),default=0) for t in tables]


def profile(words):
    return dict(n=len(words),bounds=limits(words))


def tail(n,k,a,b):
    return sum(math.comb(n,j)*a**j*(b-a)**(n-j) for j in range(k+1))/b**n


def summarize(data,models):
    tables = {n:tokens(data,n) for n in (2,3)}
    cases = {}
    for name,_,ids in groups():
        row = {}
        for n,t in tables.items():
            items = [w for pid,w in t.items() if ids is None or f'LP2-{pid:02}' in ids]
            merged = [w for block in items for w in block]
            bounds = limits(merged)+[sum(max(limits(block)) for block in items)]
            r = dict(slots=len(merged),bounds=bounds)
            if n==3:
                r['adjusted'] = [[min(1.,66*tail(len(merged),k,a,b)) for k in bounds] for a,b in models]
            row[n] = r
        cases[name] = row
    return cases


def controls(i):
    rng = random.Random(4114500+i)
    pages = list(windows(i))
    plain = {pid:(p,e) for pid,p,_,e in pages}
    rows = []
    for mode in (0,1,2):
        data = {}
        key = [rng.randrange(29) for _ in range(29)]
        sign = rng.choice([1,-1])
        seen = {}
        for pid,p,_,e in pages:
            if mode==2:
                key = [rng.randrange(29) for _ in range(29)]
                sign = rng.choice([1,-1])
                seen = {}
            diff = (pid%2 if mode==2 else mode)
            prev,c = rng.randrange(29),rng.randrange(29)
            v = []
            for x in p:
                z = ((c if diff else 0)+sign*(x-key[prev]))%29
                assert (sign*(z-(c if diff else 0))+key[prev])%29==x
                prev,c = x,z
                v.append(c)
            for a,w in interior(p,e):
                sig = signature(tuple(v[a:a+len(w)]),diff)
                assert seen.setdefault(w,sig)==sig
            data[pid] = v,e
        w = [v for block in tokens(plain,3).values() for v in block]
        cap = summarize(data,[])['pooled'][3]['bounds'][mode]
        assert max(Counter(w).values())<=cap
        rows.append(dict(mode=mode,n=len(w),count=w.count(AND),capacity=cap))
    return rows


def run():
    assert load(GATE)['gate_passed']
    tests = [controls(i) for i in range(4)]
    models = []
    for bank in (inputs()[0],[w for s,e in lp1().values() for j,w in interior(s,e)]):
        freq = Counter(tuple(w) for w in bank if len(w)==3)
        assert freq.most_common(1)[0][0]==AND
        models.append([freq[AND],freq.total()])
    pages = sources()
    data,_ = layouts(pages)
    primary = summarize(data,models)
    detail = {i:profile(w) for i,w in tokens(data,3).items()}
    s,e = data[35]
    data[35] = s,[j for j in e if j!=80]
    return dict(gate_passed=True,controls=tests,models=models,unknown=primary,detail=detail,
                alternate=summarize(data,models),numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E145-plain-capacity',load(PLAN),DEPS,run)
