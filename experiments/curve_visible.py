"""E154. Affine maps of curvature indexed by visible history."""
import time
import random
import numpy as np
from curve_bound import DEPS as PRIOR,registered,load,sources,windows,groups
from plain_front import layouts,table,model,to_runes
from liberprimus.curvature import steps

PLAN = 'experiments/curve_visible_plan.json'
DEPS = PRIOR+[PLAN,'experiments/curve_visible.py']


def encode(p,key,mode):
    s = []
    x = y = 0
    for v in p:
        h = ((y-x)%29,y,x)[mode]
        m,k = key[h]
        x,y = y,(2*y-x+pow(m,-1,29)*(v-k))%29
        s.append(y)
    return s


def features(d,mode):
    c = d.cumsum(axis=-1)%29
    h = (d[...,1:-1],c[...,1:-1],c[...,:-2])[mode]
    return h,(d[...,2:]-d[...,1:-1])%29


def trial(data,mode,parity,prior,deadline,truth=None):
    draws = 199 if truth else 4999
    seed = (42154000 if truth else 42164000)+1000*mode+100*parity
    lookup = (np.arange(1,29)[:,None,None]*np.arange(29)+np.arange(29)[:,None])%29
    lp = {i:table(s,e,prior)[2:] for i,(s,e) in data.items()}
    blocks = {}
    for i,(s,e) in data.items():
        if i%2==parity:
            h,q = features(np.array(steps(s)),mode)
            acc = np.zeros((29,29,29))
            np.add.at(acc,(h,q),lp[i])
            blocks[i] = acc
    scopes = []
    for name,_,ids in groups():
        if truth and name!='pooled':
            continue
        pages = [i for i in data if ids is None or f'LP2-{i:02}' in ids]
        train = [i for i in pages if i in blocks]
        test = [i for i in pages if i not in blocks]
        if not train or not test:
            continue
        mass = sum(blocks[i] for i in train)
        key = []
        active = []
        for j,row in enumerate(mass):
            idx = int(row[np.arange(29),lookup].sum(axis=-1).argmax())
            key.append([1+idx//29,idx%29])
            if row.any():
                active.append(j)
        rec = dict(name=name,train=train,test=test,key=key,active=active,plain={},scores=np.zeros(draws+1))
        if truth:
            rec.update(correct=sum(key[i]==truth[i] for i in active))
        for pid in pages:
            c = data[pid][0]
            prev = [0,0]+c
            p = []
            for x,y,z in zip(prev,prev[1:],c):
                m,k = key[((y-x)%29,y,x)[mode]]
                p.append((m*(z-2*y+x)+k)%29)
            assert encode(p,key,mode)==c
            rec['plain'][pid] = to_runes(p)
        scopes.append(rec)
    for i,(s,e) in data.items():
        if i in blocks:
            continue
        rng = np.random.default_rng(seed+i)
        d = np.asarray(steps(s))
        use = np.flatnonzero(d[1:])+1
        for start in range(0,draws+1,256):
            if time.perf_counter()>deadline:
                raise TimeoutError('Affine lookup prediction')
            size = min(256,draws+1-start)
            batch = np.tile(d,(size,1))
            batch[:,use] = rng.permuted(batch[:,use],axis=1)
            if not start:
                batch[0] = d
            h,q = features(batch,mode)
            for rec in scopes:
                if i in rec['test']:
                    m,k = np.array(rec['key']).T
                    p = (m[h]*q+k[h])%29
                    rec['scores'][start:start+size] += lp[i][np.arange(len(s)-2),p].sum(axis=1)
    for r in scopes:
        z = r['scores']
        r.update(scores=z.tolist(),p=float(np.mean(z>=z[0]-1e-8)))
    return scopes


def run():
    deadline = time.perf_counter()+177
    prior = model()
    modes = []
    for mode in range(3):
        controls = []
        for parity in range(2):
            rng = random.Random(4215400+10*mode+parity)
            key = []
            for h in range(29):
                m = rng.randrange(1,29)
                k = (m*h+rng.choice([11,12,14,21,22,25,27,28]))%29 if mode==0 else rng.randrange(29)
                key.append([m,k])
            data = {pid:(encode(p,key,mode),e) for pid,p,_,e in windows((mode+parity)%4)}
            r = trial(data,mode,parity,prior,deadline,key)[0]
            controls.append(dict(truth=key,result=r,passed=r['correct']==len(r['active']) and r['p']<=.01))
        modes.append(dict(mode=mode,controls=controls,enabled=all(c['passed'] for c in controls)))
    pages = sources()
    for t in modes:
        if t['enabled']:
            data,_ = layouts(pages)
            t['unknown'] = [trial(data,t['mode'],i,prior,deadline) for i in (0,1)]
    return dict(gate_passed=any(t['enabled'] for t in modes),modes=modes,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E154-curve-visible',load(PLAN)|{'numpy':np.__version__},DEPS,run)
