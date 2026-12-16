"""E106. Test the necessary word masks of feedback rules regardless of key."""
from collections import Counter,defaultdict
import math
import random
import time
import numpy as np
from marker_scan import layouts
from pair_feedback import DEPS as PRIOR, A, B, inputs, sources, registered, load

PLAN = 'experiments/pair_word_plan.json'
SECTIONS = 'experiments/section_plan.json'
DEPS = PRIOR+[PLAN,SECTIONS,'experiments/pair_words.py','results/E105-pair-feedback-a329e78f9f48.json']
INJECT = ((20,16),(1,7),(28,5),(9,23))


def segments(data):
    return [(n,seq[i:j]) for n,(seq,ends) in sorted(data.items())
            for i,j in zip(ends[:-2],ends[1:-1]) if 2<=j-i<=14]


def mask(word,a,b):
    return sum(1<<j for j,(x,y) in enumerate(zip(word,word[1:])) if (a*x+b)%29==y)


def reference(edges,hits):
    return (math.lgamma(hits+.5)+math.lgamma(edges-hits+.5)-
            math.lgamma(edges+1)-2*math.lgamma(.5))


def tables(bank,deadline):
    counts = {}
    for length,words in bank.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('Word bank')
        totals = defaultdict(lambda:np.zeros(len(A),dtype=np.int32))
        for word,multiplicity in Counter(map(tuple,words)).items():
            codes = np.zeros(len(A),dtype=int)
            for x,y in reversed(list(zip(word,word[1:]))):
                codes = 2*codes+((A*x+B)%29==y)
            for code in np.unique(codes):
                totals[int(code)][codes==code] += multiplicity
        assert np.all(sum(totals.values())==len(words))
        counts[length] = dict(totals)
    return counts


def likelihood(rows,counts,bank):
    edges = sum(l-1 for l,m in rows)
    hits = sum(m.bit_count() for l,m in rows)
    result = np.full(len(A),-reference(edges,hits))
    for (length,code),mult in Counter(rows).items():
        ones = code.bit_count()
        background = (1/29)**ones*(28/29)**(length-1-ones)
        result += mult*np.log((counts[length].get(code,0)+20*background)/(len(bank[length])+20))
    return dict(edges=edges,hits=hits,words=len(rows),scores=result.tolist())


def stats(record):
    j = int(np.argmax(record['scores']))
    best = record['scores'][j]
    return dict(**record,rule=[int(A[j]),int(B[j])],maximum=best,
                adjusted_bound=min(1.,12*math.exp(min(0,best))))


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    train,held,cuts = inputs()
    bank = {l:[w for w in train if len(w)==l] for l in range(2,15)}
    counts = tables(bank,deadline)
    data,_ = layouts(pages)
    rows = segments(data)
    other = {}
    pos = 0
    for n,(seq,_) in data.items():
        length = len(seq)
        other[n] = (held[pos:pos+length],[i for i in range(1,length) if pos+i in cuts]+[length])
        pos += length
    trials = []
    for i,(a,b) in enumerate(INJECT):
        rng = random.Random(3501106+i)
        simulated = []
        for _,w in rows:
            length = len(w)
            choices = bank[length]
            j = rng.randrange(len(choices)+20)
            sample = choices[j] if j<len(choices) else [rng.randrange(29) for _ in w]
            simulated.append((length,mask(sample,a,b)))
        fit = stats(likelihood(simulated,counts,bank))
        external = stats(likelihood([(len(w),mask(w,a,b)) for _,w in segments(other)],counts,bank))
        fit.update(injected=[a,b],external=external,exact=fit['rule']==[a,b])
        trials.append(fit)
    gate = all(t['exact'] and t['maximum']>math.log(.05/12) for t in trials)
    out = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        groups = load(SECTIONS)['sections']
        results = []
        for group in [dict(id='pooled',page_ids=[p['id'] for p in pages])]+groups:
            selected = [(len(w),mask(w,1,0)) for n,w in rows if f'LP2-{n:02}' in group['page_ids']]
            r = stats(likelihood(selected,counts,bank))
            a,b = r['rule']
            expected = 0.
            for length,mult in Counter(l for l,m in selected).items():
                num = sum(mask(w,a,b).bit_count() for w in bank[length])
                expected += mult*(num+20*(length-1)/29)/(len(bank[length])+20)
            results.append(dict(group=group['id'],expected=expected,**r))
        partitions = [results[1:10],results[1:8]+results[-1:]]
        combined = [sum(t['maximum']+reference(t['edges'],t['hits']) for t in split)
                    -reference(results[0]['edges'],results[0]['hits']) for split in partitions]
        out['unknown'] = dict(groups=results,split_scores=combined,
                              adjusted_bound=min(1.,12*math.exp(min(0,max(combined)))))
    return out


if __name__=='__main__':
    registered('E106-pair-words',load(PLAN)|{'numpy':np.__version__},DEPS,run)
