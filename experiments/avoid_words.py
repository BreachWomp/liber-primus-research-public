"""E130. Full-word dependence check for E128."""
from itertools import product
import time
import random
from collections import Counter
import numpy as np
from word_equality import interior,groups,layouts
from hold_bound import DEPS as PRIOR,registered,inputs,sources,load,hold_transform,windows,cdf
from liberprimus.avoid_words import optimize,events
from liberprimus.avoid import transform

PLAN = 'experiments/avoid_words_plan.json'
DEPS = PRIOR+[PLAN,'scripts/avoid_supervisor.py','experiments/avoid_words.py',
              'src/liberprimus/avoid_words.py','src/liberprimus/avoid.py']


def hit(w):
    return any(a==b for a,b in zip(w,w[1:]))


def literal(w,t,hold):
    key = [5]
    for v in t:
        key.append((key[-1]-v)%29)
    if hold:
        c,j = hold_transform(w,key,decrypt=False)
        assert hold_transform(c,key)==(list(w),j)
    else:
        c = transform(w,key,None,decrypt=False)
        assert transform(c,key,None)==list(w)
    return hit(c)


def short(bank,hold):
    # Literal vector encryption of all local targets with multiplicities.
    patterns = Counter(bank)
    words = np.array(list(patterns),dtype=np.int16)
    n = words.shape[1]
    advances = np.cumsum(words[:,:-1]!=0,axis=1) if hold else np.tile(np.arange(1,n),(len(words),1))
    shifts = np.array(list(product(range(29),repeat=n-1)),dtype=np.int16)
    minimum = len(bank)
    for i in range(0,len(shifts),128):
        k = -np.cumsum(shifts[i:i+128],axis=1,dtype=np.int16)%29
        k = np.pad(k,((0,0),(1,0)))
        v = (k[:,advances]+words[:,1:])%29
        h = (v[:,:,0]==words[:,0])|np.any(np.diff(v,axis=2)==0,axis=2)
        minimum = min(minimum,int((h@np.array(list(patterns.values()))).min()))
    return minimum


def summary(data,models):
    counts = {}
    for name,_,ids in groups():
        words = [w for pid,(s,e) in data.items() if ids is None or f'LP2-{pid:02}' in ids
                 for _,w in interior(s,e) if 2<=len(w)<=14]
        probs = [models[len(w)]['lower']/models[len(w)]['n'] for w in words]
        k = sum(map(hit,words))
        counts[name] = dict(n=len(words),hits=k,expected=sum(probs),adjusted=min(1.,22*cdf(probs,k)))
    return counts


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    data,_ = layouts(pages)
    train = inputs()[0]
    banks = {l:[tuple(w) for w in train if len(w)==l] for l in range(2,15)}
    lengths = [len(w) for s,e in data.values() for _,w in interior(s,e) if len(w)>=2]
    allcases = []
    for hold in [False,True]:
        models = {}
        for l,bank in banks.items():
            if time.perf_counter()>deadline:
                raise TimeoutError('Word minima')
            r = optimize(bank,hold)
            assert r['lower']<=r['upper']==sum(literal(w,r['witness'],hold) for w in bank)
            if l<=4:
                assert r['lower']==r['upper']==short(bank,hold)
            models[l] = r
        q = [models[l]['lower']/models[l]['n'] for l in lengths]
        rng = random.Random(3913000+int(hold))
        trials = []
        for avoid in [False,True]:
            k = 0
            for l in lengths:
                for _ in range(1000):
                    yes = literal(rng.choice(banks[l]),models[l]['witness'],hold)
                    if not yes or not avoid:
                        break
                else:
                    raise TimeoutError('Rejection bound')
                k += yes
            trials.append(dict(hits=k,adjusted=min(1.,22*cdf(q,k))))
        external = []
        for i in range(4):
            items = [w for pid,s,key,e in windows(i) for _,w in interior(s,e) if 2<=len(w)<=14]
            external.append(dict(n=len(items),hits=sum(literal(w,models[len(w)]['witness'],hold) for w in items)))
        allcases.append(dict(hold=hold,models=models,trials=trials,external=external,
                             powered=22*cdf(q,0)<=.05))
    gate = all(r['trials'][0]['adjusted']>.05 and (not r['powered'] or r['trials'][1]['adjusted']<=.05)
               for r in allcases)
    if gate:
        alt = data.copy()
        s,e = alt[35]
        alt[35] = s,[j for j in e if j!=80]
        for r in allcases:
            r.update(unknown=summary(data,r['models']),alternate=summary(alt,r['models'])['pooled'])
    return dict(cases=allcases,numeric=pages[50],gate_passed=gate,new_decryptions=[])


if __name__=='__main__':
    registered('E130-avoid-words',load(PLAN)|{'numpy':np.__version__},DEPS,run)
