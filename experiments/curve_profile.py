"""E155. Matched step permutations and exact page-edge allowances."""
from collections import Counter
import random
import numpy as np
from curve_ratio import DEPS as PRIOR,registered,load,sources,windows,ratios,to_indices,steps,stats
from curve_bound import groups,excess,matches,interior_outputs,running

PLAN = 'experiments/curve_profile_plan.json'
DEPS = PRIOR+[PLAN,'experiments/curve_profile.py']


def ceilings(s,mode):
    q = ratios(s) if mode else interior_outputs(s)
    first = (s[1]-s[0])%29
    # Ratio has a sentinel when the unknown preceding step vanishes.
    allowed = ([29]+([0] if first==0 else list(range(1,29)))) if mode else range(29)
    return [max(stats([x]+q,n)['cap'] for x in allowed) for n in (5,6)]


def stream(d,mode):
    if mode:
        inv = np.array([0]+[pow(i,-1,29) for i in range(1,29)])
        return np.where(d[:,:-1],d[:,1:]*inv[d[:,:-1]]%29,29)
    return np.diff(d,axis=1)%29


def scalar(data,mode):
    counters = [Counter() for _ in range(3)]
    repeated = 0
    for s in data.values():
        q = ratios(s) if mode else interior_outputs(s)
        for k,r in enumerate(counters,1):
            r.update(tuple(q[i:i+k]) for i in range(len(q)-k+1))
        repeated += excess(matches(q,4))
    return [sum(x*(x-1)//2 for x in r.values()) for r in counters]+[repeated]


def profile(data,draws,modes,pooled=False):
    scopes = {name:[pid for pid in data if ids is None or f'LP2-{pid:02}' in ids]
              for name,_,ids in groups() if not pooled or name=='pooled'}
    rng = {pid:np.random.default_rng(4215500+pid) for pid in data}
    values = {m:{name:[] for name in scopes} for m in modes}
    for start in range(0,draws+1,64):
        size = min(draws+1-start,64)
        batch = {}
        for pid,s in data.items():
            d = np.asarray(steps(s)[1:])
            use = np.flatnonzero(d)
            block = np.tile(d,(size,1))
            block[:,use] = rng[pid].permuted(block[:,use],axis=1)
            if not start:
                block[0] = d
            batch[pid] = block
        for mode in modes:
            grams = {}
            for pid,d in batch.items():
                q = stream(d,mode).astype(np.int32)
                v = [q]
                for n in (1,2,3):
                    v.append(30*v[-1][:,:-1]+q[:,n:])
                v[-1] = (np.diff(np.sort(v[-1]),axis=1)==0).sum(axis=1)
                grams[pid] = v
            for name,ids in scopes.items():
                arr = []
                for j in range(3):
                    base = 30**(j+1)
                    x = np.concatenate([grams[i][j] for i in ids],axis=1)
                    code = x+base*np.arange(size)[:,None]
                    freq = np.bincount(code.ravel(),minlength=base*size).reshape(size,base)
                    arr.append(((freq*freq).sum(axis=1)-x.shape[1])//2)
                arr.append(sum(grams[i][-1] for i in ids))
                values[mode][name].extend(np.array(arr).T.tolist())
    for mode,cases in values.items():
        for name,rows in cases.items():
            assert rows[0]==scalar({i:data[i] for i in scopes[name]},mode)
            a = np.array(rows)
            high = (a>=a[0]).mean(axis=0)
            low = (a<=a[0]).mean(axis=0)
            cases[name] = dict(observed=rows[0],mean=a[1:].mean(axis=0).tolist(),
                               high=high.tolist(),low=low.tolist(),
                               adjusted=np.minimum(1,176*np.minimum(high,low)).tolist())
    return values


def run():
    rng = random.Random(4215500)
    controls = []
    for mode in (0,1):
        data = {}
        for pid,p,_,_ in windows(mode):
            if mode:
                key = [rng.randrange(1,29) for _ in range(29)]
                c = prev = 0
                scale = 1
                s = []
                for x in p:
                    scale = scale*key[prev]%29
                    c = (c+scale*(x-25))%29
                    s.append(c)
                    prev = x
                assert [(25+d*pow(r,-1,29))%29 for d,r in zip(steps(s),scales(p,key))]==p
            else:
                key = [rng.randrange(29) for _ in range(29)]
                s = running(p,key,decrypt=False)
                assert running(s,key)==p
            caps = ceilings(s,mode)
            assert all(excess(matches(p,n))<=cap for n,cap in zip([5,6],caps))
            data[pid] = s
        controls.append(profile(data,199,[mode],True)[mode]['pooled'])
    pages = sources()
    gate = all(c['high'][3]<=.01 for c in controls)
    out = dict(gate_passed=gate,controls=controls,numeric=pages[50],new_decryptions=[])
    if gate:
        raw = {p['page']:to_indices(p['runes']) for p in pages if p['rune_count']}
        out.update(full=[{pid:ceilings(s,m) for pid,s in raw.items()} for m in (0,1)],
                   profiles=profile(raw,4999,[0,1]))
    return out


def scales(p,key):
    r = 1
    for x in [0]+p[:-1]:
        r = r*key[x]%29
        yield r


if __name__=='__main__':
    registered('E155-curve-profile',load(PLAN)|{'numpy':np.__version__},DEPS,run)
