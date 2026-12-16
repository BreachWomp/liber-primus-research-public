"""E129. Test an output transposition that diverts collisions to a fixed marker."""
from itertools import product
import time
import numpy as np
from hold_keys import (DEPS as PRIOR,registered,load,sources,layouts,windows,catalog,language,
                       stream_catalog,to_runes,transliterate)
from liberprimus.avoid import transform,exchange

PLAN = 'experiments/avoid_swap_plan.json'
DEPS = PRIOR+[PLAN,'scripts/avoid_supervisor.py','experiments/avoid_swap.py','src/liberprimus/avoid.py']


def score(c,keys,marker,lp,cuts,prev=None):
    raw = (c-keys)%29
    if marker is not None:
        last = np.roll(c,1,axis=-1)
        if prev is not None:
            last[...,0] = prev
        other = (last-keys)%29
        plain = np.where(c==last,marker,np.where(raw==marker,other,raw))
        if prev is None:
            plain[...,0] = raw[...,0]
    else:
        plain = raw
    past = np.roll(plain,1,axis=-1)
    past[...,cuts] = 29
    return lp[past,plain].sum(axis=-1)


def fit(c,e,keys,lp):
    # For no adjacent repeat, each transition changes for at most two markers.
    s = np.array(c,dtype=np.int16)
    n = len(keys)
    idx = np.arange(n)
    base = np.zeros(n)
    adjust = np.zeros((n,29))
    markers = np.arange(29)
    old = prior = None
    double = False
    for i,x in enumerate(s):
        raw = (x-keys[:,i])%29
        new = i==0 or i in e
        ref = lp[29 if new else old,raw]
        base += ref
        if i:
            other = (s[i-1]-keys[:,i])%29
            repeat = x==s[i-1]
            if repeat or (double and not new):
                y = markers if repeat else np.where(raw[:,None]==markers,other[:,None],raw[:,None])
                if new:
                    z = 29
                elif double:
                    z = markers
                elif i==1:
                    z = old[:,None]
                else:
                    z = np.where(old[:,None]==markers,prior[:,None],old[:,None])
                adjust += lp[z,y]-ref[:,None]
            else:
                z = 29 if new else old if i==1 else np.where(raw==old,prior,old)
                adjust[idx,raw] += lp[z,other]-ref
                if not new and i>1:
                    adjust[idx,old] += np.where(old!=raw,lp[prior,raw]-ref,0.)
            prior = other
            double = repeat
        old = raw
    full = base[:,None]+adjust
    w,m = map(int,np.unravel_index(full.argmax(),full.shape))
    v = int(base.argmax())
    return [(w,m,float(full[w,m])),(v,None,float(base[v]))]


def trial(c,e,keys,lp,deadline,seed=None):
    if time.perf_counter()>deadline:
        raise TimeoutError('Swap fit')
    n = len(c)
    split = next(i for i in e if 5*i>=3*n)
    assert split<n
    winners = fit(c[:split],set(e),keys,lp)
    rows = []
    for w,m,t in winners:
        key = keys[w,:n].tolist()
        p = transform(c,key,m)
        assert transform(p,key,m,decrypt=False)==c
        value = sum(lp[29 if not i or i in e else p[i-1],x] for i,x in enumerate(p[:split]))
        assert abs(value-t)<1e-8
        rows.append(dict(index=w,marker=m,train=t,plain=to_runes(p),key=key,
                         changes=[i for i in range(n) if (p[i]+key[i])%29!=c[i]]))
    result = dict(split=split,fit=rows)
    if seed is not None:
        rng = np.random.default_rng(seed)
        delta = np.diff(c[split-1:])%29
        use = delta!=0
        ds = np.tile(delta,(5000,1))
        ds[1:,use] = rng.permuted(ds[1:,use],axis=1)
        suffix = ((c[split-1]+np.cumsum(ds,axis=1))%29).astype(np.int16)
        cuts = [i-split for i in e if split<=i<n]
        a,b = [score(suffix,keys[w,split:n],m,lp,cuts,c[split-1]) for w,m,t in winners]
        same = score(suffix,keys[winners[0][0],split:n],None,lp,cuts)
        result.update(seed=seed,tests=[tail(v) for v in (a,a-b,a-same)])
    return result


def tail(v):
    count = int((v[1:]>=v[0]-1e-8).sum())
    return dict(observed=float(v[0]),mean=float(v[1:].mean()),exceed=count,p=(count+1)/len(v),scores=v.tolist())


def run():
    deadline = time.perf_counter()+177
    for a,k,m in product(range(29),repeat=3):
        for p in range(29):
            y = exchange((p+k)%29,a,(m+k)%29)
            assert (p==m)==(y==a) and (exchange(y,a,(m+k)%29)-k)%29==p
    pages = sources()
    n = max(p['rune_count'] for p in pages)
    keys,labels = catalog(n)
    lp = language()
    rng = np.random.default_rng(3912899)
    for _ in range(3):
        c = rng.integers(0,29,60).tolist()
        c[2:5] = [4]*3
        e = {3,8,19,24,51}
        ks = rng.integers(0,29,(12,60),dtype=np.int16)
        w,m,t = fit(c,e,ks,lp)[0]
        def scalar(key,marker):
            p = transform(c,key.tolist(),marker)
            return sum(lp[29 if i==0 or i in e else p[i-1],x] for i,x in enumerate(p))
        assert abs(t-max(scalar(k,r) for k in ks for r in range(29)))<1e-8
    fs = [r['key_indices'] for r in load('known_solutions/fixtures.json') if r['skip_positions']]
    streams = stream_catalog(600)
    spec = [(fs[0],1),(fs[1],1),(streams['prime_totient'][51:],-1),
            (streams['integer_totient'][127:],1),(fs[0],-1),(streams['prime'][200:],-1)]
    controls = []
    for i in range(2):
        sample = [(pid,p,e) for pid,p,k,e in windows(i) if len(p)>=200][:6]
        for j,(pid,p,e) in enumerate(sample):
            k,sgn = spec[j]
            key = [(sgn*k[x%len(k)])%29 for x in range(len(p))]
            row = []
            for kind,m in enumerate(((28,21,27,14,11,25)[(i+j)%6],None)):
                c = transform(p,key,m,decrypt=False)
                fitrow = trial(c,e,keys,lp,deadline)['fit'][kind]
                row.append(dict(exact=fitrow['plain']==to_runes(p),marker=m,selected=fitrow['marker'],
                                repeats=sum(x==y for x,y in zip(c,c[1:]))))
            controls.append(row)
    gate = sum(x['exact'] and x['marker']==x['selected'] for x,y in controls)>=10 and all(y['exact'] for x,y in controls)
    result = dict(controls=controls,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        data,_ = layouts(pages)
        trials = {pid:trial(c,e,keys,lp,deadline,3912900+pid) for pid,(c,e) in data.items()}
        pooled = [tail(np.sum([x['tests'][i]['scores'] for x in trials.values()],axis=0)) for i in range(3)]
        result['unknown'] = dict(pages=trials,pooled=pooled)
    return result


if __name__=='__main__':
    registered('E129-avoid-swap',load(PLAN)|{'numpy':np.__version__},DEPS,run)
