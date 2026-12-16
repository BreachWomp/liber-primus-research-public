"""Calibrate the E106 maximum with fixed within-word repeat counts per page."""
from collections import Counter
import math
import random
import time
import numpy as np
from pair_words import (DEPS,SECTIONS,inputs,layouts,sources,load,registered,tables,A,B,
                        mask,reference,segments)
from local_marker import uniform

PLAN = 'experiments/pair_local_plan.json'
PRIOR = 'results/E106-pair-words-119b185fafdf.json'


def calibrate(rows,groups,counts,bank,seed,draws,deadline,control=None):
    rng = np.random.default_rng(seed)
    ids = list(dict.fromkeys(n for n,w in rows))
    membership = np.array([[f'LP2-{n:02}' in g['page_ids'] for g in groups] for n in ids])
    py = random.Random(3501107+control) if control is not None else None
    samples = []
    baseline = np.zeros((len(groups),len(A)))
    keys = {}
    totals = np.zeros((len(groups),2),dtype=int)
    def vector(l,m):
        if (l,m) not in keys:
            k = m.bit_count()
            mass = (1/29)**k*(28/29)**(l-1-k)
            keys[l,m] = np.broadcast_to(np.log((counts[l].get(m,0)+20*mass)/(len(bank[l])+20)),A.shape)
        return keys[l,m]
    for n,member in zip(ids,membership):
        words = [w for page,w in rows if page==n]
        lengths = [len(w) for w in words]
        base = np.zeros(len(A))
        for l,mult in Counter(lengths).items():
            base += mult*vector(l,0)
        baseline[member] += base
        observed = []
        edges = []
        for j,w in enumerate(words):
            length = len(w)
            if py is not None and member[-1]:
                options = bank[length]
                k = py.randrange(len(options)+20)
                word = options[k] if k<len(options) else [py.randrange(29) for _ in w]
                code = mask(word,*((28,5),(1,7))[control])
            else:
                code = mask(w,1,0)
            for b in range(length-1):
                if code&(1<<b):
                    observed.append(len(edges))
                edges.append((j,1<<b))
        totals[member] += [len(edges),len(observed)]
        if observed:
            selections = np.vstack((observed,uniform(len(edges),len(observed),draws,rng)))
            samples.append((n,member,lengths,edges,selections))
    for j,(size,hits) in enumerate(totals):
        baseline[j] -= reference(int(size),int(hits))
    maxima = []
    local = []
    fixed = []
    target = np.flatnonzero((A==8)&(B==19))[0]
    for start in range(0,draws+1,32):
        if time.perf_counter()>deadline:
            raise TimeoutError('Local calibration')
        size = min(32,draws+1-start)
        batch = np.broadcast_to(baseline,(size,*baseline.shape)).copy()
        for n,member,lengths,edges,selections in samples:
            changes = np.zeros((size,len(A)))
            for row,which in enumerate(selections[start:start+size]):
                codes = {}
                for index in which:
                    j,bit = edges[index]
                    codes[j] = codes.get(j,0)+bit
                for j,code in codes.items():
                    l = lengths[j]
                    changes[row] += vector(l,code)-vector(l,0)
            for g in np.flatnonzero(member):
                batch[:,g] += changes
        if start==0:
            truth = batch[0].copy()
        maxima.extend(batch.max(axis=(1,2)).tolist())
        local.extend(batch[:,3].max(axis=1).tolist())
        fixed.extend(batch[:,3,target].tolist())
    j,k = np.unravel_index(truth.argmax(),truth.shape)
    def result(v):
        ge = sum(x>=v[0]-1e-8 for x in v[1:])
        return dict(score=v[0],null=v[1:],exceedances=ge,p=(ge+1)/(draws+1))
    return dict(seed=seed,group=groups[j]['id'],rule=[int(A[k]),int(B[k])],
                maxima=result(maxima),section=result(local),fixed=result(fixed),
                counts=totals.tolist(),observed=truth.tolist())


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    data,_ = layouts(pages)
    train,_,_ = inputs()
    bank = {l:[w for w in train if len(w)==l] for l in range(2,15)}
    counts = tables(bank,deadline)
    groups = load(SECTIONS)['sections']
    rows = segments(data)
    prior = load(PRIOR)['unknown']['groups']
    from pair_words import likelihood
    for g in prior:
        pageset = next((t['page_ids'] for t in groups if t['id']==g['group']),None)
        chosen = [(len(w),mask(w,1,0)) for n,w in rows if pageset is None or f'LP2-{n:02}' in pageset]
        assert likelihood(chosen,counts,bank)['scores']==g['scores']
    trials = [calibrate(rows,groups,counts,bank,3502107+i,199,deadline,i) for i in range(2)]
    gate = all(t['group'] in ('LP2-40_55','LP2-40_53') and t['rule']==rule and t['maxima']['p']<=.05
               for t,rule in zip(trials,([28,5],[1,7])))
    out = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        obs = calibrate(rows,groups,counts,bank,3503107,4999,deadline)
        assert np.allclose(obs['observed'],[g['scores'] for g in prior[1:]],atol=1e-8,rtol=0)
        out['unknown'] = obs
    return out


if __name__=='__main__':
    registered('E107-pair-local',load(PLAN)|{'numpy':np.__version__},DEPS+
               [PLAN,PRIOR,'experiments/pair_local.py','experiments/local_marker.py',
                'experiments/marker_envelope.py','experiments/section_marker.py'],run)
