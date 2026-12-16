"""E115. Fit a shared key on word starts, test on internal transitions."""
import random
import time
import numpy as np
from boundary_transfer import DEPS as PRIOR,layouts,sources,inputs,registered,load
from liberprimus.state_reset import crypt,flags

PLAN = 'experiments/state_reset_plan.json'
DEPS = PRIOR+[PLAN,'src/liberprimus/state_reset.py','experiments/state_reset.py',
             'results/E114-word-equality-1f32f3d8bd75.json']
A,B = np.repeat(np.arange(1,29),29),np.tile(np.arange(29),28)
TARGET = tuple(range(15,23))


def language(words,reverse):
    starts = np.full(29,.5)
    pairs = np.full((29,29),.5)
    for word in words:
        seq = word[::-1] if reverse else word
        starts[seq[0]] += 1
        for x,y in zip(seq,seq[1:]):
            pairs[x,y] += 1
    return np.log(starts/starts.sum()),np.log(pairs/pairs.sum(axis=1,keepdims=True))


def prepare(c,ends,reverse):
    return np.diff(c[::-1] if reverse else c,prepend=0)%29,np.array(flags(c,ends,reverse))


def shortlist(ds,logstart):
    indices = np.concatenate([np.flatnonzero(mask) for d,mask in ds])
    values = np.concatenate([d[mask] for d,mask in ds])
    scale = np.arange(29)[:,None]*np.arange(1,29)
    table = logstart[(scale[:,None,:]+np.arange(29)[None,:,None])%29]
    candidates = []
    for period in range(1,9):
        counts = np.bincount((indices%period)*29+values,minlength=period*29).reshape(period,29)
        scores = np.einsum('px,xhk->hpk',counts,table)
        peak = scores.max(axis=2)
        keys = (scores>=peak[:,:,None]-1e-8).argmax(axis=2)+1
        for h,total in enumerate(peak.sum(axis=1)):
            candidates.append((float(total),h,keys[h].tolist()))
    chosen = []
    while candidates and len(chosen)<4:
        top = max(s for s,h,k in candidates)
        best = min((v for v in candidates if v[0]>=top-1e-8),key=lambda v:(v[1],len(v[2]),v[2]))
        chosen.append(best)
        candidates.remove(best)
    return chosen


def fit(train,models,deadline):
    best = -np.inf
    records = []
    for reverse in (False,True):
        logstart,lp = models[reverse]
        ds = [prepare(c,ends,reverse) for c,ends in train]
        for base,h,key in shortlist(ds,logstart):
            if time.perf_counter()>deadline:
                raise TimeoutError('Reset fit')
            scores = np.full(len(A),base)
            for d,mask in ds:
                prev = None
                for i,x in enumerate(d):
                    step = x*key[i%len(key)]
                    if mask[i]:
                        nxt = (h+step)%29
                    else:
                        nxt = (A*prev+B+step)%29
                        scores += lp[prev,nxt]
                    prev = nxt
            j = int(np.flatnonzero(scores>=scores.max()-1e-8)[0])
            r = dict(reverse=reverse,h=h,a=int(A[j]),b=int(B[j]),key=key)
            records.append(dict(rule=r,starts=base,scores=scores.tolist()))
            if scores[j]>best+1e-8:
                best = float(scores[j])
                winner = r
    return winner,best,records


def transfer(test,lp,r,seed,draws,deadline):
    rng = np.random.default_rng(seed)
    scores = np.zeros(draws+1)
    key = r['key']
    for c,ends in test:
        if time.perf_counter()>deadline:
            raise TimeoutError('Reset prediction')
        d,mask = prepare(c,ends,r['reverse'])
        matrix = np.tile(d,(draws+1,1))
        for kind in (True,False):
            pick = (mask==kind)&(d!=0)
            pick[0] = False
            matrix[1:,pick] = rng.permuted(np.broadcast_to(d[pick],(draws,int(pick.sum()))),axis=1)
        prev = None
        for i,col in enumerate(np.ascontiguousarray(matrix.T)):
            step = key[i%len(key)]*col
            if mask[i]:
                nxt = (r['h']+step)%29
            else:
                nxt = (r['a']*prev+r['b']+step)%29
                if d[i]:
                    scores += lp[prev,nxt]
            prev = nxt
    ge = int((scores[1:]>=scores[0]-1e-7).sum())
    p = (ge+1)/(draws+1)
    return dict(observed=float(scores[0]),seed=seed,null=scores[1:].tolist(),exceedances=ge,
                p=p,adjusted_p=min(1.,p*21))


def evaluate(data,models,seed,draws,deadline):
    train = {n:v for n,v in data.items() if not n%2 or n==19}
    test = {n:v for n,v in data.items() if n not in train}
    rule,score,fits = fit(list(train.values()),models,deadline)
    first,lp = models[rule['reverse']]
    t = transfer(list(test.values()),lp,rule,seed,draws,deadline)
    records = []
    totals = [0.,0.]
    counts = [0,0]
    for n,(c,ends) in sorted(data.items()):
        p = crypt(c,ends,**rule)
        assert crypt(p,ends,**rule,encrypt=True)==c
        records.append(dict(page=f'LP2-{n:02}',training=n in train,ends=ends,cipher=c,plain=p))
        d,mask = prepare(c,ends,rule['reverse'])
        if rule['reverse']:
            p = p[::-1]
        j = int(n in test)
        for i,x in enumerate(p):
            if not j or (not mask[i] and d[i]):
                totals[j] += float(first[x] if mask[i] else lp[p[i-1],x])
                counts[j] += 1
    assert abs(score-totals[0])<1e-7 and abs(totals[1]-t['observed'])<1e-7
    return dict(rule=rule,train_score=score,fits=fits,transfer=t,records=records,scored=counts)


def synthetic(pages,held,cuts,i):
    a,b = [(20,16),(1,7),(28,5),(9,23),(17,12),(15,12),(3,9),(14,15)][i]
    rng = random.Random(3601115+i)
    rule = dict(reverse=bool(i%2),a=a,b=b,h=rng.randrange(29),key=[rng.randrange(1,29) for _ in range(8)])
    pos = 6500*i
    truth,data = {},{}
    for n in TARGET:
        length = pages[n]['rune_count']
        truth[n] = held[pos:pos+length]
        ends = [j for j in range(1,length) if pos+j in cuts]+[length]
        data[n] = crypt(truth[n],ends,**rule,encrypt=True),ends
        pos += length
    return rule,truth,data


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    words,held,cuts = inputs()
    models = [language(words,r) for r in (False,True)]
    trials = []
    for i in range(8):
        rule,truth,data = synthetic(pages,held,cuts,i)
        t = evaluate(data,models,3602115+i,499,deadline)
        t.update(injected=rule,exact=t['rule']==rule and [r['plain'] for r in t['records']]==list(truth.values()))
        trials.append(t)
    ok = [t for t in trials if t['exact'] and t['transfer']['adjusted_p']<=.05]
    gate = len(ok)>=6 and len({t['rule']['reverse'] for t in ok})==2
    out = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        raw,_ = layouts(pages)
        scopes = [list(raw),TARGET,[n for n in raw if n not in TARGET]]
        out['unknown'] = [evaluate({n:raw[n] for n in ids},models,3603115+i,1999,deadline)
                          for i,ids in enumerate(scopes)]
    return out


if __name__=='__main__':
    registered('E115-state-reset',load(PLAN)|{'numpy':np.__version__},DEPS,run)
