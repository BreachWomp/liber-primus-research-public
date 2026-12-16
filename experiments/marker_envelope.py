"""E098. Composite conditional bound with pagewise marker and direction choices."""
from collections import Counter
import math
import time
from marker_scan import (DEPS,inputs,sources,layouts,registered,load,positions,
                         probabilities,repeat_sites,log_normalizer,control_pages,transform)

PLAN = 'experiments/marker_envelope_plan.json'
PRIOR = 'results/E097-marker-9fe4c7211e17.json'
MARKERS = (21,27,28)


def category(l,j):
    return 'single' if l==1 else 'start' if j==0 else 'end' if j==l-1 else 'interior'


def coarse(words,base):
    counts = {k:Counter() for k in ('single','start','end','interior')}
    for word in words:
        for j,x in enumerate(word):
            counts[category(len(word),j)][x] += 1
    return {k:[(c[x]+20*base[x])/(c.total()+20) for x in range(29)] for k,c in counts.items()}


def evaluate(data,model,simple,deadline):
    pages = []
    summary = Counter()
    for n,(seq,ends) in sorted(data.items()):
        if time.perf_counter()>deadline:
            raise TimeoutError('Envelope')
        pos = positions(seq,ends)
        pool = range(ends[0]+1,ends[-2] if len(ends)>1 else 0)
        hits = repeat_sites(seq)
        kept = [i for i in hits if i in pool]
        scores = []
        for delta in (0,-1):
            for m in MARKERS:
                for rough in (False,True):
                    def odds(i):
                        key = pos[i+delta]
                        p = simple[category(*key)][m] if rough else model.get(key,model[None])[m]
                        return p/(1-p)
                    value = sum(math.log(odds(i)) for i in kept)
                    value -= log_normalizer([odds(i) for i in pool],len(kept))
                    scores.append(value)
        pages.append(dict(page=f'LP2-{n:02}',eligible=len(pool),kept=kept,
                          excluded=[i for i in hits if i not in pool],scores=scores))
        summary.update(category(*pos[i]) for i in kept)
    best = sum(max(p['scores']) for p in pages)
    return dict(pages=pages,counts=summary,log_envelope=best,upper_bound=math.exp(min(0,best)),
                totals=[sum(p['scores'][i] for p in pages) for i in range(12)])


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    words,plain,ends = inputs()
    model = probabilities(words)
    simple = coarse(words,model[None])
    trials = []
    for w in range(4):
        raw = control_pages(pages,plain,ends,w*13000,21)
        data = {}
        for n,(c,cuts) in raw.items():
            seq = transform(c,(21,1,'prime',True,11))
            t = [0]
            m = MARKERS[(n+w)%3]
            for i in range(1,len(seq)):
                t.append((t[-1]+int(seq[i-(n+w)%2]!=m))%29)
            data[n] = (t,cuts)
        trials.append(evaluate(data,model,simple,deadline))
    gate = all(t['upper_bound']>.05 for t in trials)
    out = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        data,rec = layouts(pages)
        prior = load(PRIOR)
        assert rec==prior['records']
        out['unknown'] = evaluate(data,model,simple,deadline)
        out['original_totals'] = [sum(prior['unknown'][s]['scores'][i] for s in
                                      ('discovery','transfer')) for i in MARKERS]
    return out


if __name__=='__main__':
    registered('E098-marker-envelope',load(PLAN),DEPS+[PLAN,PRIOR,'experiments/marker_envelope.py'],run)
