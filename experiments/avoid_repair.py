"""E133. Falsify local duplicate repairs by their side effects."""
import time
import numpy as np
from avoid_spacing import DEPS as PRIOR,registered,load,sources,layouts

PLAN = 'experiments/avoid_repair_plan.json'
DEPS = PRIOR+[PLAN,'experiments/avoid_repair.py']


def generate(s,mode,b,rng,check):
    n = len(s)
    if mode=='conditional':
        steps = rng.integers(1,29,(b,n-1),dtype=np.int16)
        steps[:,np.diff(s)==0] = 0
        return np.pad(np.cumsum(steps,axis=1)%29,((0,0),(1,0)))
    c = rng.integers(0,29,(b,n),dtype=np.int16)
    apply = rng.random((b,n))<.81
    shift = rng.integers(1,29,(b,n),dtype=np.int16) if mode=='R' else np.ones_like(c)
    if check:
        row = c[0].tolist()
        for i in range(1,n):
            if row[i]==row[i-1] and apply[0,i]:
                if mode=='S':
                    if i<n-1:
                        row[i],row[i+1] = row[i+1],row[i]
                else:
                    row[i] = (row[i]+int(shift[0,i]))%29
    for i in range(1,n):
        use = (c[:,i]==c[:,i-1])&apply[:,i]
        if mode=='S':
            if i<n-1:
                c[use,i],c[use,i+1] = c[use,i+1],c[use,i]
        else:
            c[use,i] = (c[use,i]+shift[use,i])%29
    if check:
        assert c[0].tolist()==row
    return c


def stats(c):
    diff = np.diff(c,axis=1)%29
    b = len(c)
    hist = np.bincount((diff+29*np.arange(b)[:,None]).ravel(),minlength=b*29).reshape(b,29)
    return np.stack((hist[:,0],(c[:,2:]==c[:,:-2]).sum(axis=1),hist[:,1:].max(axis=1)),axis=1)


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    data,_ = layouts(pages)
    models = {}
    for i,mode in enumerate(('S','D','R','conditional')):
        rng = np.random.default_rng(3913300+i)
        values = np.zeros((1999,3),dtype=np.int64)
        for s,e in data.values():
            if time.perf_counter()>deadline:
                raise TimeoutError('Repair diagnostics')
            for j in range(0,len(values),100):
                block = values[j:j+100]
                block += stats(generate(s,mode,len(block),rng,j==0))
        models[mode] = dict(mean=values.mean(axis=0).tolist(),sd=values.std(axis=0).tolist(),
                            scores=values.tolist())
    gate = all(models[m]['mean'][i]>models['R']['mean'][i]+5*models['R']['sd'][i]
               for m,i in [('S',1),('D',2)])
    out = dict(models=models,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        obs = sum(stats(np.array([s]))[0] for s,e in data.values())
        out['observed'] = obs.tolist()
        for m,t in models.items():
            raw = np.array(t['scores'])
            p = (1+np.minimum((raw<=obs).sum(axis=0),(raw>=obs).sum(axis=0)))/1000
            t['adjusted'] = np.minimum(1.,11*p).tolist()
            if m=='conditional':
                assert all(raw[:,0]==obs[0])
                t['adjusted'][0] = None
    return out


if __name__=='__main__':
    registered('E133-avoid-repair',load(PLAN)|{'numpy':np.__version__},DEPS,run)
