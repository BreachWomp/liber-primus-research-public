"""E109. Reconsider alternative keys before scoring feedback plaintext."""
import random
import time
import numpy as np
from multiplicative_pair import (DEPS, A, B, inputs, sources, registered, load, to_indices,
                                 steps, cursor, models, estimate, crypt, transfer, PLAN as PREV)
from liberprimus.key_lists import ranked_keys

PLAN = 'experiments/pair_refine_plan.json'


def fit(ciphers,lp,lookup,deadline):
    proxies = []
    best = -np.inf
    for reverse in (False,True):
        ds = [steps(c,reverse) for c in ciphers]
        for skip in (False,True):
            _,lengths,proxy = estimate(ds,skip,lookup[int(reverse)])
            j = int(np.flatnonzero(proxy>=proxy.max()-1e-8)[0])
            proxies.append(proxy.tolist())
            if proxy[j]>best+1e-8:
                best = float(proxy[j])
                leader = (reverse,skip,j,int(lengths[j]))
    reverse,skip,j,period = leader
    a,b = int(A[j]),int(B[j])
    ds = [steps(c,reverse) for c in ciphers]
    bins = np.zeros((period,28))
    for v in ds:
        nz = v!=0
        np.add.at(bins,(cursor(v,skip)[nz]%period,v[nz]-1),1)
    scores = bins@lookup[int(reverse)][:,j*28:(j+1)*28]
    candidates = list(ranked_keys(scores.tolist(),4096))
    assert abs(best-candidates[0][1])<1e-7
    keys = np.array([t[0] for t in candidates])
    totals = np.zeros(len(keys))
    for c,v in zip(ciphers,ds):
        if time.perf_counter()>deadline:
            raise TimeoutError('Key list scoring')
        prev = c[-1 if reverse else 0]
        for delta,index in zip(v,cursor(v,skip)):
            nxt = (a*prev+b+keys[:,index%period]*delta)%29
            if delta:
                totals += lp[nxt,prev] if reverse else lp[prev,nxt]
            prev = nxt
    idx = int(np.flatnonzero(totals>=totals.max()-1e-8)[0])
    rule = dict(reverse=reverse,skip=skip,a=a,b=b,key=keys[idx].tolist())
    details = dict(proxies=proxies,residue_scores=scores.tolist(),keys=keys.tolist(),
                   final_scores=totals.tolist(),selected_rank=idx+1)
    return rule,float(totals[idx]),details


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
        rng = random.Random(3501109+i)
        rule = dict(reverse=reverse,skip=skip,
                    key=[rng.randrange(1,29) for _ in range(8)],a=a,b=b)
        truth = {}
        pos = 2750+i*6500
        for n in target:
            limit = pos+pages[n]['rune_count']
            truth[n] = held[pos:limit]
            assert len(truth[n])==limit-pos
            pos = limit
        data = {n:crypt(p,**rule,encrypt=True) for n,p in truth.items()}
        trial = evaluate(data,lp,lookup,3502109+i,499,deadline)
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
                                     lp,lookup,3503109+i,1999,deadline) for i,group in enumerate(groups)]
    return result


if __name__=='__main__':
    registered('E109-pair-refine',load(PLAN)|{'numpy':np.__version__},DEPS+[PLAN,PREV,'experiments/pair_refine.py','src/liberprimus/key_lists.py','results/E108-multiplicative-pair-58d27abe49cd.json','src/liberprimus/multiplicative_pair.py','experiments/multiplicative_pair.py'],run)
