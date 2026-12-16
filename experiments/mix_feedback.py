"""E139. Exact scan of switches controlled by the preceding plaintext."""
from itertools import product
from collections import Counter
import time
import numpy as np
from hold_keys import language,DEPS as OLD,to_runes
from mix_envelope import DEPS as PRIOR,registered,load,sources,layouts,inputs,windows
from liberprimus.switch import transform,memberships

PLAN = 'experiments/mix_feedback_plan.json'
DEPS = PRIOR+OLD+[PLAN,'src/liberprimus/switch.py','experiments/mix_feedback.py']
RULES = list(product(range(7),(1,-1),range(29),range(29)))


def scan(delta,ends,lp,params,tables):
    cls,sign,a,b = params
    state = np.zeros(len(cls),dtype=np.int16)
    score = np.zeros(len(cls))
    for j,d in enumerate(delta):
        shift = np.where(tables[cls,state],b,a)
        y = (sign*d+shift)%29
        score += lp[29 if j==0 or j in ends else state,y]
        state = y
    win = int(score.argmax())
    return win,int(state[win]),float(score[win])


def trial(c,e,lp,params,tables,draws,seed,deadline):
    if time.perf_counter()>deadline:
        raise TimeoutError('Switch deadline')
    split = next(i for i in e if 5*i>=3*len(c))
    assert split<len(c)
    diff = np.diff(np.array([0]+c,dtype=np.int16))%29
    ends = set(e)
    win,state,train = scan(diff[:split],ends,lp,params,tables)
    k,sign,a,b = RULES[win]
    flags = tables[k].tolist()
    p = transform(c,flags,sign,[a,b])
    assert transform(p,flags,sign,[a,b],decrypt=False)==c and p[split-1]==state
    ds = np.tile(diff[split:],(draws+1,1))
    use = ds[0]!=0
    rng = np.random.default_rng(seed)
    ds[1:,use] = rng.permuted(ds[1:,use],axis=1)
    scores = np.zeros(draws+1)
    branch = [0,0]
    for j,d in enumerate(ds.T,split):
        y = (sign*d+np.where(tables[k,state],b,a))%29
        scores += lp[29 if j in ends else state,y]
        assert y[0]==p[j]
        branch[flags[p[j-1]]] += 1
        state = y
    high = int(sum(scores[1:]>=scores[0]-1e-8))
    return dict(seed=seed,split=split,rule=RULES[win],plain=to_runes(p),suffix_visits=branch,
                train=train,scores=scores.tolist(),p=(high+1)/(draws+1))


def run():
    deadline = time.perf_counter()+177
    counts = Counter(x for w in inputs()[0] for x in w)
    flags = memberships(sorted(range(29),key=lambda x:(-counts[x],x))[:14])
    params = np.array(RULES,dtype=np.int16).T
    tables = np.array(flags,dtype=bool)
    lp = language()
    controls = []
    for i,sign in enumerate([1,-1]):
        sample = [(pid,p,e) for pid,p,key,e in windows(i) if len(p)>=200][:7]
        for j,(pid,p,e) in enumerate(sample):
            key = ([21,28],[27,14])[i]
            c = transform(p,flags[j],sign,key,decrypt=False)
            t = trial(c,e,lp,params,tables,199,4014000+len(controls),deadline)
            t.update(exact=t['plain']==to_runes(p),injected=[j,sign,*key])
            controls.append(t)
    gate = sum(t['exact'] for t in controls)>=12 and sum(t['p']<=.05 for t in controls)>=12
    pages = sources()
    out = dict(gate_passed=gate,flags=flags,controls=controls,numeric=pages[50],new_decryptions=[])
    if gate:
        data,_ = layouts(pages)
        trials = {pid:trial(c,e,lp,params,tables,4999,4013900+pid,deadline)
                  for pid,(c,e) in data.items()}
        pool = np.sum([t['scores'] for t in trials.values()],axis=0)
        out['unknown'] = dict(pages=trials,pooled=pool.tolist(),p=float(np.mean(pool>=pool[0]-1e-8)))
    return out


if __name__=='__main__':
    registered('E139-mix-feedback',load(PLAN)|{'numpy':np.__version__},DEPS,run)
