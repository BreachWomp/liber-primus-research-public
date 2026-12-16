"""E135. Simultaneous evidence against every ordinary or held shift mixture."""
from itertools import product
import math
import time
import numpy as np
from avoid_words import DEPS as PRIOR,registered,load,sources,layouts,interior,inputs,windows
from liberprimus.mixture import factors_for,maximum,encrypt_steps,values

PLAN = 'experiments/mix_envelope_plan.json'
DEPS = PRIOR+[PLAN,'scripts/mix_supervisor.py','experiments/mix_envelope.py','src/liberprimus/mixture.py']


def banks():
    train = inputs()[0]
    return {n:np.array([w for w in train if len(w)==n],dtype=np.int16) for n in range(2,11)}


def words_by_length(data):
    groups = {n:[] for n in range(2,11)}
    for s,e in data.values():
        for j,w in interior(s,e):
            if len(w) in groups:
                groups[len(w)].append(w)
    return {n:np.array(w,dtype=np.int16).reshape(-1,n) for n,w in groups.items()}


def reference(rate):
    return np.array([rate]+[(1-rate)/28]*28)


def result(logs):
    total = math.fsum(logs.values())
    return dict(by_length=logs,log=total,adjusted=min(1.,8*math.exp(-max(0.,total))))


def evaluate(words,model,hold=False,rng=None):
    out = {}
    for n,w in words.items():
        d = np.diff(w,axis=1)%29 if rng is None else encrypt_steps(w,rng.integers(29,size=(len(w),n-1)),hold)
        out[n] = float(np.log(values(d,model[n])).sum())
    return result(out)


def controls(sizes,b,hold,model,q,seed):
    rng = np.random.default_rng(seed)
    logs = [{},{},{}]
    ceilings = {}
    for n,bank in b.items():
        f = model[n]
        ceiling,adversary = maximum(bank,hold,f)
        ceilings[n] = ceiling
        assert ceiling<=1+1e-10
        if n<=3:
            literal = max(float(values(encrypt_steps(bank,d,hold),f).mean())
                          for d in product(range(29),repeat=n-1))
            assert abs(literal-ceiling)<1e-9
        for k in range(3):
            shape = (sizes[n],n-1)
            w = bank[rng.integers(len(bank),size=sizes[n])]
            delta = (encrypt_steps(w,rng.integers(29,size=shape) if k==0 else adversary,hold)
                     if k<2 else rng.choice(29,size=shape,p=q))
            logs[k][n] = float(np.log(values(delta,f)).sum())
    return dict(seed=seed,ceilings=ceilings,trials=[result(x) for x in logs])


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    data,_ = layouts(pages)
    words = words_by_length(data)
    sizes = {n:len(w) for n,w in words.items()}
    b = banks()
    cases = []
    for hold in (False,True):
        for rate in (1/150,1/80):
            q = reference(rate)
            fits = {n:factors_for(bank,hold,q) for n,bank in b.items()}
            for j in range(2):
                if time.perf_counter()>deadline:
                    raise TimeoutError('Mixture gate')
                model = {n:v[0][j] for n,v in fits.items()}
                record = controls(sizes,b,hold,model,q,4013500+len(cases))
                cases.append(dict(hold=hold,rate=rate,kind=('average','single')[j],
                                  factors={n:v.tolist() for n,v in model.items()},
                                  diagnostics={n:v[1] for n,v in fits.items()},controls=record))
    gate = all(t['adjusted']>.05 for c in cases for t in c['controls']['trials'][:2])
    gate &= all(any(c['controls']['trials'][2]['adjusted']<=.05 for c in cases if c['hold']==h)
                for h in (False,True))
    if gate:
        alt = data.copy()
        s,e = alt[35]
        alt[35] = s,[j for j in e if j!=80]
        natural = [words_by_length({pid:(p,e) for pid,p,key,e in windows(i)}) for i in range(4)]
        for c in cases:
            model = {n:np.array(f) for n,f in c['factors'].items()}
            rng = np.random.default_rng(c['controls']['seed'])
            c.update(unknown=evaluate(words,model),alternate=evaluate(words_by_length(alt),model),
                     held=[evaluate(w,model,c['hold'],rng) for w in natural])
    return dict(gate_passed=gate,cases=cases,sizes=sizes,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E135-mix-envelope',load(PLAN)|{'numpy':np.__version__},DEPS,run)
