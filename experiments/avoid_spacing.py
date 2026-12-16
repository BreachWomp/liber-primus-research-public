"""E132. Test periodic release positions and distances between repeat exceptions."""
from itertools import combinations
import random
import time
import numpy as np
from word_equality import groups,layouts
from avoid_words import DEPS as PRIOR,registered,load,sources

PLAN = 'experiments/avoid_spacing_plan.json'
DEPS = PRIOR+[PLAN,'experiments/avoid_spacing.py']


def offsets(sizes):
    out = {}
    groups9 = list(groups())[1:10]
    previous = None
    cursor = 0
    for pid,n in sizes.items():
        name = next(g for g,_,ids in groups9 if f'LP2-{pid:02}' in ids)
        if previous!=name:
            section = 0
        out[pid] = (0,section,cursor)
        cursor += n+1
        section += n+1
        previous = name
    return out


def uniform(rng,n,k,b):
    if k==0:
        return np.empty((b,0),dtype=int)
    arr = rng.integers(1,n+1,(b,k))
    for _ in range(1000):
        arr.sort(axis=1)
        bad = np.any(np.diff(arr,axis=1)==0,axis=1)
        if not np.any(bad):
            return arr
        arr[bad] = rng.integers(1,n+1,(bad.sum(),k))
    raise TimeoutError('Placement rejection limit')


def tail(v):
    return dict(observed=float(v[0]),mean=float(v[1:].mean()),
                p=float(np.mean(v>=v[0]-1e-10)),null=v[1:].tolist())


def evaluate(sites,sizes,off,seed,draws,deadline):
    rng = np.random.default_rng(seed)
    b = draws+1
    positions = []
    spaces = []
    widths = [1,2,4,8,16,32,64]
    local = np.zeros((b,len(widths)),dtype=np.int32)
    for pid,edges in sites.items():
        arr = uniform(rng,sizes[pid],len(edges),b)
        arr[0] = edges
        positions.append(arr)
        for i,j in combinations(range(len(edges)),2):
            distance = arr[:,j]-arr[:,i]
            spaces.append(int(distance[0]))
            local += distance[:,None]<=widths
    mat = np.concatenate(positions,axis=1)
    z = (local-local.mean(axis=0))/np.where(local.std(axis=0)>0,local.std(axis=0),1.)
    spacing = tail(abs(z).max(axis=1))
    spacing.update(widths=widths,counts=local[0].tolist(),minimum=min(spaces),
                   mean_counts=local[1:].mean(axis=0).tolist())
    clocks = []
    for clock in range(3):
        vec = mat+np.array([off[pid][clock] for pid,edges in sites.items() for _ in edges])
        peak = np.full(b,-np.inf)
        winner = None
        support = {}
        for m in range(2,65):
            if time.perf_counter()>deadline:
                raise TimeoutError('Period scan')
            residue = vec%m
            count = np.bincount((residue+m*np.arange(b)[:,None]).ravel(),minlength=m*b).reshape(b,m)
            mean = np.zeros(m)
            var = np.zeros(m)
            for pid,edges in sites.items():
                k,n = len(edges),sizes[pid]
                u = ((np.arange(m)-1-off[pid][clock])%m<n%m)
                q = (n//m+u)/n
                mean += k*q
                var += k*q*(1-q)*(n-k)/(n-1)
            standardized = (count-mean)/np.sqrt(var)
            j = int(standardized[0].argmax())
            if standardized[0,j]>peak[0]:
                winner = dict(period=m,residue=j,hits=int(count[0,j]),expected=float(mean[j]))
            peak = np.maximum(peak,standardized.max(axis=1))
            if m in (5,8,13,29):
                support[m] = int(np.count_nonzero(count[0]))
        clocks.append(dict(**winner,**tail(peak),support=support))
    return dict(clocks=clocks,spacing=spacing)


def dispersion(sites,sizes):
    rng = np.random.default_rng(3913201)
    n = sum(sizes.values())
    k = sum(map(len,sites.values()))
    slots = uniform(rng,n,k,9999)
    edges = np.cumsum(list(sizes.values()))
    rows = np.searchsorted(edges,slots)+len(sizes)*np.arange(len(slots))[:,None]
    counts = np.bincount(rows.ravel(),minlength=len(slots)*len(sizes)).reshape(len(slots),-1)
    counts = np.vstack(([len(w) for w in sites.values()],counts))
    expected = k*np.array(list(sizes.values()))/n
    values = (((counts-expected)**2)/expected).sum(axis=1)
    p = min(1.,2*min(np.mean(values<=values[0]+1e-8),np.mean(values>=values[0]-1e-8)))
    return dict(total=n,hits=k,stat=float(values[0]),p=float(p),null=values[1:].tolist())


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    data,_ = layouts(pages)
    sizes = {pid:len(s)-1 for pid,(s,e) in data.items()}
    sites = {pid:[j for j in range(1,len(s)) if s[j]==s[j-1]] for pid,(s,e) in data.items()}
    off = offsets(sizes)
    controls = []
    for i,(p,r) in enumerate([(5,2),(13,4),(8,3),(0,0)]):
        rng = random.Random(3913220+i)
        injection = {}
        for pid,n in sizes.items():
            k = len(sites[pid])
            if i<3:
                allowed = [j for j in range(1,n+1) if (j+off[pid][i])%p==r]
                injection[pid] = sorted(rng.sample(allowed,k))
            else:
                j = rng.randrange(1,n-k+2)
                injection[pid] = list(range(j,j+k))
        result = evaluate(injection,sizes,off,3913210+i,499,deadline)
        rec = result['clocks'][i] if i<3 else result['spacing']
        ok = i==3 or (p%rec['period']==0 and r%rec['period']==rec['residue'])
        controls.append(dict(passed=bool(ok and 5*rec['p']<=.05),record=rec))
    gate = all(r['passed'] for r in controls)
    out = dict(controls=controls,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        out.update(unknown=evaluate(sites,sizes,off,3913200,9999,deadline),
                   dispersion=dispersion(sites,sizes),sites=sites)
    return out


if __name__=='__main__':
    registered('E132-avoid-spacing',load(PLAN)|{'numpy':np.__version__},DEPS,run)
