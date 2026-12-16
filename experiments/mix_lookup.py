"""E141. Learn a free shift for each prior ciphertext label."""
from collections import Counter,defaultdict
import random
import time
import numpy as np
from word_equality import groups,interior
from mix_feedback import (DEPS as PRIOR,registered,load,sources,layouts,windows,inputs,to_runes)

PLAN = 'experiments/mix_lookup_plan.json'
DEPS = PRIOR+[PLAN,'experiments/mix_lookup.py']


def model():
    bank = inputs()[0]
    base = np.bincount([x for w in bank for x in w],minlength=29)+1.
    base /= base.sum()
    hist = defaultdict(lambda:29*base)
    for w in bank:
        for i,x in enumerate(w):
            hist[len(w),i][x] += 1
    return base,hist


def table(s,e,prior):
    base,hist = prior
    lp = np.tile(base,(len(s),1))
    for j,w in interior(s,e):
        for i in range(len(w)):
            row = hist[len(w),i]
            lp[i+j] = row/row.sum()
    return np.log(lp)


def encode(p,sign,key):
    prev = 0
    values = []
    for x in p:
        prev = (prev+sign*(x-key[prev]))%29
        values.append(prev)
    return values


def fit(data,lp):
    scores = np.zeros((2,29,29))
    for page,(s,_) in data.items():
        prev = np.array([0]+s[:-1])
        for k,sign in enumerate([1,-1]):
            choices = (sign*(np.array(s)-prev)[:,None]+np.arange(29))%29
            np.add.at(scores[k],prev,lp[page][np.arange(len(s))[:,None],choices])
    best = int(scores.max(axis=2).sum(axis=1).argmax())
    return (1,-1)[best],scores[best].argmax(axis=1).tolist()


def trial(data,prior,parity,seed,draws,deadline,truth=None):
    lp = {i:table(s,e,prior) for i,(s,e) in data.items()}
    scopes = []
    for name,_,ids in groups():
        ids = [i for i in data if ids is None or f'LP2-{i:02}' in ids]
        train = {i:data[i] for i in ids if i%2==parity}
        test = [i for i in ids if i%2!=parity]
        if train and test:
            sign,key = fit(train,lp)
            rec = dict(name=name,train=list(train),test=test,sign=sign,key=key,plain={},
                       scores=np.zeros(draws+1))
            if truth:
                rec.update(matches=sum(x==y for x,y in zip(key,truth[1])) if sign==truth[0] else 0)
            for i in ids:
                s,e = data[i]
                p = [(sign*(x-y)+key[y])%29 for x,y in zip(s,[0]+s[:-1])]
                assert encode(p,sign,key)==s
                rec['plain'][i] = to_runes(p)
            scopes.append(rec)
    for i,(s,e) in data.items():
        if i%2==parity:
            continue
        rng = np.random.default_rng(seed+i)
        d = np.diff(s)%29
        nz = np.flatnonzero(d)
        for start in range(0,draws+1,256):
            if time.perf_counter()>deadline:
                raise TimeoutError('Lookup test')
            size = min(256,draws+1-start)
            batch = np.tile(d,(size,1))
            batch[:,nz] = rng.permuted(batch[:,nz],axis=1)
            if not start:
                batch[0] = d
            prev = (s[0]+np.pad(np.cumsum(batch[:,:-1],axis=1),((0,0),(1,0))))%29
            for r in scopes:
                if i in r['test']:
                    p = (r['sign']*batch+np.array(r['key'])[prev])%29
                    r['scores'][start:start+size] += lp[i][np.arange(1,len(s)),p].sum(axis=1)
    for r in scopes:
        z = r['scores']
        r.update(scores=z.tolist(),p=float(np.mean(z>=z[0]-1e-8)))
    return scopes


def run():
    deadline = time.perf_counter()+177
    prior = model()
    controls = []
    for i in range(4):
        rng = random.Random(4014110+i)
        key = [rng.choice([11,12,14,21,22,25,27,28] if i<2 else range(29)) for _ in range(29)]
        sign = (-1)**i
        data = {pid:(encode(p,sign,key),e) for pid,p,_,e in windows(i)}
        tests = trial(data,prior,i%2,40142000+100*i,199,deadline,(sign,key))
        controls.append(dict(sign=sign,key=key,tests=tests))
    gate = all(t['tests'][0]['matches']==29 and t['tests'][0]['p']<=.01 for t in controls)
    pages = sources()
    out = dict(gate_passed=gate,controls=controls,numeric=pages[50],new_decryptions=[])
    if gate:
        data,_ = layouts(pages)
        out['unknown'] = [trial(data,prior,i,40141000+100*i,4999,deadline) for i in range(2)]
    return out


if __name__=='__main__':
    registered('E141-mix-lookup',load(PLAN)|{'numpy':np.__version__},DEPS,run)
