"""E111. Transfer frozen within-word affine relations across lexical boundaries."""
from collections import Counter,defaultdict
import random
import time
import numpy as np
from marker_scan import DEPS as PRIOR,layouts,sources,inputs,registered,load,corpus,CORPUS
from liberprimus.boundaries import segments

PLAN = 'experiments/boundary_transfer_plan.json'
RULES = 'results/E106-pair-words-119b185fafdf.json'
SECTIONS = 'experiments/section_plan.json'
DEPS = PRIOR+[PLAN,RULES,SECTIONS,'experiments/boundary_transfer.py','scripts/boundary_supervisor.py']


def groups():
    pages = {g['id']:g['page_ids'] for g in load(SECTIONS)['sections']}
    return [(g['group'],g['rule'],pages.get(g['group'])) for g in load(RULES)['unknown']['groups']]


def model(rules):
    train = load(CORPUS)['training_chapters']
    counts = Counter()
    hits = defaultdict(Counter)
    for r in corpus():
        if r['chapter'] not in train:
            continue
        for u,v in zip(r['words'],r['words'][1:]):
            cell = len(u),len(v)
            counts[cell] += 1
            for a,b in rules:
                if (a*u[-1]+b)%29==v[0]:
                    hits[a,b][cell] += 1
    def probability(rule,cell):
        h = hits[tuple(rule)]
        base = (h.total()+1)/(counts.total()+29)
        return (h[cell]+20*base)/(counts[cell]+20)
    return probability


def simulate(data,bank,i):
    rng = random.Random(3601111+i)
    result = {}
    for n,words in data.items():
        prev = None
        out = []
        for w in words:
            length = len(w)
            p = rng.choice(bank[length]) if length in bank else [rng.randrange(29) for _ in w]
            c = [rng.randrange(29) for _ in w]
            if prev is not None:
                same = (15*prev+27)%29==p[0]
                c[0] = out[-1][-1] if same else (out[-1][-1]+rng.randrange(1,29))%29
                assert (c[0]==out[-1][-1])==same
            prev = p[-1]
            out.append(c)
        result[n] = out
    return result


def same_edges(words,rng,draws):
    strata = defaultdict(list)
    for i in range(1,len(words)-1):
        strata[len(words[i])].append(i)
    ix = np.tile(np.arange(len(words)),(draws+1,1))
    for ids in strata.values():
        if len(ids)>1:
            ix[1:,ids] = rng.permuted(np.broadcast_to(ids,(draws,len(ids))),axis=1)
    start = np.array([v[0] for v in words])
    end = np.array([v[-1] for v in words])
    return end[ix[:,:-1]]==start[ix[:,1:]]


def tail(values):
    k = int((values[1:]>=values[0]-1e-8).sum())
    p = (k+1)/len(values)
    return dict(observed=float(values[0]),exceedances=k,raw_p=p,adjusted_p=min(1.,p*22),
                mean=float(values[1:].mean()),null=values[1:].tolist())


def analyze(data,prob,scopes,seed,draws,deadline):
    rng = np.random.default_rng(seed)
    sums = np.zeros((len(scopes),2,draws+1))
    sizes = Counter()
    expected = Counter()
    by_page = {}
    for n,words in data.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('Boundary test')
        mask = same_edges(words,rng,draws)
        cells = [(len(u),len(v)) for u,v in zip(words,words[1:])]
        pid = f'LP2-{n:02}'
        by_page[pid] = dict(cuts=len(cells),hits=np.flatnonzero(mask[0]).tolist())
        for j,(group,rule,ids) in enumerate(scopes):
            if ids is not None and pid not in ids:
                continue
            q = np.array([prob(rule,c) for c in cells])
            sizes[group] += len(cells)
            expected[group] += float(q.sum())
            sums[j,0] -= mask.sum(axis=1)
            miss = np.log((1-q)*29/28)
            sums[j,1] += miss.sum()+mask@(np.log(29*q)-miss)
    return dict(seed=seed,pages=by_page,tests=[
        dict(group=g,rule=r,cuts=sizes[g],expected=expected[g],deficit=tail(sums[j,0]),
             ratio=tail(sums[j,1])) for j,(g,r,_) in enumerate(scopes)])


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    raw,_ = layouts(pages)
    data = {n:segments(s,e) for n,(s,e) in raw.items()}
    scopes = groups()
    assert scopes[0][1]==[15,27] and len(scopes)==11
    prob = model({tuple(r) for g,r,ids in scopes})
    bank = defaultdict(list)
    for w in inputs()[0]:
        bank[len(w)].append(w)
    trials = [analyze(simulate(data,bank,i),prob,scopes[:1],3602111+i,999,deadline) for i in range(4)]
    gate = sum(max(t['tests'][0][k]['adjusted_p'] for k in ('deficit','ratio'))<=.05 for t in trials)>=3
    out = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        out['unknown'] = analyze(data,prob,scopes,3603111,4999,deadline)
    return out


if __name__=='__main__':
    registered('E111-boundary-transfer',load(PLAN)|{'numpy':np.__version__},DEPS,run)
