"""Paired independent page relabelings for cross-page transition profiles."""
import time
import random
import numpy as np
from transition_scan import sources, distribution, registered, DEPS, load, to_indices, adjacency, ANCHOR

PLAN = 'experiments/transition_profile_plan.json'
NAMES = ['same', 'ordered', 'step']
X = np.arange(29)
Y = (X[:,None]+np.arange(1,29))%29


def profiles(m):
    off = m[:,X[:,None],Y]
    return (m[:,X,X], off.reshape(len(m),-1), off.sum(axis=1))


def statistic(first, second):
    return np.stack([(f*s).sum(axis=1) for f,s in zip(profiles(first),profiles(second))],axis=1)


def evaluate(data, seed, draws, deadline):
    parts = [np.array([adjacency(data[n]) for n in sorted(data) if n%2==split]) for split in (0,1)]
    observed = [part.sum(axis=0,keepdims=True) for part in parts]
    scores = statistic(*observed)[0]
    batches = [distribution(part,draws,seed+i,deadline) for i,part in enumerate(parts)]
    trials = np.concatenate([statistic(x,y) for x,y in zip(*batches,strict=True)])
    result = dict(seed=seed, matrices=[m[0].tolist() for m in observed])
    for j,key in enumerate(NAMES):
        k = int((trials[:,j] >= scores[j]).sum())
        prob = (k+1)/(draws+1)
        result[key] = dict(score=int(scores[j]), null=trials[:,j].tolist(),
                           expected=float(trials[:,j].mean()), exceedances=k, p=prob,
                           adjusted_p=min(1.,prob*3))
        if j != 1:
            result[key]['vectors'] = [profiles(m)[j][0].tolist() for m in observed]
    return result


def control(pages,i):
    rng = random.Random(3301094+i)
    def weight(x,y):
        if x==y:
            return 8 if i==0 and x==0 else 0
        if i==1 and (y-x)%29==1:
            return 6
        if i==2 and (y-x)%29 in (1,5,11,19):
            return 3
        return 1
    choices = [[y for y in range(29) for _ in range(weight(x,y))] for x in range(29)]
    result = {}
    for p in pages:
        if p['rune_count']:
            c = [rng.randrange(29)]
            for _ in range(1,p['rune_count']):
                c.append(rng.choice(choices[c[-1]]))
            result[p['page']] = c
    return result


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    trials = [evaluate(control(pages,i),3304093+2*i,199,deadline) for i in range(3)]
    gate = all(t[key]['adjusted_p']<=.05 for t,key in zip(trials,NAMES))
    out = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        data = {p['page']:to_indices(p['runes']) for p in pages if p['rune_count']}
        out['unknown'] = evaluate(data,3305093,9999,deadline)
    return out


if __name__ == '__main__':
    registered('E093-transition-profile', load(PLAN)|{'numpy':np.__version__},
               DEPS+[PLAN,'experiments/transition_profile.py']+list(load(ANCHOR)['anchors']['files']),run)
