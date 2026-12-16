"""Calibrate the strongest E100 local score across all ten overlapping groups."""
import math
import random
import time
import numpy as np
from marker_scan import layouts
from marker_envelope import (DEPS,inputs,sources,registered,load,probabilities,positions,category,
                             log_normalizer,coarse,MARKERS,PRIOR,PLAN as PREPLAN)
from section_marker import SECTIONS, RESULT, PLAN as SECTION_PLAN

PLAN = 'experiments/local_marker_plan.json'
SELECTED = 'results/E100-section-marker-b9a5515790bf.json'


def weighted(logs,k,rng):
    weights = np.exp(logs)
    n = len(weights)
    suffix = np.ones((n+1,k+1))
    suffix[n,1:] = 0
    for i in range(n-1,-1,-1):
        suffix[i,1:] = suffix[i+1,1:]+weights[i]*suffix[i+1,:-1]
    result = []
    for i,w in enumerate(weights):
        if not k:
            break
        if rng.random() < w*suffix[i+1,k-1]/suffix[i,k]:
            result.append(i)
            k -= 1
    assert k==0
    return result


def uniform(n,k,draws,rng):
    result = rng.integers(n,size=(draws,k))
    for _ in range(100):
        dup = (np.diff(np.sort(result,axis=1),axis=1)==0).any(axis=1)
        if not dup.any():
            return result
        result[dup] = rng.integers(n,size=(int(dup.sum()),k))
    raise TimeoutError('Duplicate rounds')


def prepare(data):
    words,_,_ = inputs()
    model = probabilities(words)
    simple = coarse(words,model[None])
    result = []
    for row in load(RESULT)['unknown']['pages']:
        seq,ends = data[int(row['page'][-2:])]
        k = len(row['kept'])
        if not k:
            continue
        coords = positions(seq,ends)
        origin = ends[0]+1
        table = []
        for i in range(origin,ends[-2]):
            indices = [coords[i],coords[i-1]]
            probs = [p for cell in indices for m in MARKERS
                     for p in (model.get(cell,model[None])[m],simple[category(*cell)][m])]
            table.append([p/(1-p) for p in probs])
        logs = np.log(table)
        constants = np.array([log_normalizer(v,k) for v in zip(*table)])
        actual = [x-origin for x in row['kept']]
        assert np.allclose(logs[actual].sum(axis=0)-constants,row['scores'],atol=1e-8,rtol=0)
        result.append((row['page'],logs,constants,actual))
    return result


def scan(prepared,groups,seed,draws,deadline,inject=None):
    rng = np.random.default_rng(seed)
    if inject is not None:
        control = random.Random(3401101+inject)
    scores = np.zeros((draws+1,len(groups),12))
    witnesses = []
    for page,logs,constants,actual in prepared:
        if time.perf_counter()>deadline:
            raise TimeoutError('Local calibration')
        n,k = len(logs),len(actual)
        if inject is not None:
            actual = (weighted(logs[:,(2,6)[inject]],k,control) if page in groups[-1]['page_ids']
                      else control.sample(range(n),k))
        witnesses.append([page,actual])
        idx = np.vstack((actual,uniform(n,k,draws,rng)))
        values = logs[idx].sum(axis=1)-constants
        for j,g in enumerate(groups):
            if page in g['page_ids']:
                scores[:,j] += values
    g,r = map(int,np.unravel_index(scores[0].argmax(),scores[0].shape))
    observed = float(scores[0,g,r])
    nulls = scores[1:].max(axis=(1,2))
    hits = int((nulls>=observed-1e-8).sum())
    raw = int((scores[1:,g,r]>=observed-1e-8).sum())
    return dict(group=groups[g]['id'],rule=r,score=observed,all_scores=scores[0].tolist(),
                seed=seed,sites=witnesses,maxima=nulls.tolist(),raw_p=(raw+1)/(draws+1),
                exceedances=hits,adjusted_p=(hits+1)/(draws+1))


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    data,_ = layouts(pages)
    prepared = prepare(data)
    groups = load(SECTIONS)['sections']
    assert groups[-1]['id']=='LP2-40_55'
    controls = [scan(prepared,groups,3402101+i,499,deadline,i) for i in range(2)]
    gate = all(u['adjusted_p']<=.05 and u['group'] in ('LP2-40_55','LP2-40_53','LP2-54_55')
               and u['rule']//2==(1,3)[i] for i,u in enumerate(controls))
    out = dict(controls=controls,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        out['unknown'] = scan(prepared,groups,3403101,19999,deadline)
    return out


if __name__=='__main__':
    registered('E101-local-marker',load(PLAN)|{'numpy':np.__version__},DEPS+
               [PREPLAN,PRIOR,RESULT,SECTIONS,SECTION_PLAN,SELECTED,PLAN,'experiments/marker_envelope.py',
                'experiments/section_marker.py','experiments/local_marker.py'],run)
