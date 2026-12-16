"""E131. Check the nonzero predictions of E130 minimizing schedules."""
from collections import defaultdict
import time
import numpy as np
from avoid_words import DEPS as PRIOR,registered,load,sources,layouts,interior,inputs,windows,hold_transform,transform

PLAN = 'experiments/avoid_profile_plan.json'
PRIOR_RUN = 'results/E130-avoid-words-cf730caf9cb9.json'
DEPS = PRIOR+[PLAN,PRIOR_RUN,'experiments/avoid_profile.py']


def encode(w,r):
    key = [0]
    for v in r['models'][str(len(w))]['witness']:
        key.append((key[-1]-v)%29)
    c = hold_transform(w,key,decrypt=False)[0] if r['hold'] else transform(w,key,None,decrypt=False)
    return [(b-a)%29 for a,b in zip(c,c[1:])]


def profile(train,r):
    laws = {}
    for n in range(2,11):
        values = np.array([encode(w,r) for w in train if len(w)==n])
        counts = np.array([np.bincount(col,minlength=29) for col in values.T])+1.
        weights = np.zeros_like(counts)
        weights[:,1:] = np.log(28*counts[:,1:]/counts[:,1:].sum(axis=1,keepdims=True))
        laws[n] = (values,weights)
    return laws


def extract(data,r=None):
    records = defaultdict(list)
    for pid,(s,e) in data.items():
        for j,w in interior(s,e):
            if 2<=len(w)<=10:
                records[pid,len(w)].append(encode(w,r) if r else [(y-x)%29 for x,y in zip(w,w[1:])])
    return records


def measure(records,laws,seed,deadline,control=None):
    rng = np.random.default_rng(seed)
    draws = 1999 if control is None else 199
    scores = np.zeros(draws+1)
    sizes = defaultdict(int)
    for (_,n),words in records.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('Word profile')
        bank,weights = laws[n]
        sizes[n] += len(words)
        if control is not None:
            words = bank[control.integers(len(bank),size=len(words))]
        delta = np.asarray(words).ravel()
        ids = np.flatnonzero(delta)
        if not len(ids):
            continue
        batch = rng.permuted(np.broadcast_to(delta[ids],(draws+1,len(ids))),axis=1)
        batch[0] = delta[ids]
        scores += weights[ids%(n-1),batch].sum(axis=1)
    high = int(sum(scores[1:]>=scores[0]-1e-8))
    return dict(observed=float(scores[0]),mean=float(scores[1:].mean()),sizes=sizes,
                upper=(high+1)/(draws+1),scores=scores.tolist())


def run():
    deadline = time.perf_counter()+177
    old = load(PRIOR_RUN)
    assert old['gate_passed']
    pages = sources()
    records = extract(layouts(pages)[0])
    train = inputs()[0]
    models = [profile(train,r) for r in old['cases']]
    controls = []
    for i,laws in enumerate(models):
        for j in range(2):
            k = 2*i+j
            controls.append(measure(records,laws,3913140+k,deadline,np.random.default_rng(3913130+k)))
    passed = all(4*t['upper']<=.05 for t in controls)
    out = dict(controls=controls,gate_passed=passed,numeric=pages[50],new_decryptions=[])
    if passed:
        out['unknown'] = []
        for i,laws in enumerate(models):
            result = measure(records,laws,3913100+i,deadline)
            rng = np.random.default_rng(3913120+i)
            reference = np.zeros(4999)
            for n,size in sorted(result['sizes'].items()):
                bank,weights = laws[n]
                values = weights[np.arange(n-1),bank].sum(axis=1)
                for j in range(0,len(reference),128):
                    block = reference[j:j+128]
                    block += rng.choice(values,(len(block),size)).sum(axis=1)
            result.update(reference=reference.tolist(),expected=float(reference.mean()),
                          lower=(1+int(sum(reference<=result['observed']+1e-8)))/5000)
            ext = []
            for j in range(4):
                sample = extract({p:(s,e) for p,s,k,e in windows(j)},old['cases'][i])
                ext.append(float(sum(laws[n][1][np.arange(n-1),np.asarray(rows)].sum()
                                     for (_,n),rows in sample.items())))
            result.update(external=ext)
            out['unknown'].append(result)
    return out


if __name__=='__main__':
    registered('E131-avoid-profile',load(PLAN)|{'numpy':np.__version__},DEPS,run)
