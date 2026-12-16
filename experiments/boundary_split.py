"""E112. Separate the two different positive controls for E111."""
import random
import time
from collections import defaultdict
import numpy as np
from boundary_transfer import (DEPS,groups,model,simulate,analyze,sources,inputs,layouts,segments,
                               registered,load)

PLAN = 'experiments/boundary_split_plan.json'
FIRST = 'results/E111-boundary-transfer-03deb354fb24.json'


def deficit(data,bank,i):
    rng = random.Random(3601111+i)
    result = {}
    for n,words in data.items():
        out = []
        for w in words:
            if len(w) in bank:
                rng.choice(bank[len(w)])
            else:
                for _ in w:
                    rng.randrange(29)
            c = [rng.randrange(29) for _ in w]
            if out:
                same = rng.randrange(150)==0
                c[0] = out[-1][-1] if same else (out[-1][-1]+rng.randrange(1,29))%29
                assert (c[0]==out[-1][-1])==same
            out.append(c)
        result[n] = out
    return result


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    raw,_ = layouts(pages)
    data = {n:segments(s,e) for n,(s,e) in raw.items()}
    scopes = groups()
    prob = model({tuple(r) for g,r,ids in scopes})
    bank = defaultdict(list)
    for w in inputs()[0]:
        bank[len(w)].append(w)
    first = load(FIRST)
    assert not first['gate_passed'] and 'unknown' not in first
    gate = sum(t['tests'][0]['ratio']['adjusted_p']<=.05 for t in first['controls'])>=3
    trials = []
    for offset,func,name in [(100,simulate,'ratio'),(200,deficit,'deficit')]:
        block = [analyze(func(data,bank,i),prob,scopes[:1],3602111+i,999,deadline)
                 for i in range(offset,offset+4)]
        gate &= sum(t['tests'][0][name]['adjusted_p']<=.05 for t in block)>=3
        trials.extend(block)
    out = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        out['unknown'] = analyze(data,prob,scopes,3603111,4999,deadline)
    return out


if __name__=='__main__':
    registered('E112-boundary-split',load(PLAN)|{'numpy':np.__version__},
               DEPS+[PLAN,FIRST,'experiments/boundary_split.py'],run)
