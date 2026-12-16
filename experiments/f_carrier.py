"""E120. Test a literal F channel independent of the key."""
import math
import random
import time
from collections import Counter
import numpy as np
from f_intervals import DEPS as PRIOR, registered, inputs, sources, layouts, load, interior, banks, GATE
from liberprimus.ciphers import keystream

PLAN = 'experiments/f_carrier_plan.json'
DEPS = PRIOR+[PLAN,'experiments/f_carrier.py']


def weights(bank):
    counts = Counter(map(len,bank))
    freq = Counter((len(w),i) for w in bank for i,x in enumerate(w) if not x)
    return {k:v/counts[k[0]] for k,v in freq.items()}


def profile(s,e,table):
    out = np.zeros(len(s))
    for j,w in interior(s,e):
        for i in range(len(w)):
            out[j+i] = table.get((len(w),i),0.)
    return out


def controls(pages,table):
    _,held,cuts = inputs()
    records = []
    for i in range(4):
        pos = i*13000
        rng = random.Random(3701200+i)
        totals = np.zeros(29)
        count = 0
        for page in pages:
            n = page['rune_count']
            if not n:
                continue
            p = held[pos:pos+n]
            e = [j for j in range(1,n) if pos+j in cuts]+[n]
            pos += n
            key = [rng.randrange(29) for _ in p]
            m = [j for j,x in enumerate(p) if not x]
            c = keystream(p,key,decrypt=False,skip_positions=m)
            assert keystream(c,key,skip_positions=m)==p
            for j,w in interior(p,e):
                if w==(3,0):
                    assert c[j+1]==0
                    count += 1
            totals += np.bincount(c,weights=profile(p,e,table),minlength=29)
        assert count and totals[0]>max(totals[1:])
        records.append(dict(of=count,score=totals[0],other=max(totals[1:])))
    return records


def check(data,bank,i,deadline,permutations=True):
    table = weights(bank)
    hits = [[] for _ in range(29)]
    rng = np.random.default_rng(3701200+i)
    scores = np.zeros((10000 if permutations else 1,29))
    for page,(s,e) in data.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('Carrier test')
        for j,w in interior(s,e):
            if len(w)==2:
                hits[w[1]].append([page,j])
        profile_w = profile(s,e,table)
        scores[0] += np.bincount(s,weights=profile_w,minlength=29)
        for start in range(1,len(scores),250):
            size = min(250,len(scores)-start)
            matrix = rng.permuted(np.broadcast_to(np.array(s),(size,len(s))),axis=1)
            idx = matrix+29*np.arange(size)[:,None]
            scores[start:start+size] += np.bincount(idx.ravel(),weights=np.tile(profile_w,size),
                                                 minlength=size*29).reshape(size,29)
    n = sum(map(len,hits))
    a,b = bank.count((3,0)),sum(len(w)==2 for w in bank)
    tails = []
    for locations in hits:
        k = len(locations)
        tails.append(sum(math.comb(n,j)*a**j*(b-a)**(n-j) for j in range(k+1))/b**n)
    res = dict(of=[a,b],slots=n,locations=hits,adjusted=[min(1.,58*t) for t in tails],
               scores=scores[0].tolist())
    if permutations:
        res.update(exceedances=(scores[1:]>=scores[0]-1e-9).sum(axis=0).tolist(),
                   null_mean=scores[1:].mean(axis=0).tolist())
    return res


def run():
    assert load(GATE)['gate_passed']
    deadline = time.perf_counter()+177
    pages = sources()
    models = banks()
    for f in load('known_solutions/fixtures.json'):
        if f['skip_positions']:
            assert all(y=='ᚠ' for x,y in zip(f['plaintext_runes'],f['ciphertext_runes']) if x=='ᚠ')
    tests = controls(pages,weights(models[0]))
    data,_ = layouts(pages)
    primary = [check(data,b,i,deadline) for i,b in enumerate(models)]
    s,e = data[35]
    data[35] = s,[j for j in e if j!=80]
    return dict(gate_passed=True,controls=tests,models=primary,numeric=pages[50],new_decryptions=[],
                alternate=[check(data,b,i,deadline,False) for i,b in enumerate(models)])


if __name__=='__main__':
    registered('E120-f-carrier',load(PLAN)|{'numpy':np.__version__},DEPS,run)
