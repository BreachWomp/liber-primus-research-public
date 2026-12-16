"""E149. Estimate an unrestricted running increment from prefix paths."""
import time
import random
from itertools import combinations
import numpy as np
from plain_front import (DEPS as PRIOR,load,registered,sources,layouts,windows,models,
                         matrices,search,table,to_runes,measure)
from liberprimus.curvature import steps,running

PLAN = 'experiments/curve_fit_plan.json'
DEPS = PRIOR+[PLAN,'src/liberprimus/curvature.py','scripts/curve_supervisor.py','experiments/curve_fit.py']


def inject(p,key,sign):
    shift = prev = c = 0
    out = []
    for x in p:
        shift += sign*(prev-key[prev])
        c = (c+sign*x+shift)%29
        out.append(c)
        prev = x
    assert running(out,key,sign)==p
    return out


def evaluate(data,lm,rule,draws,seed,deadline):
    rng = np.random.default_rng(seed)
    key = np.asarray(rule['key'])
    lp,prior,_ = lm
    scores = np.zeros(draws+1)
    records = {}
    for i,(s,e) in data.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('Prediction')
        delta = np.asarray(steps(s))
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
            state = 0
            plain = []
            for j,y in enumerate(np.diff(v,axis=1,prepend=0).T):
                x = (rule['sign']*y+key[state])%29
                block += np.log(29)+.5*(lp[29 if j in starts else state,x]+pos[j,x])
                state = x
                if not start:
                    plain.append(int(x[0]))
            if not start:
                assert inject(plain,rule['key'],rule['sign'])==s
                records[i] = to_runes(plain)
    return dict(plain=records,scores=scores.tolist(),p=float(np.mean(scores>=scores[0]-1e-8)))


def trial(data,i,lm,deadline,control=False):
    train = {k:v for k,v in data.items() if k%4!=i}
    test = {k:v for k,v in data.items() if k%4==i}
    arrays = matrices({j:(steps(s),e) for j,(s,e) in train.items()},lm)
    options = [search(arrays,True,sign,64,deadline) for sign in [1,-1]]
    rule = max(options,key=lambda x:x['score'])
    fitted = evaluate(train,lm,rule,0,0,deadline)
    assert abs(rule['score']-fitted['scores'][0])<1e-6
    fit = dict(rule=rule,options=options,fitted=fitted['plain'])
    testrow = evaluate(test,lm,rule,199 if control else 4999,(4214910 if control else 4214920)+i,deadline)
    return dict(fold=i,fit=fit,test=testrow)


def run():
    deadline = time.perf_counter()+177
    lm = models()
    controls = []
    for i in range(4):
        rng = random.Random(4214900+i)
        key = rng.sample(range(29),29) if i==3 else [rng.randrange(29) for _ in range(29)]
        sign = (-1)**i
        truth,data = {},{}
        for pid,p,_,e in windows(i):
            truth[pid] = p
            data[pid] = inject(p,key,sign),e
        row = trial(data,i,lm,deadline,True)
        stats = measure(row['fit'],row['test'],row['test']['plain'],truth,key,sign,True)
        ok = stats['exact_fit'] and stats['exact_test'] and stats['visited']==stats['correct_visited']
        row.update(stats=stats,passed=ok and row['test']['p']<=.01 and row['fit']['rule']['sign']==sign)
        controls.append(row)
    gate = sum(t['passed'] for t in controls)>=3
    pages = sources()
    result = dict(gate_passed=gate,controls=controls,numeric=pages[50],new_decryptions=[])
    if gate:
        data,_ = layouts(pages)
        trials = [trial(data,i,lm,deadline) for i in range(4)]
        pairs = []
        for left,right in combinations(trials,2):
            a,b = left['fit']['rule'],right['fit']['rule']
            use = set(range(29))-set(a['missing'])-set(b['missing'])
            pairs.append(dict(folds=[left['fold'],right['fold']],shared=len(use),
                              equal=sum(a['key'][j]==b['key'][j] for j in use) if a['sign']==b['sign'] else None))
        result.update(trials=trials,agreement=pairs)
    return result


if __name__=='__main__':
    registered('E149-curve-fit',load(PLAN)|{'numpy':np.__version__},DEPS,run)
