"""E108. Joint pair and multiplier estimation using conditional residual histograms."""
import random
import time
import numpy as np
from pair_feedback import (DEPS, A, B, inputs, sources, registered, load, to_indices, corpus, CORPUS,
                           steps, cursor)
from liberprimus.multiplicative_pair import crypt

PLAN = 'experiments/multiplicative_pair_plan.json'
X = np.arange(1,29)


def models():
    pairs = np.zeros((29,29))
    train = load(CORPUS)['training_chapters']
    for row in corpus():
        if row['chapter'] in train:
            seq = [v for w in row['words'] for v in w]
            np.add.at(pairs,(seq[:-1],seq[1:]),1)
    lp = np.log((pairs+.5)/(pairs+.5).sum(axis=1,keepdims=True))
    lookup = []
    for counts in (pairs,pairs.T):
        freq = np.full((len(A),29),.5)
        for i,j in np.ndindex(29,29):
            freq[np.arange(len(A)),(j-A*i-B)%29] += counts[i,j]
        freq[:,0] = 0
        log = np.log(freq[:,1:]/freq.sum(axis=1,keepdims=True))
        lookup.append(np.ascontiguousarray(log[:,(X[:,None]*X)%29-1].transpose(2,0,1)).reshape(28,-1))
    return lp,lookup


def estimate(ds,skip,table):
    d = np.concatenate([v[v!=0] for v in ds])
    j = np.concatenate([cursor(v,skip)[v!=0] for v in ds])
    keys = np.ones((len(A),8),dtype=int)
    lengths = np.zeros(len(A),dtype=int)
    best = np.full(len(A),-np.inf)
    for period in range(1,9):
        counts = np.bincount((j%period)*28+d-1,minlength=period*28).reshape(period,28)
        scores = (counts@table).reshape(period,len(A),28)
        top = scores.max(axis=2)
        total = top.sum(axis=0)
        improves = total>best+1e-8
        keys[improves,:period] = (scores>=top[:,:,None]-1e-8).argmax(axis=2).T[improves]+1
        lengths[improves] = period
        best[improves] = total[improves]
    return keys,lengths,best


def fit(ciphers,lp,lookup,deadline):
    fits = []
    best = -np.inf
    for reverse in (False,True):
        ds = [steps(c,reverse) for c in ciphers]
        for skip in (False,True):
            if time.perf_counter()>deadline:
                raise TimeoutError('Fit')
            keys,lengths,proxy = estimate(ds,skip,lookup[int(reverse)])
            pattern = keys[np.arange(len(A)),np.arange(max(map(len,ds)))[:,None]%lengths]
            scores = np.zeros(len(A))
            for c,d in zip(ciphers,ds):
                prev = c[-1 if reverse else 0]
                for delta,j in zip(d,cursor(d,skip)):
                    nxt = (A*prev+B+pattern[j]*delta)%29
                    if delta:
                        scores += lp[nxt,prev] if reverse else lp[prev,nxt]
                    prev = nxt
            index = int(np.flatnonzero(scores>=scores.max()-1e-8)[0])
            rule = dict(reverse=reverse,skip=skip,a=int(A[index]),b=int(B[index]),
                        key=keys[index,:lengths[index]].tolist())
            fits.append(dict(rule=rule,scores=scores.tolist(),proxy=proxy.tolist(),
                             keys=[k[:l].tolist() for k,l in zip(keys,lengths)]))
            if scores[index]>best+1e-8:
                best = float(scores[index])
                winner = rule
    return winner,best,fits


def transfer(ciphers,rule,lp,seed,draws,deadline):
    rng = np.random.default_rng(seed)
    scores = np.zeros(draws+1)
    key = rule['key']
    reverse = rule['reverse']
    for c in ciphers:
        if time.perf_counter()>deadline:
            raise TimeoutError('Test')
        d = steps(c,False)
        x = d[d!=0]
        matrix = np.broadcast_to(d,(draws+1,len(d))).copy()
        matrix[1:,d!=0] = rng.permuted(np.broadcast_to(x,(draws,len(x))),axis=1)
        if reverse:
            matrix = (-matrix[:,::-1])%29
        prev = np.full(draws+1,c[-1 if reverse else 0])
        for delta,j in zip(np.ascontiguousarray(matrix.T),cursor(matrix[0],rule['skip'])):
            nxt = (rule['a']*prev+rule['b']+key[j%len(key)]*delta)%29
            if delta[0]:
                scores += lp[nxt,prev] if reverse else lp[prev,nxt]
            prev = nxt
    ge = int((scores[1:]>=scores[0]-1e-7).sum())
    p = (ge+1)/(draws+1)
    return dict(observed=float(scores[0]),null=scores[1:].tolist(),seed=seed,
                exceedances=ge,p=p,adjusted_p=min(1.,21*p))


def evaluate(data,lp,lookup,seed,draws,deadline):
    train = [n for n in data if n%2==0 or n==19]
    test = [n for n in data if n not in train]
    rule,value,fits = fit([data[n] for n in train],lp,lookup,deadline)
    t = transfer([data[n] for n in test],rule,lp,seed,draws,deadline)
    totals = [0.,0.]
    counts = [0,0]
    records = []
    for n,c in data.items():
        p = crypt(c,**rule)
        assert crypt(p,**rule,encrypt=True)==c
        score = sum(float(lp[p[i-1],p[i]]) for i in range(1,len(c)) if c[i-1]!=c[i])
        totals[int(n in test)] += score
        counts[int(n in test)] += sum(x!=y for x,y in zip(c,c[1:]))
        records.append(dict(page=f'LP2-{n:02}',training=n in train,plain=p,cipher=c,score=score))
    assert abs(value-totals[0])<1e-7 and abs(totals[1]-t['observed'])<1e-7
    return dict(rule=rule,train_score=value,fits=fits,transfer=t,records=records,scored=counts)


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    held = inputs()[1]
    lp,lookup = models()
    trials = []
    relations = [(20,16),(1,7),(28,5),(9,23),(17,12),(15,12),(3,9),(14,15)]
    target = list(range(15,23))
    for i,(a,b) in enumerate(relations):
        reverse,skip = bool(i//4),bool((i//2)%2)
        rng = random.Random(3501108+i)
        rule = dict(reverse=reverse,skip=skip,
                    key=[rng.randrange(1,29) for _ in range(8)],a=a,b=b)
        truth = {}
        pos = i*6500
        for n in target:
            limit = pos+pages[n]['rune_count']
            truth[n] = held[pos:limit]
            assert len(truth[n])==limit-pos
            pos = limit
        data = {n:crypt(p,**rule,encrypt=True) for n,p in truth.items()}
        trial = evaluate(data,lp,lookup,3502108+i,499,deadline)
        trial.update(injected=rule,exact=trial['rule']==rule and
                     [r['plain'] for r in trial['records']]==list(truth.values()))
        trials.append(trial)
    ok = [t for t in trials if t['exact'] and t['transfer']['adjusted_p']<=.05]
    gate = len(ok)>=6 and len({(t['rule']['reverse'],t['rule']['skip']) for t in ok})==4
    result = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        ids = [p['page'] for p in pages if p['rune_count']]
        groups = [target,ids,[n for n in ids if n not in target]]
        result['unknown'] = [evaluate({n:to_indices(pages[n]['runes']) for n in group},
                                     lp,lookup,3503108+i,1999,deadline) for i,group in enumerate(groups)]
    return result


if __name__=='__main__':
    registered('E108-multiplicative-pair',load(PLAN)|{'numpy':np.__version__},DEPS+[PLAN,'src/liberprimus/multiplicative_pair.py','experiments/multiplicative_pair.py'],run)
