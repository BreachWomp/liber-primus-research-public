"""E142. Simultaneous prefix decoding with a partial table."""
from collections import Counter
import random
import time
import numpy as np
from mix_lookup import DEPS as PRIOR,registered,load,sources,layouts,windows,inputs,to_runes,model,table
from hold_keys import language
from liberprimus.plain_table import transform,reconstruct

PLAN = 'experiments/plain_front_plan.json'
DEPS = PRIOR+[PLAN,'scripts/plain_supervisor.py','experiments/plain_front.py','src/liberprimus/plain_table.py']


def models():
    freq = Counter(x for w in inputs()[0] for x in w)
    order = np.array(sorted(range(29),key=lambda x:(-freq[x],x)))
    return language(),model(),order


def matrices(data,lm):
    lp,prior,order = lm
    sizes = np.array([len(s) for s,e in data.values()],dtype=np.int16)
    shape = len(sizes),int(max(sizes))
    raw = np.zeros(shape,dtype=np.int16)
    positional = np.zeros(shape+(29,))
    cuts = np.zeros(shape,dtype=bool)
    for i,(s,e) in enumerate(data.values()):
        raw[i,:len(s)] = s
        positional[i,:len(s)] = table(s,e,prior)
        cuts[i,[0]+e[:-1]] = True
    return raw,sizes,positional,cuts,lp,order


def search(arrays,difference,sign,width,deadline):
    raw,sizes,position,cuts,lp,order = arrays
    seq = sign*(np.diff(raw,axis=1,prepend=0) if difference else raw)
    count = len(raw)
    pos = np.zeros((1,count),dtype=np.int16)
    prev = np.zeros_like(pos)
    keys = np.full((1,29),-1,dtype=np.int16)
    scores = np.zeros(1)
    visits = 0
    for step in range(29):
        if time.perf_counter()>deadline:
            raise TimeoutError('Prefix search')
        active = pos<sizes
        if not active.any():
            break
        ids = np.arange(len(keys))
        hist = np.bincount((prev+ids[:,None]*29)[active],minlength=len(keys)*29).reshape(-1,29)
        choices = order[hist[:,order].argmax(axis=1)]
        parents,values = np.nonzero((hist.sum(axis=1)[:,None]>0)|(np.arange(29)==0))
        keys = keys[parents]
        pos,prev = pos[parents],prev[parents]
        scores = scores[parents]
        use = hist[parents].sum(axis=1)>0
        keys[np.flatnonzero(use),choices[parents[use]]] = values[use]
        row,page = np.nonzero(active[parents]&(prev==choices[parents,None]))
        while len(row):
            visits += len(row)
            j = pos[row,page]
            before = prev[row,page]
            x = (seq[page,j]+keys[row,before])%29
            gains = np.log(29)+.5*(lp[np.where(cuts[page,j],29,before),x]+position[page,j,x])
            scores += np.bincount(row,weights=gains,minlength=len(scores))
            pos[row,page] += 1
            prev[row,page] = x
            keep = (pos[row,page]<sizes[page])&(keys[row,x]>=0)
            row,page = row[keep],page[keep]
        winners = np.argsort(-scores,kind='stable')[:width]
        scores,keys,pos,prev = scores[winners],keys[winners],pos[winners],prev[winners]
    assert np.all(pos==sizes)
    return dict(difference=difference,sign=sign,score=float(scores[0]),visits=visits,
                key=np.maximum(keys[0],0).tolist(),missing=np.flatnonzero(keys[0]<0).tolist())


def evaluate(data,lm,rule,draws,seed,deadline):
    rng = np.random.default_rng(seed)
    key = np.array(rule['key'])
    lp,prior,_ = lm
    scores = np.zeros(draws+1)
    records = {}
    for i,(s,e) in data.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('Prediction')
        delta = np.diff([0]+s)%29
        use = np.flatnonzero(delta[1:])+1
        pos = table(s,e,prior)
        starts = set([0]+e[:-1])
        for start in range(0,len(scores),512):
            block = scores[start:start+512]
            v = np.tile(delta,(len(block),1))
            if draws:
                v[:,use] = rng.permuted(v[:,use],axis=1)
                if start==0:
                    v[0] = delta
            if not rule['difference']:
                v = np.cumsum(v,axis=1)%29
            state = 0
            plain = []
            for j,y in enumerate(v.T):
                x = (rule['sign']*y+key[state])%29
                block += np.log(29)+.5*(lp[29 if j in starts else state,x]+pos[j,x])
                state = x
                if not start:
                    plain.append(int(x[0]))
            if not start:
                assert transform(plain,rule['key'],rule['sign'],difference=rule['difference'],decrypt=False)==s
                records[i] = to_runes(plain)
    return dict(plain=records,scores=scores.tolist(),p=float(np.mean(scores>=scores[0]-1e-8)))


def fit(data,lm,width,deadline):
    arrays = matrices(data,lm)
    options = [search(arrays,d,s,width,deadline) for d in (True,False) for s in (1,-1)]
    rule = max(options,key=lambda r:r['score'])
    fitted = evaluate(data,lm,rule,0,0,deadline)
    assert abs(rule['score']-fitted['scores'][0])<1e-6
    return dict(rule=rule,options=options,fitted=fitted['plain'])


def sample(i):
    rng = random.Random(4114200+i)
    key = [rng.choice([11,12,14,21,22,25,27,28] if i==1 else range(29)) for _ in range(29)]
    if i==3:
        key = rng.sample(range(29),29)
    sign = (-1)**i
    diff = i<2
    train,test,truth = {},{},{}
    for pid,p,_,e in windows(i):
        s = transform(p,key,sign,difference=diff,decrypt=False)
        implied = reconstruct(p,s,sign,difference=diff)
        assert all(v is None or v==key[j] for j,v in enumerate(implied))
        truth[pid] = p
        (test if pid%4==i else train)[pid] = s,e
    return train,test,truth,key,sign,diff


def measure(fitrow,trial,test,truth,key,sign,diff):
    rule = fitrow['rule']
    assert set(fitrow['fitted']).isdisjoint(test)
    freq = Counter(x for j in fitrow['fitted'] for x in [0]+truth[j][:-1])
    rec = dict(key=key,sign=sign,difference=diff,counts=[freq[i] for i in range(29)],
               correct_visited=sum(key[j]==rule['key'][j] for j in freq),visited=len(freq),
               exact_fit=all(w==to_runes(truth[j]) for j,w in fitrow['fitted'].items()),
               exact_test=all(w==to_runes(truth[j]) for j,w in trial['plain'].items()))
    for name,pages in [('train',fitrow['fitted']),('test',trial['plain'])]:
        rec[name+'_errors'] = sum(a!=b for j,w in pages.items() for a,b in zip(w,to_runes(truth[j]),strict=True))
    return rec


def run():
    deadline = time.perf_counter()+177
    lm = models()
    controls = []
    for i in range(4):
        train,test,truth,key,sign,diff = sample(i)
        fitrow = fit(train,lm,64,deadline)
        trial = evaluate(test,lm,fitrow['rule'],199,4114210+i,deadline)
        rec = measure(fitrow,trial,test,truth,key,sign,diff)
        controls.append(dict(fit=fitrow,test=trial,stats=rec))
    good = [r for r in controls if r['stats']['exact_fit'] and
            r['stats']['visited']==r['stats']['correct_visited']]
    gate = len(good)>=3 and len(set(t['stats']['difference'] for t in good))==2
    gate &= sum(t['test']['p']<=.01 for t in controls)>=3
    return dict(gate_passed=gate,controls=controls,numeric=sources()[50],new_decryptions=[])


if __name__=='__main__':
    registered('E142-plain-front',load(PLAN)|{'numpy':np.__version__},DEPS,run)
