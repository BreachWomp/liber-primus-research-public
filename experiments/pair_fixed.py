"""E110. Re-benchmark the list estimator and force the E107 relation in both directions."""
import random
import time
import numpy as np
from pair_refine import (DEPS, A, B, inputs, sources, registered, load, to_indices, steps, cursor,
                         models, crypt, transfer, PLAN as PREV, ranked_keys, evaluate as general)
from multiplicative_pair import PLAN as INITIAL

PLAN = 'experiments/pair_fixed_plan.json'
OLD = 'results/E108-multiplicative-pair-58d27abe49cd.json'
SHIFTED = 'results/E109-pair-refine-1bc0156d0c88.json'


def one(ciphers,lp,lookup,deadline,reverse,skip,j,period):
    a,b = int(A[j]),int(B[j])
    ds = [steps(c,reverse) for c in ciphers]
    bins = np.zeros((period,28))
    for v in ds:
        nz = v!=0
        np.add.at(bins,(cursor(v,skip)[nz]%period,v[nz]-1),1)
    scores = bins@lookup[int(reverse)][:,j*28:(j+1)*28]
    candidates = list(ranked_keys(scores.tolist(),4096))
    assert abs(scores.max(axis=1).sum()-candidates[0][1])<1e-7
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
    return rule,float(totals[idx]),dict(rank=idx+1,size=len(keys))


def fit(ciphers,lp,lookup,deadline):
    best = -np.inf
    records = []
    for reverse in (False,True):
        a,b = (11,23) if reverse else (8,19)
        assert not reverse or (a*8%29==1 and (19*a+b)%29==0)
        for skip in (False,True):
            for period in range(1,9):
                rule,value,meta = one(ciphers,lp,lookup,deadline,reverse,skip,(a-1)*29+b,period)
                records.append(dict(rule=rule,value=value,**meta))
                if value>best+1e-8:
                    best = value
                    choice = rule
    return choice,best,records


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
    old = load(OLD)['controls']
    keys = [t['injected']['key'] for t in old+load(SHIFTED)['controls']]
    target = range(15,23)
    window = sum(pages[n]['rune_count'] for n in target)
    assert window==1903
    used = {i*6500+k+j for i in range(8) for k in (0,2750) for j in range(window)}
    indices = [j for j in range(len(held)) if j not in used][:8*window]
    assert len(set(indices))==8*window
    trials = []
    for kind in ('legacy','fresh','fixed'):
        for i in (range(0,8,2) if kind=='fixed' else range(8)):
            rule = dict(old[i]['injected'])
            if kind!='legacy':
                rng = random.Random((3515100 if kind=='fixed' else 3511100)+i)
                rule['key'] = [rng.randrange(1,29) for _ in range(8)]
                assert rule['key'] not in keys
                keys.append(rule['key'])
            if kind=='fixed':
                rule.update(a=11 if rule['reverse'] else 8,b=23 if rule['reverse'] else 19)
            truth = {}
            pos = 0
            for n in target:
                stop = pos+pages[n]['rune_count']
                truth[n] = (held[i*6500+pos:i*6500+stop] if kind=='legacy' else
                            [held[j] for j in indices[i*window+pos:i*window+stop]])
                pos = stop
            data = {n:crypt(p,**rule,encrypt=True) for n,p in truth.items()}
            if kind=='legacy':
                assert list(data.values())==[r['cipher'] for r in old[i]['records']]
            seed = dict(legacy=3510100,fresh=3512100,fixed=3514100)[kind]+i
            runner = evaluate if kind=='fixed' else general
            t = runner(data,lp,lookup,seed,499,deadline)
            if kind!='fixed':
                t['fits'] = dict(selected_rank=t['fits']['selected_rank'])
            t.update(kind=kind,case=i,injected=rule,exact=t['rule']==rule and
                     [r['plain'] for r in t['records']]==list(truth.values()))
            trials.append(t)
    ok = [t for t in trials if t['exact'] and t['transfer']['adjusted_p']<=.05]
    fresh = [t for t in ok if t['kind']=='fresh']
    gate = (len(fresh)>=6 and len({(t['rule']['reverse'],t['rule']['skip']) for t in fresh})==4
            and sum(t['kind']=='fixed' for t in ok)>=3)
    out = dict(controls=trials,gate_passed=gate,indices=indices,new_decryptions=[],numeric=pages[50])
    if gate:
        data = {n:to_indices(pages[n]['runes']) for n in target}
        out['unknown'] = evaluate(data,lp,lookup,3513100,1999,deadline)
    return out


if __name__=='__main__':
    registered('E110-pair-fixed',load(PLAN)|{'numpy':np.__version__},DEPS+[PLAN,INITIAL,PREV,
               OLD,SHIFTED,'experiments/pair_refine.py','src/liberprimus/key_lists.py',
               'src/liberprimus/multiplicative_pair.py','experiments/multiplicative_pair.py',
               'experiments/pair_fixed.py','results/E107-pair-local-e734b31643a3.json'],run)


