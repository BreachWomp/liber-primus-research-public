"""E128. Lower envelope of adjacent-repeat probabilities under encrypted F holds."""
from collections import Counter
import itertools
import random
import time
import numpy as np
from word_equality import layouts
from hold_gate import registered,inputs,sources,load,hold_transform,windows,DEPS as PRIOR
from attack_support import training_fixtures,to_indices
from layout_collision import cuts,cdf,flatten,corpus,CORPUS

PLAN = 'experiments/hold_bound_plan.json'
GATE = 'results/E123-hold-gate-6d8cc977047c.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/hold_bound.py','experiments/layout_collision.py',
              'experiments/collision_bound.py','src/liberprimus/collisions.py']


def targets(bank):
    patterns = Counter()
    forced = 0
    for w in bank:
        if any(a==b==0 for a,b in zip(w,w[1:])):
            forced += 1
        else:
            patterns[tuple((b-a)%29 for a,b in zip(w,w[1:]) if a)] += 1
    # Inclusion-exclusion. The kth active edge uses shift difference k.
    table = np.full((29,29,29),forced,dtype=np.int64)
    for n in range(1,4):
        for subset in itertools.combinations(range(3),n):
            counts = Counter()
            for w,m in patterns.items():
                if len(w)>subset[-1]:
                    counts[tuple(w[i] for i in subset)] += m
            for values,m in counts.items():
                idx = [slice(None)]*3
                for j,v in zip(subset,values):
                    idx[j] = v
                table[tuple(idx)] += m if n%2 else -m
    return table,forced


def trial(w,t):
    key = [7]
    for x in t:
        key.append((key[-1]-x)%29)
    c,end = hold_transform(w,key,decrypt=False)
    assert hold_transform(c,key)==(list(w),end)
    return any(a==b for a,b in zip(c,c[1:]))


def fit(bank):
    table,forced = targets(bank)
    t = [int(x) for x in np.unravel_index(table.argmin(),table.shape)]
    low = int(table.min())
    assert sum(trial(w,t) for w in bank)==low
    return dict(n=len(bank),minimum=low,forced=forced,target=t,q=low/len(bank))


def toy():
    rng = random.Random(3812800)
    bank = [[rng.choice([0,0,1,2,28]) for _ in range(4)] for _ in range(100)]
    table,_ = targets(bank)
    t = np.indices(table.shape).reshape(3,-1)
    count = np.zeros(t.shape[1],dtype=int)
    for w in bank:
        k = prev = 0
        hit = np.zeros(len(count),dtype=bool)
        for i,x in enumerate(w):
            y = (x+k)%29
            if i:
                hit |= y==prev
            prev = y
            if x and i<3:
                k = k-t[sum(a!=0 for a in w[:i])]
        count += hit
    assert np.array_equal(count,table.ravel())


def run():
    assert load(GATE)['gate_passed']
    deadline = time.perf_counter()+177
    toy()
    train = load(CORPUS)['training_chapters']
    banks = [[] for _ in range(8)]
    for row in corpus():
        if row['chapter'] in train:
            s,e = flatten(row['words'])
            for i in range(len(s)-3):
                banks[cuts(e,i)].append(s[i:i+4])
    lp = []
    for r in training_fixtures():
        s = to_indices(r['plaintext_runes'])
        lp.extend(s[i:i+4] for i in range(len(s)-3))
    pages = sources()
    data,_ = layouts(pages)
    masks = [cuts(e,j) for s,e in data.values() for j in range(0,len(s)-3,4)]
    results = []
    for i,groups in enumerate(([list(itertools.chain.from_iterable(banks))],[lp],banks)):
        models = [fit(b) if b else None for b in groups]
        ids = masks if i==2 else [0]*len(masks)
        q = [models[j]['q'] for j in ids]
        rng = random.Random(3812801+i)
        controls = []
        for avoid in (False,True):
            count = 0
            for j in ids:
                for _ in range(1000):
                    hit = trial(rng.choice(groups[j]),models[j]['target'])
                    if not avoid or not hit:
                        break
                else:
                    raise TimeoutError('Rejection bound')
                count += hit
            controls.append(dict(hits=count,adjusted=min(1.,3*cdf(q,count))))
        external = []
        for x in range(4):
            if time.perf_counter()>deadline:
                raise TimeoutError('Repeat bound')
            total = 0
            for pid,p,key,e in windows(x):
                for a in range(0,len(p)-3,4):
                    m = cuts(e,a) if i==2 else 0
                    total += trial(p[a:a+4],models[m]['target'])
            external.append(total)
        results.append(dict(models=models,controls=controls,external=external,expected=sum(q)))
    gate = all(r['controls'][0]['adjusted']>.05>=r['controls'][1]['adjusted'] for r in results)
    out = dict(gate_passed=gate,results=results,numeric=pages[50],new_decryptions=[])
    if gate:
        obs = sum(any(s[j]==s[j+1] for j in range(a,a+3))
                  for s,e in data.values() for a in range(0,len(s)-3,4))
        for i,res in enumerate(results):
            q = [res['models'][j if i==2 else 0]['q'] for j in masks]
            res['adjusted'] = min(1.,3*cdf(q,obs))
        out.update(observed=obs,blocks=len(masks))
    return out


if __name__=='__main__':
    registered('E128-hold-bound',load(PLAN)|{'numpy':np.__version__},DEPS,run)
