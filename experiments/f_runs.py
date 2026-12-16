"""E122. Coincidence search within ranges immune to any F schedule."""
import time
import random
import numpy as np
from word_equality import groups,layouts
from f_cursor import DEPS as PRIOR,registered,load,inputs,sources,vigenere

PLAN = 'experiments/f_runs_plan.json'
GATE = 'results/E118-f-cursor-0c45dc7a1ea3.json'
DEPS = PRIOR+[GATE,PLAN,'experiments/f_runs.py']


def trials(data,draws,seed,deadline,control=None):
    rng = np.random.default_rng(seed)
    scopes = list(groups())[:1 if control else 11]
    periods = np.arange(2,65)
    totals = np.zeros((len(scopes),draws+1,63),dtype=np.int32)
    sizes = np.zeros((len(scopes),63),dtype=np.int32)
    check = np.zeros(63,dtype=int)
    for page,s in data.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('F runs')
        runs = np.cumsum(np.array(s)==0)[np.array(s)!=0]
        codes = np.array([x for x in s if x],dtype=np.int16)
        u,v = np.triu_indices(len(codes),2)
        same = runs[u]==runs[v]
        u,v = u[same],v[same]
        if not len(u):
            continue
        gaps = v-u
        width = int(gaps.max())+1
        table = (np.arange(width)[:,None]%periods==0).astype(float)
        slot = np.bincount(gaps)@table
        values = np.empty((draws+1,63),dtype=np.int32)
        for start in range(0,draws+1,64):
            n = min(64,draws+1-start)
            batch = rng.permuted(np.broadcast_to(codes,(n,len(codes))),axis=1)
            if not start:
                batch[0] = codes
            row,col = np.nonzero(batch[:,u]==batch[:,v])
            hist = np.bincount(row*width+gaps[col],minlength=n*width).reshape(n,width)
            values[start:start+n] = hist@table
        for k,(_,_,pages) in enumerate(scopes):
            if pages is None or f'LP2-{page:02}' in pages:
                totals[k] += values
                sizes[k] += slot.astype(int)
        for p in ([control] if control else range(2,65)):
            check[p-2] += sum(s[i]==s[j] and 0 not in s[i:j+1]
                              for i in range(len(s)) for j in range(i+p,len(s),p))
    if control:
        assert check[control-2]==totals[0,0,control-2]
    else:
        assert np.array_equal(check,totals[0,0])
    sd = totals.std(axis=1,keepdims=True)
    z = (totals-totals.mean(axis=1,keepdims=True))/np.where(sd==0,np.inf,sd)
    z = np.where(sd==0,-1e9,z)
    maxima = z.max(axis=(0,2))
    results = []
    for k,(name,_,_) in enumerate(scopes):
        def row(j):
            return dict(scope=name,period=int(j+2),opportunities=int(sizes[k,j]),
                        observed=int(totals[k,0,j]),mean=float(totals[k,1:,j].mean()),
                        z=float(z[k,0,j]),adjusted=float(np.mean(maxima>=z[k,0,j]-1e-8)))
        if not k:
            pooled = [row(j) for j in range(63)]
        results.append(row(z[k,0].argmax()))
    return dict(seed=seed,peaks=results,pooled=pooled,null=maxima[1:].tolist())


def run():
    deadline = time.perf_counter()+177
    gate = load(GATE)
    assert gate['gate_passed']
    pages = sources()
    _,held,_ = inputs()
    tests = []
    for i,rec in enumerate(gate['controls']):
        p = rec['period']
        rng = random.Random(3701118+i)
        pos = i*13000
        data = {}
        for page in pages:
            n = page['rune_count']
            if n:
                plain = held[pos:pos+n]
                pos += n
                key = [rng.randrange(29) for _ in range(p)]
                m = [j for j,x in enumerate(plain) if x==0 and rng.randrange(2)]
                data[page['page']] = vigenere(plain,key,decrypt=False,skip_positions=m)
        tests.append(trials(data,199,3701221+i,deadline,p))
    ok = all(t['peaks'][0]['period']==p and t['peaks'][0]['adjusted']<=.05
             for t,p in zip(tests,(8,13)))
    result = dict(controls=tests,gate_passed=ok,new_decryptions=[],numeric=pages[50])
    if ok:
        data,_ = layouts(pages)
        result['unknown'] = trials({j:s for j,(s,e) in data.items()},4999,3701220,deadline)
    return result


if __name__=='__main__':
    registered('E122-f-runs',load(PLAN)|{'numpy':np.__version__},DEPS,run)
