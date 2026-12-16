"""E100. Reuse E098 scores, allowing a single conditional law per section."""
import math
import time
from marker_envelope import (DEPS,inputs,sources,registered,load,probabilities,control_pages,
                             transform,evaluate,coarse,MARKERS,PRIOR,PLAN as PREPLAN)

PLAN = 'experiments/section_marker_plan.json'
RESULT = 'results/E098-marker-envelope-88c0c9454bec.json'
SECTIONS = 'experiments/section_plan.json'


def combine(rows,splits):
    profiles = []
    for split in splits:
        records = []
        for s in split:
            scores = [sum(r['scores'][i] for r in rows if r['page'] in s['page_ids']) for i in range(12)]
            records.append(dict(group=s['id'],scores=scores,best=max(scores)))
        profiles.append(dict(records=records,total=sum(r['best'] for r in records)))
    best = max(t['total'] for t in profiles)
    return dict(profiles=profiles,log_envelope=best,upper_bound=math.exp(min(0,best)),
                global_max=max(sum(r['scores'][i] for r in rows) for i in range(12)),
                page_max=sum(max(r['scores']) for r in rows))


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    groups = load(SECTIONS)['sections']
    splits = [groups[:9],groups[:7]+groups[-1:]]
    for split in splits:
        assert sorted(k for s in split for k in s['page_ids'])==[p['id'] for p in pages]
    words,plain,ends = inputs()
    model = probabilities(words)
    simple = coarse(words,model[None])
    trials = []
    for w in range(4):
        raw = control_pages(pages,plain,ends,w*13000,21)
        data = {}
        for n,(c,cuts) in raw.items():
            seq = transform(c,(21,1,'prime',True,11))
            j, = [j for j,s in enumerate(splits[w%2]) if f'LP2-{n:02}' in s['page_ids']]
            t = [0]
            m = MARKERS[(j+w)%3]
            for i in range(1,len(seq)):
                t.append((t[-1]+int(seq[i-(j+w)%2]!=m))%29)
            data[n] = (t,cuts)
        trial = evaluate(data,model,simple,deadline)
        trials.append(combine(trial['pages'],splits))
    gate = all(t['upper_bound']>.05 for t in trials)
    out = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        rows = load(RESULT)['unknown']['pages']
        assert [r['page'] for r in rows]==[p['id'] for p in pages if p['rune_count']]
        out['unknown'] = combine(rows,splits)
    return out


if __name__=='__main__':
    registered('E100-section-marker',load(PLAN),DEPS+[PREPLAN,PRIOR,RESULT,SECTIONS,PLAN,
               'experiments/marker_envelope.py','experiments/section_marker.py'],run)
