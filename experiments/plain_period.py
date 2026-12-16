"""E148. Necessary substring constraints with a rotating set of tables."""
import random
from collections import Counter
import numpy as np
from plain_stream import DEPS as PRIOR, load, registered, inputs, sources, windows, matches, tail
from attack_support import to_indices

PLAN = 'experiments/plain_period_plan.json'
GATE = 'results/E147-plain-stream-45ae449da0f7.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/plain_period.py']


def exact(s,length,t):
    return len(s)-length+1-len({(i%t,tuple(s[i:i+length])) for i in range(len(s)-length+1)})


def counts(total,duplicates,length,t,sizes):
    hits = []
    for group in duplicates:
        prev = {}
        for j in group:
            k = j%t
            if k in prev:
                hits.append((prev[k],j))
            prev[k] = j
    a,b = np.array(hits,dtype=int).reshape(-1,2).T
    laws = {}
    volume = np.zeros(total-sum(sizes.values())+1,dtype=np.int32)
    offsets = 0
    for pid,n in sizes.items():
        low = np.maximum(0,b+length-n)
        high = np.minimum(a,total-n)
        ok = low<=high
        hist = np.bincount(low[ok],minlength=total-n+2)-np.bincount(high[ok]+1,minlength=total-n+2)
        q = hist[:-1].cumsum()
        volume += q[offsets:offsets+len(volume)]
        offsets += n
        laws[pid] = Counter({k:int(v) for k,v in enumerate(np.bincount(q)) if v})
    return laws,volume


def capacity(s,length,t):
    raw = exact(s[1:],length-1,t)
    step = exact([(b-a)%29 for a,b in zip(s,s[1:])],length-1,t)
    return dict(raw=raw,step=step,cap=max(raw,step))


def check(sample,rng,t,length,vol):
    hits = bound = 0
    for pid,p,_,_ in sample:
        phase = rng.randrange(t)
        sign = rng.choice([-1,1])
        table = [[rng.randrange(29) for _ in range(29)] for _ in range(t)]
        c = []
        prev = 0
        for i,x in enumerate(p):
            k = table[(i+phase)%t][prev]
            c.append(((c[-1] if c and pid%2 else 0)+sign*(x-k))%29)
            prev = x
        dec = [0]
        for i,y in enumerate(c):
            z = y-(c[i-1] if i and pid%2 else 0)
            dec.append((sign*z+table[(i+phase)%t][dec[-1]])%29)
        assert dec[1:]==p
        r = exact(p,length,t)
        v = capacity(c,length,t)['step' if pid%2 else 'raw']
        assert r<=v
        hits += r
        bound += v
    assert vol==hits
    return [hits,bound]


def run():
    assert load(GATE)['gate_passed']
    rng = random.Random(load(PLAN)['seed'])
    _,held,_ = inputs()
    samples = [list(windows(i)) for i in range(4)]
    sizes = {pid:len(p) for pid,p,_,_ in samples[0]}
    assert 5<=min(sizes.values()) and max(sizes.values())<=1024 and sum(sizes.values())<=16000
    jobs = []
    for length in (4,5):
        duplicates = matches(held,length)
        for t in range(2,65):
            laws,volume = counts(len(held),duplicates,length,t,sizes)
            i = t%4
            ctrl = check(samples[i],rng,t,length,volume[(271,13480,26530,40111)[i]])
            jobs.append((length,t,ctrl,laws,np.bincount(volume).tolist()))
    pages = sources()
    raw = {p['page']:to_indices(p['runes']) for p in pages if p['rune_count']}
    assert sizes=={k:len(v) for k,v in raw.items()}
    tests = []
    for length,t,ctrl,laws,hist in jobs:
        rows = {pid:capacity(seq,length,t) for pid,seq in raw.items()}
        res = tail(rows,laws,list(rows))
        res['adjusted'] = min(1.,126*res['lower'])
        n = sum(hist[:res['cap']+1])
        tests.append(dict(length=length,period=t,control=ctrl,independent=res,rows=rows,laws=laws,
                          volume=dict(histogram=hist,lower_count=n,total=sum(hist),adjusted=min(1.,126*n/sum(hist)))))
    return dict(gate_passed=True,tests=tests,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E148-plain-period',load(PLAN)|{'numpy':np.__version__},DEPS,run)
