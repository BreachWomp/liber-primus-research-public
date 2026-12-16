"""E150. Unknown initial conditions and sensitivity to disrupted outputs."""
from collections import Counter
import random
from plain_stream import (DEPS as PRIOR,registered,load,inputs,windows,sources,lp1,groups,
                          matches,excess,pairs_for,counts,tail)
from attack_support import to_indices
from liberprimus.curvature import running,interior_outputs

PLAN = 'experiments/curve_bound_plan.json'
DEPS = PRIOR+[PLAN,'src/liberprimus/curvature.py','scripts/curve_supervisor.py','experiments/curve_bound.py']


def stats(q,n):
    hits = matches(q,n-1)
    return dict(cap=excess(hits),starts=[[j+1 for j in v] for v in hits])


def cost(r,cap,n):
    return (max(0,r-cap)+n-2)//(n-1)


def controls(samples,rng,n,bulk):
    results = []
    for sample,start in zip(samples,[271,13480,26530,40111]):
        actual = {}
        injected = damaged = disruptions = 0
        for pid,p,_,_ in sample:
            key = [rng.randrange(29) for _ in range(29)]
            sign = rng.choice([1,-1])
            state = tuple(rng.randrange(29) for _ in range(3))
            s = running(p,key,sign,decrypt=False,state=state)
            assert running(s,key,sign,state=state)==p
            q = interior_outputs(s)
            actual[pid] = r = excess(matches(p[1:],n))
            assert r==bulk[len(p)-1][start+1]
            cap = stats(q,n)['cap']
            assert r<=cap
            injected += cap
            cuts = rng.sample(range(len(q)),len(q)//31)
            for i in cuts:
                q[i] = (q[i]+rng.randrange(1,29))%29
            cap = stats(q,n)['cap']
            assert cost(r,cap,n)<=len(cuts)
            disruptions += len(cuts)
            damaged += cap
            start += len(p)
        results.append(dict(actual=actual,clean=injected,damaged=damaged,changed=disruptions))
    return results


def compare(rows,laws,mult):
    out = {}
    for name,_,ids in groups():
        pids = [pid for pid in rows if ids is None or f'LP2-{pid:02}' in ids]
        rec = tail(rows,laws,pids)
        rec['adjusted'] = min(1.,mult*rec['lower'])
        out[name] = rec
    return out


def run():
    rng = random.Random(4215000)
    _,held,_ = inputs()
    samples = [list(windows(i)) for i in range(4)]
    sizes = {pid:len(p)-1 for pid,p,_,_ in samples[0]}
    tests = []
    for n in (4,5,6):
        pairs = pairs_for(held,n)
        bulk = {size:counts(len(held),pairs,size,n) for size in set(sizes.values())}
        ctrl = controls(samples,rng,n,bulk)
        tests.append(dict(length=n,controls=ctrl,laws={pid:Counter(bulk[v]) for pid,v in sizes.items()},
                          lp1={k:excess(matches(s[1:],n)) for k,(s,_) in lp1().items()}))
        del bulk
    pages = sources()
    raw = {p['page']:to_indices(p['runes']) for p in pages if p['rune_count']}
    assert sizes=={i:len(s)-1 for i,s in raw.items()}
    for test in tests:
        n = test['length']
        rows = {pid:stats(interior_outputs(s),n) for pid,s in raw.items()}
        for c in test['controls']:
            c['required_changes'] = sum(cost(v,rows[j]['cap'],n) for j,v in c['actual'].items())
        test.update(rows=rows,cases=compare(rows,test['laws'],33))
    return dict(gate_passed=True,tests=tests,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E150-curve-bound',load(PLAN),DEPS,run)
