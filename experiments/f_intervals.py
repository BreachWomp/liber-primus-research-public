"""E119. Mask-independent necessary conditions for periodic encryption."""
from itertools import combinations
from collections import Counter, defaultdict
import time
import numpy as np
from word_equality import lp1, interior, layouts
from f_cursor import DEPS as PRIOR, registered, inputs, sources, load, pair_counts

PLAN = 'experiments/f_intervals_plan.json'
GATE = 'results/E118-f-cursor-0c45dc7a1ea3.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/f_intervals.py']


def banks():
    return [list(map(tuple,inputs()[0])),[w for s,e in lp1().values() for _,w in interior(s,e)]]


def design(data):
    lengths = []
    pairs = []
    for s,e in data.values():
        slots = defaultdict(list)
        for start,w in interior(s,e):
            slots[len(w)].append((len(lengths),start,w))
            lengths.append(len(w))
        for n,group in slots.items():
            if 2<=n<=8:
                for (i,s,x),(j,t,y) in combinations(group,2):
                    pairs.append((i,j,t-s,int(x==y)))
    return np.array(lengths),np.array(pairs).T


def scalar(data):
    return [sum(col) for col in zip(*(pair_counts(s,e) for s,e in data.values()))]


def simulate(data,bank,seed,deadline):
    lengths,(u,v,gaps,equal) = design(data)
    levels = {}
    missing = []
    for n in sorted(set(map(int,lengths))):
        words = [w for w in bank if len(w)==n]
        if not words:
            assert n>8
            missing.append(n)
            words = [(0,)*n]
        codes = {word:i for i,word in enumerate(dict.fromkeys(words))}
        levels[n] = (np.flatnonzero(lengths==n),np.array([codes[w] for w in words]),
                     np.array([0 in w for w in codes]),list(codes))
    rng = np.random.Generator(np.random.PCG64(seed))
    values = np.empty((19999,64),dtype=np.int32)
    width = int(gaps.max())+1
    for start in range(0,len(values),128):
        if time.perf_counter()>deadline:
            raise TimeoutError('Word intervals')
        b = min(128,len(values)-start)
        ids = np.empty((b,len(lengths)),dtype=np.int32)
        flag = np.zeros((b,len(lengths)+1),dtype=np.int32)
        for cols,tokens,fs,_ in levels.values():
            sample = rng.choice(tokens,size=(b,len(cols)))
            ids[:,cols] = sample
            flag[:,cols+1] = fs[sample]
        np.cumsum(flag,axis=1,out=flag)
        row,col = np.nonzero((ids[:,u]==ids[:,v]) & (flag[:,u]==flag[:,v+1]))
        counts = np.bincount(row*width+gaps[col],minlength=b*width).reshape(b,width)
        for p in range(1,65):
            values[start:start+b,p-1] = counts[:,p::p].sum(axis=1)
        if not start:
            sampled = {}
            pos = 0
            for page,(s,e) in data.items():
                sample = list(s)
                for i,w in interior(s,e):
                    sample[i:i+len(w)] = levels[len(w)][3][ids[0,pos]]
                    pos += 1
                sampled[page] = sample,e
            assert scalar(sampled)==values[0].tolist()
    results = []
    for p,col in enumerate(values.T,1):
        obs = int(equal[gaps%p==0].sum())
        low = int((col<=obs).sum())
        tail = (1+low)/(len(col)+1)
        results.append(dict(period=p,observed=obs,mean=float(col.mean()),low=low,
                            adjusted=min(1.,128*tail),histogram=sorted(Counter(col.tolist()).items())))
    return dict(seed=seed,missing=missing,pairs=len(u),tests=results)


def run():
    assert load(GATE)['gate_passed']
    deadline = time.perf_counter()+177
    pages = sources()
    data,_ = layouts(pages)
    _,held,cuts = inputs()
    windows = []
    for pos in range(0,52000,13000):
        sample = {}
        for page,(s,e) in data.items():
            n = len(s)
            sample[page] = held[pos:pos+n],[i for i in range(1,n) if pos+i in cuts]+[n]
            pos += n
        windows.append(scalar(sample))
    results = [simulate(data,b,3701190+i,deadline) for i,b in enumerate(banks())]
    return dict(gate_passed=True,models=results,windows=windows,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E119-f-intervals',load(PLAN)|{'numpy':np.__version__},DEPS,run)
