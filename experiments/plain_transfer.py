"""E143. Predict reserved LP2 pages from the E142 estimator."""
from itertools import combinations
import time
import numpy as np
from plain_front import DEPS as PRIOR,registered,load,sources,layouts,models,fit,evaluate

PLAN = 'experiments/plain_transfer_plan.json'
GATE = 'results/E142-plain-front-398d3d44967f.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/plain_transfer.py']


def run():
    assert load(GATE)['gate_passed']
    deadline = time.perf_counter()+177
    pages = sources()
    data,_ = layouts(pages)
    lm = models()
    trials = []
    for i in range(4):
        train = {j:w for j,w in data.items() if j%4!=i}
        test = {j:w for j,w in data.items() if j%4==i}
        assert set(train).isdisjoint(test)
        row = fit(train,lm,64,deadline)
        trial = evaluate(test,lm,row['rule'],4999,4114300+i,deadline)
        trials.append(dict(fold=i,fit=row,test=trial))
    pairs = []
    for x,y in combinations(trials,2):
        a,b = x['fit']['rule'],y['fit']['rule']
        known = set(range(29))-set(a['missing'])-set(b['missing'])
        same = a['difference']==b['difference'] and a['sign']==b['sign']
        pairs.append(dict(folds=[x['fold'],y['fold']],shared=len(known),mode=same,
                          equal=sum(a['key'][j]==b['key'][j] for j in known) if same else None))
    return dict(gate_passed=True,trials=trials,agreement=pairs,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E143-plain-transfer',load(PLAN)|{'numpy':np.__version__},DEPS,run)
