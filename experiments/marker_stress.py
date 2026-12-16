"""E102. Stress-test a selected local position pattern."""
import time
import numpy as np
from collections import defaultdict
from marker_scan import (DEPS,inputs,sources,layouts,registered,load,positions,probabilities,
                         log_normalizer,corpus,AUDIT)
from marker_envelope import category,coarse,MARKERS,PRIOR,PLAN as PREPLAN
from section_marker import SECTIONS,RESULT,PLAN as SECTION_PLAN
from local_marker import uniform,SELECTED,PLAN as LOCAL_PLAN
from attack_support import training_fixtures,to_indices

PLAN = 'experiments/marker_stress_plan.json'
OBS = 'results/E101-local-marker-5d8b4cf70b74.json'
TARGET = 'LP2-15_22'
RULE = 10
EXTRA = [PREPLAN,PRIOR,RESULT,SECTIONS,SECTION_PLAN,SELECTED,LOCAL_PLAN,OBS,PLAN,
         'experiments/marker_envelope.py','experiments/section_marker.py','experiments/local_marker.py',
         'experiments/marker_stress.py','known_solutions/fixtures.json']


def reference():
    cuts = {r['page']:r['canonical']['segment_ends'] for r in load(AUDIT)['pages']}
    lp = []
    for f in training_fixtures():
        seq = to_indices(f['plaintext_runes'])
        pos = 0
        for pid in f['page_ids']:
            start = 0
            for end in cuts[pid]:
                lp.append(seq[pos+start:pos+end])
                start = end
            pos += start
        assert pos==len(seq)
    return lp


def matrices(words,data):
    model = probabilities(words)
    simple = coarse(words,model[None])
    result = {}
    for r in load(RESULT)['unknown']['pages']:
        page = r['page']
        if not r['kept']:
            continue
        seq,ends = data[int(page[-2:])]
        coords = positions(seq,ends)
        pool = list(range(ends[0]+1,ends[-2]))
        rows = []
        for i in pool:
            p = [v for u in (i,i-1) for m in MARKERS
                 for v in (model.get(coords[u],model[None])[m],simple[category(*coords[u])][m])]
            rows.append(p)
        odds = np.array(rows)/(1-np.array(rows))
        actual = np.array([pool.index(i) for i in r['kept']])
        offset = np.array([log_normalizer(v,len(actual)) for v in odds.T])
        result[page] = (np.log(odds),offset,actual,[coords[i-1] for i in pool])
    return result


def check(matrix,groups):
    prior = load(OBS)
    for t in prior['controls']+[prior['unknown']]:
        scores = np.zeros((10,12))
        for page,sites in t['sites']:
            logs,offset,_,_ = matrix[page]
            for j,g in enumerate(groups):
                if page in g['page_ids']:
                    scores[j] += logs[sites].sum(axis=0)-offset
        assert np.allclose(scores,t['all_scores'],atol=1e-8,rtol=0)
        g,r = np.unravel_index(scores.argmax(),scores.shape)
        assert groups[g]['id']==t['group'] and r==t['rule']
    assert prior['unknown']['group']==TARGET and prior['unknown']['rule']==RULE


def diagnostic(matrix,groups,kind,seed,deadline):
    rng = np.random.default_rng(seed)
    draws = 9999
    scores = np.zeros((draws+1,10,12))
    section, = [j for j,g in enumerate(groups) if g['id']==TARGET]
    omit = [min(g['page_ids'],key=lambda p:-len(matrix[p][2]) if p in matrix else 0)
            for g in groups] if kind=='omit' else [None]*10
    parts = {}
    for page,(logs,offset,actual,coords) in matrix.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('Sensitivity calibration')
        n,k = len(coords),len(actual)
        if kind=='cyclic':
            ix = (rng.integers(n,size=(draws,1))+actual)%n
        elif kind=='length':
            blocks = []
            for length in sorted({coords[j][0] for j in actual}):
                candidates = np.array([j for j,c in enumerate(coords) if c[0]==length])
                count = sum(coords[j][0]==length for j in actual)
                blocks.append(candidates[uniform(len(candidates),count,draws,rng)])
            ix = np.concatenate(blocks,axis=1)
        else:
            ix = uniform(n,k,draws,rng)
        values = logs[np.vstack((actual,ix))].sum(axis=1)-offset
        for j,g in enumerate(groups):
            if page in g['page_ids'] and page!=omit[j]:
                scores[:,j] += values
                if j==section:
                    parts[page] = float(values[0,RULE])
    observed = float(scores[0,section,RULE])
    maxima = scores[1:].max(axis=(1,2))
    hits = int((maxima>=observed-1e-8).sum())
    p = (1+hits)/(1+draws)
    return dict(kind=kind,seed=seed,score=observed,parts=parts,excluded=omit[section],
                maxima=maxima.tolist(),exceedances=hits,adjusted_p=p,sensitivity=min(1.,5*p))


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    data,records = layouts(pages)
    groups = load(SECTIONS)['sections']
    train = inputs()[0]
    matrix = matrices(train,data)
    check(matrix,groups)
    held = [w for r in corpus() if r['chapter'] in ('X','XI','XII') for w in r['words']]
    lp = reference()
    cases = []
    for i,kind in enumerate(('omit','cyclic','held','lp1','length')):
        base = matrices(held,data) if i==2 else matrices(lp,data) if i==3 else matrix
        cases.append(diagnostic(base,groups,kind,3403102+i,deadline))
    sites = []
    pool = next(g['page_ids'] for g in groups if g['id']==TARGET)
    expected = 0.
    for p in pages:
        pid = p['id']
        if pid not in pool or pid not in matrix:
            continue
        seq,ends = data[p['page']]
        logs,offset,actual,coords = matrix[pid]
        expected += len(actual)*sum(0<j<length-1 for length,j in coords)/len(coords)
        for a in actual:
            i = int(a)+ends[0]
            length,j = coords[a]
            sites.append(dict(page=pid,index=i,length=length,position=j,
                              segment=p['runes'][i-j:i-j+length],pair=p['runes'][i:i+2]))
    return dict(gate_passed=True,controls_replayed=2,unknown=cases,sites=sites,
                interior_expectation=expected,lp1_ea=sum(w.count(28) for w in lp),
                numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E102-marker-stress',load(PLAN)|{'numpy':np.__version__},DEPS+EXTRA,run)
