"""E144. Calibrate section sizes before testing independent tables."""
import random
import time
import numpy as np
from word_equality import groups
from plain_front import (DEPS as PRIOR,registered,load,sources,layouts,windows,models,fit,evaluate,
                         measure,transform)

PLAN = 'experiments/plain_sections_plan.json'
GATE = 'results/E142-plain-front-398d3d44967f.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/plain_sections.py']


def apply(data,lm,deadline,seed,draws,control=None):
    last = max(data)
    train = {pid:w for pid,w in data.items() if pid!=last}
    test = {last:data[last]}
    best = fit(train,lm,64,deadline)
    res = evaluate(test,lm,best['rule'],draws,seed,deadline)
    out = dict(fit=best,test=res,last=last)
    if control:
        truth,key,sign,diff = control
        stats = measure(best,res,test,truth,key,sign,diff)
        ok = stats['exact_fit'] and stats['visited']==stats['correct_visited']
        ok &= best['rule']['difference']==diff and best['rule']['sign']==sign and res['p']<=.01
        out.update(stats=stats,passed=ok)
    return out


def run():
    assert load(GATE)['gate_passed']
    deadline = time.perf_counter()+177
    pages = sources()
    lm = models()
    texts = [list(windows(i)) for i in range(4)]
    sections = list(groups())[1:]
    tests = []
    for j,(name,_,ids) in enumerate(sections):
        controls = []
        for i in range(2):
            rng = random.Random(4114400+2*j+i)
            key = [rng.randrange(29) for _ in range(29)]
            sign,diff = (-1)**(j+i),i==0
            data,truth = {},{}
            for pid,p,_,e in texts[(j+i)%4]:
                if f'LP2-{pid:02}' in ids:
                    data[pid] = transform(p,key,sign,difference=diff,decrypt=False),e
                    truth[pid] = p
            controls.append(apply(data,lm,deadline,4114500+2*j+i,199,(truth,key,sign,diff)))
        tests.append(dict(name=name,controls=controls,enabled=all(c['passed'] for c in controls)))
    gate = any(t['enabled'] for t in tests)
    if gate:
        raw,_ = layouts(pages)
        for j,t in enumerate(tests):
            if t['enabled']:
                data = {n:w for n,w in raw.items() if f'LP2-{n:02}' in sections[j][2]}
                t['unknown'] = apply(data,lm,deadline,4114600+j,4999)
    return dict(gate_passed=gate,sections=tests,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E144-plain-sections',load(PLAN)|{'numpy':np.__version__},DEPS,run)
