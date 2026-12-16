"""Independent counts, alternative minimizer, encryption replay and randomization tails."""
from collections import Counter
import json
import math
import time
from verify_terminated_benchmark import ROOT,load,sha,to_indices,corpus
from verify_affine_feedback_unknown import CombinedVerifier


def word_check(words,m,hold):
    n = len(words[0])
    counts = Counter(words)
    candidates = [[set() for _ in range(29)] for _ in range(n-1)]
    forced = set()
    for w in counts:
        t = 0
        for a,b in zip(w,w[1:]):
            if hold and a==0:
                if b==0:
                    forced.add(w)
            else:
                candidates[t][(b-a)%29].add(w)
                t += 1
    assert sum(counts[w] for w in forced)==m['forced']
    claimed = m['upper']
    witness = forced.union(*(col[x] for col,x in zip(candidates,m['witness'])))
    assert sum(counts[w] for w in witness)==claimed
    if n<=10:
        # Refute existence of a strictly cheaper schedule using sets in natural order.
        def cheaper(i,covered,budget):
            if budget<=0:
                return False
            if i>=n-1:
                return True
            for option in candidates[i]:
                new = option-covered
                if not new:
                    return cheaper(i+1,covered,budget)
            return any(cheaper(i+1,covered|option,budget-sum(counts[w] for w in option-covered))
                       for option in candidates[i])
        assert claimed==m['lower'] and not cheaper(0,forced,claimed-m['forced'])
    else:
        assert m['lower']==m['forced']


def score_replay(raw,a,train):
    start = Counter(w[0] for w in train)
    freq = Counter(x for w in train for x in w)
    pair = Counter((x,y) for w in train for x,y in zip(w,w[1:]))
    prev = Counter(x for x,y in pair.elements())
    total = sum(freq.values())+14.5
    def score(p,ends,lo,hi):
        val = 0.
        for i in range(lo,hi):
            x = p[i]
            if not i or i in ends:
                prob = (start[x]+.5)/(len(train)+14.5)
            else:
                y = p[i-1]
                prob = (pair[y,x]+5*(freq[x]+.5)/total)/(prev[y]+5)
            val += math.log(prob)
        return val
    for pid,(s,e) in raw.items():
        rec = a['unknown']['pages'][str(pid)]
        split = rec['split']
        scores = []
        for fit in rec['fit']:
            p = to_indices(fit['plain'])
            m = fit['marker']
            c = []
            for x,k in zip(p,fit['key'],strict=True):
                y = (x+k)%29
                if m is not None and c:
                    if x==m:
                        y = c[-1]
                    elif y==c[-1]:
                        y = (m+k)%29
                c.append(y)
            assert c==s and abs(score(p,e,0,split)-fit['train'])<1e-8
            scores.append(score(p,e,split,len(p)))
        base = [(v-k)%29 for v,k in zip(s,rec['fit'][0]['key'])]
        x,y = scores
        for v,t in zip([x,x-y,x-score(base,e,split,len(s))],rec['tests']):
            assert abs(v-t['observed'])<1e-8
            assert sum(r>=v-1e-8 for r in t['scores'][1:])==t['exceed']
    for i,t in enumerate(a['unknown']['pooled']):
        assert all(abs(sum(row)-x)<1e-7 for row,x in zip(zip(*(v['tests'][i]['scores']
            for v in a['unknown']['pages'].values())),t['scores'],strict=True))


def main():
    tick = time.perf_counter()
    runs = [r for r in map(json.loads,(ROOT/'experiment_log.jsonl').read_text(encoding='utf-8').splitlines())
            if r['status']=='completed' and r['experiment'][:4] in [f'E{i}' for i in range(129,135)]]
    assert len(runs)==6
    for r in runs:
        assert sha(r['output'])==r['output_sha256']
        for path,h in r['input_dependencies'].items():
            assert sha(path)==h
    a,b,c,d,e,f = [load(r['output']) for r in runs]
    pages = [p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56]
    anchors = CombinedVerifier.source_anchors(type('Audit',(),{'counts':Counter()})())
    assert all(v['gate_passed'] and v['numeric']==pages[50] for v in (a,b,c,d,e,f))
    audit = {r['page']:r['canonical']['segment_ends'] for r in load('results/E026-boundary-audit-314198a84563.json')['pages']}
    raw = {p['page']:(to_indices(p['runes']),audit[p['id']]) for p in pages if p['rune_count']}
    train = [tuple(w) for r in corpus() if r['chapter'] in load('experiments/fragment_benchmark_plan.json')['training_chapters'] for w in r['words']]
    score_replay(raw,a,train)
    stats = [0,0,0]
    items = []
    gaps = []
    for pid,(s,ends) in raw.items():
        loc = [j for j in range(1,len(s)) if s[j]==s[j-1]]
        assert loc==d['sites'][str(pid)]
        gaps.extend(y-x for j,x in enumerate(loc) for y in loc[j+1:])
        stats[0] += len(loc)
        stats[1] += sum(x==y for x,y in zip(s,s[2:]))
        stats[2] += max(Counter((y-x)%29 for x,y in zip(s,s[1:]) if x!=y).values())
        items.extend(s[x:y] for x,y in zip(ends[:-2],ends[1:-1]) if 2<=y-x<=14)
    assert e['observed']==stats
    for m,model in e['models'].items():
        for obs,values,p in zip(stats,zip(*model['scores']),model['adjusted']):
            if p is not None:
                low,high = sum(v<=obs for v in values),sum(v>=obs for v in values)
                assert abs(min(1.,11*(1+min(low,high))/1000)-p)<1e-8
    for t in d['unknown']['clocks']+[d['unknown']['spacing']]:
        assert (1+sum(x>=t['observed']-1e-10 for x in t['null']))/10000==t['p']
    assert min(gaps)==d['unknown']['spacing']['minimum']
    hits = sum(any(x==y for x,y in zip(w,w[1:])) for w in items)
    for r,t in zip(b['cases'],c['unknown']):
        summary = r['unknown']['pooled']
        assert summary['hits']==hits and summary['n']==len(items)
        expected = score = 0.
        for n in range(2,15):
            bank = [w for w in train if len(w)==n]
            m = r['models'][str(n)]
            word_check(bank,m,r['hold'])
            tokens = [w for w in items if len(w)==n]
            expected += len(tokens)*m['lower']/len(bank)
            if n>10:
                continue
            hist = [Counter() for _ in range(n-1)]
            for w in bank:
                cursor = 0
                for j,(x,y) in enumerate(zip(w,w[1:])):
                    delta = y-x
                    if x or not r['hold']:
                        delta -= m['witness'][cursor]
                        cursor += 1
                    if delta%29:
                        hist[j][delta%29] += 1
            for w in tokens:
                for h,x,y in zip(hist,w,w[1:]):
                    if x!=y:
                        score += math.log(28*(h[(y-x)%29]+1)/(h.total()+28))
        assert abs(expected-summary['expected'])<1e-8 and abs(score-t['observed'])<1e-8
        assert t['lower']==(1+sum(v<=score+1e-8 for v in t['reference']))/5000
    for proof in f['proofs']:
        num,den = proof['r']
        assert proof['repeat_weight']+28*proof['nonrepeat_weight']==proof['denominator']
        assert proof['repeat_weight']*29*den==(den-num)*proof['denominator']
    rec = dict(anchors=anchors,replays=2*len(raw),exact_minima=18,words=len(items),hits=hits,
               observed=stats,verifier=sha('scripts/verify_phase39.py'),seconds=time.perf_counter()-tick)
    with (ROOT/'results/phase39_validation.json').open('x',encoding='utf-8') as fp:
        fp.write(json.dumps(rec,ensure_ascii=False,indent=2)+'\n')
    print({k:v for k,v in rec.items() if k!='anchors'})


if __name__=='__main__':
    main()
