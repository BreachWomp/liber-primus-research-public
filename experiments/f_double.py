"""E121. Partial recovery constrained by two OF placements, with conditional null."""
from collections import Counter
import random
import time
import numpy as np
from f_carrier import DEPS as PRIOR,registered,inputs,sources,layouts,load,interior
from liberprimus.ciphers import vigenere

PLAN = 'experiments/f_double_plan.json'
CARRIER = 'results/E120-f-carrier-ce342a8f534a.json'
INTERVALS = 'results/E119-f-intervals-a180ee081bb7.json'
DEPS = PRIOR+[PLAN,CARRIER,INTERVALS,'experiments/f_double.py']
STARTS = (26,34)


def table(bank,ends):
    base = np.bincount([x for w in bank for x in w],minlength=29)+1
    base = base/base.sum()
    counts = Counter((len(w),j,x) for w in bank for j,x in enumerate(w))
    rows = []
    for a,b in zip([0]+ends,ends):
        for j in range(b-a):
            row = 29*base+[counts[b-a,j,x] for x in range(29)]
            rows.append(np.log(29*row/row.sum()))
    return np.array(rows)


def schedules(c):
    fs = [i for i,x in enumerate(c) if not x and i-1 not in STARTS]
    assert len(fs)<=10 and all(c[i+1]==0 for i in STARTS)
    matrix = np.zeros((2**len(fs),len(c)),dtype=bool)
    matrix[:,[i+1 for i in STARTS]] = True
    matrix[:,fs] = (np.arange(len(matrix))[:,None]>>np.arange(len(fs)))&1
    return matrix


def solve(c,ends,logp,period,draws,seed,deadline,truth=None):
    if time.perf_counter()>deadline:
        raise TimeoutError('Double crib')
    skip = schedules(c)
    phase = (np.cumsum(~skip,axis=1)-1)%period
    shifts = [(c[j]-3)%29 for j in STARTS]
    if shifts[0]!=shifts[1] and np.all(phase[:,26]==phase[:,34]):
        return dict(period=period,feasible=0,strict=0)
    fixed = np.full(phase.shape,-1,dtype=np.int16)
    for j,k in zip(STARTS,shifts):
        fixed[phase==phase[:,[j]]] = k
    seq = np.array(c)
    valid = ~np.any((fixed==seq)&~skip,axis=1)
    if len(c)>28*period:
        for j in range(period):
            for i in np.flatnonzero(valid):
                if len(set(seq[(phase[i]==j)&~skip[i]]))==29:
                    valid[i] = False
    allowed = seq!=0
    allowed[list(STARTS)] = False
    use = allowed.copy()
    use[:ends[0]] = False
    use[ends[-2]:] = False
    ids = np.flatnonzero(use)
    pattern = np.vstack([((fixed[:,ids]==k)*1.) for k in dict.fromkeys(shifts)])
    rows = list(dict.fromkeys(shifts))
    X = np.concatenate(np.split(pattern,len(rows)),axis=1)
    unique,index = np.unique(X,axis=0,return_index=True)
    order = np.argsort(index)
    X,index = unique[order],index[order]
    rng = np.random.default_rng(seed)
    peaks = []
    for start in range(0,draws+1,128):
        b = min(128,draws+1-start)
        vals = np.broadcast_to(seq,(b,len(seq))).copy()
        vals[:,allowed] = rng.permuted(vals[:,allowed],axis=1)
        if not start:
            vals[0] = seq
        scores = np.concatenate([logp[ids,(vals[:,ids]-k)%29] for k in rows],axis=1)@X.T
        if not start:
            best = index[scores[0].argmax()]
        peaks.extend(scores.max(axis=1).tolist())
    def predictions(i):
        return [[int(j),int((seq[j]-fixed[i,j])%29)] for j in ids if fixed[i,j]>=0]
    if truth is not None:
        p = truth
        assert valid[0] and all(p[j]==x for j,x in predictions(0))
        assert sum(logp[j,x] for j,x in predictions(0))>0
        assert peaks[0]>np.quantile(peaks[1:],.99)
    exceed = sum(z>=peaks[0]-1e-8 for z in peaks[1:])
    return dict(period=period,feasible=len(skip),strict=int(valid.sum()),patterns=len(index),
                forced=[[int(phase[best,j]),k] for j,k in zip(STARTS,shifts)],
                mask=np.flatnonzero(skip[best]).tolist(),predictions=predictions(best),
                score=peaks[0],null=peaks[1:],exceed=exceed,p=(exceed+1)/(draws+1))


def run():
    deadline = time.perf_counter()+177
    assert load(INTERVALS)['gate_passed']
    loc = load(CARRIER)['models'][0]['locations'][0]
    assert [i for i,k in Counter(j for j,_ in loc).items() if k>=2]==[27]
    assert [x for j,x in loc if j==27]==list(STARTS)
    pages = sources()
    data,_ = layouts(pages)
    c,e = data[27]
    train,held,cuts = inputs()
    logp = table(train,e)
    pool = {}
    for _,w in interior(held,sorted(cuts)):
        if 0 not in w:
            pool.setdefault(len(w),[]).append(list(w))
    controls = []
    for i,period in enumerate((8,13)):
        rng = random.Random(3701211+i)
        p = []
        for end in e:
            p.extend([3,0] if len(p) in STARTS else rng.choice(pool[end-len(p)]))
        for _ in range(1000):
            key = [rng.randrange(1,29) for j in range(period)]
            test = vigenere(p,key,decrypt=False,skip_positions=[27,35])
            if test.count(0)<=12:
                break
        assert vigenere(test,key,skip_positions=[27,35])==p
        controls.append(solve(test,e,logp,period,199,3701220+i,deadline,p))
    cases = [solve(c,e,logp,p,1999,3701210,deadline) for p in range(1,33)]
    return dict(controls=controls,gate_passed=True,cases=cases,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E121-f-double',load(PLAN)|{'numpy':np.__version__},DEPS,run)
