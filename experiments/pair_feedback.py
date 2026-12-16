"""E105. Fit on separate pages, then condition the test on the entire repeat pattern."""
from itertools import product
import random
import time
import numpy as np
from marker_scan import DEPS as PRIOR, sources, inputs, load, to_indices, registered, corpus, CORPUS
from liberprimus.pair_feedback import crypt, UNITS

PLAN = 'experiments/pair_feedback_plan.json'
DEPS = PRIOR+[PLAN,'scripts/pair_supervisor.py','experiments/pair_feedback.py',
              'src/liberprimus/pair_feedback.py','results/phase34_final_validation.json']
MODES = tuple(product((False,True),repeat=3))
PAIRS = np.array(list(product(range(1,29),range(29))))
A,B = PAIRS.T
X = np.arange(28)


def tables():
    words,held,_ = inputs()
    counts = np.bincount([v for w in words for v in w],minlength=29)+.5
    p = counts/counts.sum()
    prior = np.log(np.array([((28-X)*p[:-1]+(X+1)*p[1:])/28,p[:28]+p[28]/28]))
    pairs = np.full((29,29),.5)
    train = load(CORPUS)['training_chapters']
    for row in corpus():
        if row['chapter'] in train:
            seq = [v for w in row['words'] for v in w]
            np.add.at(pairs,(seq[:-1],seq[1:]),1)
    return held,prior,np.log(pairs/pairs.sum(axis=1,keepdims=True))


def steps(c,reverse):
    return np.diff(c[::-1] if reverse else c)%29


def cursor(d,skip):
    return np.cumsum(d!=0)-1 if skip else np.arange(len(d))


def estimate(deltas,skip,prior):
    x = np.concatenate([d[d!=0]-1 for d in deltas])
    j = np.concatenate([cursor(d,skip)[d!=0] for d in deltas])
    table = prior[(np.array(UNITS)[:,None,None]*X[None,:,None]+X)%28]
    optimum = -np.inf
    for period in range(1,9):
        counts = np.bincount((j%period)*28+x,minlength=period*28).reshape(period,28)
        vals = np.einsum('rx,mxk->mrk',counts,table)
        top = vals.max(axis=2)
        for i,m in enumerate(UNITS):
            score = float(top[i].sum())
            if score>optimum+1e-8:
                optimum = score
                key = (vals[i]>=top[i,:,None]-1e-8).argmax(axis=1).tolist()
                best = (m,key)
    return best


def train_scores(ciphers,deltas,mode,m,key,lp):
    reverse,skip,swap = mode
    size = len(ciphers)
    length = max(map(len,deltas))
    ranks = np.full((length,size),-2,dtype=int)
    for i,d in enumerate(deltas):
        j = cursor(d,skip)
        ranks[:len(d),i] = np.where(d!=0,(m*(d-1)+np.array(key)[j%len(key)])%28,-1)
    prev = np.array([c[-1 if reverse else 0] for c in ciphers])[:,None]
    scores = np.zeros(len(A))
    relation = (np.arange(29)[:,None]*A+B)%29
    indices = np.arange(len(A))
    for row in ranks:
        r = row[:,None]
        y = relation[prev,indices]
        nxt = np.where(r==y,28,r) if swap else r+(r>=y)
        nxt = np.where(r<0,y,nxt)
        cost = lp[nxt,prev] if reverse else lp[prev,nxt]
        scores += np.where(r>=0,cost,0.).sum(axis=0)
        prev = nxt
    return scores


def fit(ciphers,prior,lp,deadline):
    best = -np.inf
    fits = []
    for mode in MODES:
        if time.perf_counter()>deadline:
            raise TimeoutError('Pair rule fit')
        reverse,skip,swap = mode
        ds = [steps(c,reverse) for c in ciphers]
        m,key = estimate(ds,skip,prior[int(swap)])
        scores = train_scores(ciphers,ds,mode,m,key,lp)
        j = int(np.flatnonzero(scores>=scores.max()-1e-8)[0])
        rule = dict(reverse=reverse,skip=skip,swap=swap,m=m,key=key,a=int(A[j]),b=int(B[j]))
        fits.append(dict(rule=rule,scores=scores.tolist()))
        if scores[j]>best+1e-8:
            best = float(scores[j])
            winner = rule
    return winner,best,fits


def transfer(ciphers,rule,lp,seed,draws,deadline):
    rng = np.random.default_rng(seed)
    scores = np.zeros(draws+1)
    reverse = rule['reverse']
    key = rule['key']
    for c in ciphers:
        if time.perf_counter()>deadline:
            raise TimeoutError('Conditional transfer')
        d = steps(c,False)
        x = d[d!=0]
        matrix = np.broadcast_to(d,(draws+1,len(d))).copy()
        matrix[1:,d!=0] = rng.permuted(np.broadcast_to(x,(draws,len(x))),axis=1)
        if reverse:
            matrix = (-matrix[:,::-1])%29
        prev = np.full(draws+1,c[-1 if reverse else 0])
        j = 0
        for delta in np.ascontiguousarray(matrix.T):
            y = (rule['a']*prev+rule['b'])%29
            if delta[0]:
                r = (rule['m']*(delta-1)+key[j%len(key)])%28
                nxt = np.where(r==y,28,r) if rule['swap'] else r+(r>=y)
                scores += lp[nxt,prev] if reverse else lp[prev,nxt]
                prev = nxt
            else:
                prev = y
            j += int(bool(delta[0]) or not rule['skip'])
    ge = int((scores[1:]>=scores[0]-1e-7).sum())
    p = (ge+1)/(draws+1)
    return dict(observed=float(scores[0]),null=scores[1:].tolist(),seed=seed,
                exceedances=ge,p=p,adjusted_p=min(1.,21*p))


def evaluate(data,prior,lp,seed,draws,deadline):
    train = [n for n in data if n%2==0 or n==19]
    test = [n for n in data if n not in train]
    rule,value,fits = fit([data[n] for n in train],prior,lp,deadline)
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
    held,prior,lp = tables()
    trials = []
    relations = [(20,16),(1,7),(28,5),(9,23),(17,12),(15,12),(3,9),(14,15)]
    target = list(range(15,23))
    for i,(reverse,skip,swap) in enumerate(MODES):
        rng = random.Random(3501105+i)
        a,b = relations[i]
        rule = dict(reverse=reverse,skip=skip,swap=swap,m=UNITS[i],
                    key=[rng.randrange(28) for _ in range(8)],a=a,b=b)
        truth = {}
        pos = i*6500
        for n in target:
            limit = pos+pages[n]['rune_count']
            truth[n] = held[pos:limit]
            assert len(truth[n])==limit-pos
            pos = limit
        data = {n:crypt(p,**rule,encrypt=True) for n,p in truth.items()}
        trial = evaluate(data,prior,lp,3502105+i,499,deadline)
        trial.update(injected=rule,exact=trial['rule']==rule and
                     [r['plain'] for r in trial['records']]==list(truth.values()))
        trials.append(trial)
    ok = [t for t in trials if t['exact'] and t['transfer']['adjusted_p']<=.05]
    gate = len(ok)>=6 and all(len({t['rule'][k] for t in ok})==2 for k in ('reverse','skip','swap'))
    result = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        ids = [p['page'] for p in pages if p['rune_count']]
        groups = [target,ids,[n for n in ids if n not in target]]
        result['unknown'] = [evaluate({n:to_indices(pages[n]['runes']) for n in group},
                                     prior,lp,3503105+i,1999,deadline) for i,group in enumerate(groups)]
    return result


if __name__=='__main__':
    registered('E105-pair-feedback',load(PLAN)|{'numpy':np.__version__},DEPS,run)
