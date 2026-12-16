"""Independent checks for mixture constraints, scores and scalar inversions."""
from collections import Counter,defaultdict
import json
import math
import time
import numpy as np
from verify_terminated_benchmark import ROOT,load,sha,to_indices,corpus
from verify_affine_feedback_unknown import CombinedVerifier


def distributions(bank,hold):
    rows = defaultdict(Counter)
    fixed = Counter()
    for word in bank:
        cursor = 0
        for j,(x,y) in enumerate(zip(word,word[1:])):
            if hold and x==0:
                fixed[j,y] += 1
            else:
                rows[cursor][j,(y-x)%29] += 1
                cursor += 1
    return rows,fixed,len(bank)


def check_marginal(dist,f):
    rows,fixed,n = dist
    upper = sum(n0*f[j][y] for (j,y),n0 in fixed.items())
    for slot in rows.values():
        upper += max(sum(m*f[j][(y+k)%29] for (j,y),m in slot.items()) for k in range(29))
    assert upper/n<=1+1e-9


def check_pair(bank,f,hold):
    # Reconstruct the four possible ways to consume the first two key increments.
    counts = Counter((b-a,c-b,not hold or a!=0,not hold or b!=0) for a,b,c in (w[:3] for w in bank))
    surface = np.zeros((29,29))
    u,v = np.indices((29,29))
    for (x,y,first,second),m in counts.items():
        surface += m*f[(x+(u if first else 0))%29,(y+((v if first else u) if second else 0))%29]
    assert surface.max()/len(bank)<=1+1e-9


def validate_models(a,b,c,d,raw,banks):
    test_count = 0
    words = [s[i:j] for s,e in raw.values() for i,j in zip(e[:-2],e[1:-1]) if 2<=j-i<=10]
    for k,bank in enumerate(banks):
        for n in range(2,11):
            w = [v for v in bank if len(v)==n]
            for hold in (False,True):
                dist = distributions(w,hold)
                if k==0:
                    for case in a['cases']:
                        if case['hold']==hold:
                            check_marginal(dist,case['factors'][str(n)])
                for model in [k,3]:
                    check_marginal(dist,b['factors'][model][str(n)])
                    if n>=3:
                        for item in (c,d):
                            check_pair(w,np.array(item['factors'][model][str(n)]),hold)
                            test_count += 841
    for data in [a,b,d]:
        for case in data['cases']:
            sign = case.get('sign',1)
            factors = case['factors'] if data is a else data['factors'][case['bank']]
            scores = []
            for word in words:
                if data is d and len(word)==2:
                    continue
                ds = [(y-x)*sign%29 for x,y in zip(word,word[1:])]
                f = factors[str(len(word))]
                value = f[ds[0]][ds[1]] if data is d else sum(row[x] for row,x in zip(f,ds))
                scores.append(math.log(value))
            target = case['unknown']['pooled'] if data is b else case['unknown']
            assert abs(sum(scores)-target['log'])<1e-8
            assert math.isclose(target['adjusted'],min(1.,(88 if data is b else 8)*math.exp(-sum(scores))))
    return test_count


def verify_pages(raw,e,f,g,train):
    start = Counter(w[0] for w in train)
    freq = Counter(x for w in train for x in w)
    pair = Counter((x,y) for w in train for x,y in zip(w,w[1:]))
    prev = Counter(x for x,y in pair.elements())
    pos = Counter((len(w),i,x) for w in train for i,x in enumerate(w))
    sizes = Counter(map(len,train))
    total = sum(freq.values())
    def replay(pid,plain,rule):
        s,ends = raw[int(pid)]
        p = to_indices(plain)
        k,sign,a,b = rule
        old = y = 0
        scores = []
        for i,(x,cipher) in enumerate(zip(p,s,strict=True)):
            y = (y+sign*(x-(a,b)[e['flags'][k][old]]))%29
            assert y==cipher
            if not i or i in ends:
                prob = (start[x]+.5)/(len(train)+14.5)
            else:
                prob = (pair[old,x]+5*(freq[x]+.5)/(total+14.5))/(prev[old]+5)
            scores.append(math.log(prob))
            old = x
        return scores
    count = 0
    for pid,t in e['unknown']['pages'].items():
        z = replay(pid,t['plain'],t['rule'])
        assert abs(sum(z[:t['split']])-t['train'])<1e-8
        assert abs(sum(z[t['split']:])-t['scores'][0])<1e-8
        assert t['p']==sum(x>=t['scores'][0]-1e-8 for x in t['scores'])/5000
        count += 1
    for pid,t in f['unknown'].items():
        assert pid not in t['recipients'] and t['rule']==e['unknown']['pages'][pid]['rule']
        score = 0.
        for j,r in t['recipients'].items():
            val = sum(replay(j,r['plain'],t['rule']))
            assert abs(val-r['score'])<1e-8
            score += val
            count += 1
        assert abs(score-t['values'][0])<1e-7
        assert t['p']==sum(x>=score-1e-8 for x in t['values'])/5000
    for partition in g['unknown']:
        for t in partition:
            assert set(t['train']).isdisjoint(t['test'])
            score = 0.
            for j,text in t['plain'].items():
                s,ends = raw[int(j)]
                p = to_indices(text)
                y = 0
                for x,cipher in zip(p,s,strict=True):
                    y = (y+t['sign']*(x-t['key'][y]))%29
                    assert y==cipher
                count += 1
                if int(j) in t['test']:
                    for a,b in zip([0]+ends,ends):
                        for i in range(max(a,1),b):
                            base = (freq[p[i]]+1)/(total+29)
                            prob = base if not a or b==len(p) else (pos[b-a,i-a,p[i]]+29*base)/(sizes[b-a]+29)
                            score += math.log(prob)
            assert abs(score-t['scores'][0])<1e-7
            assert t['p']==sum(x>=score-1e-8 for x in t['scores'])/5000
    return count


def main():
    tick = time.perf_counter()
    runs = [r for r in map(json.loads,(ROOT/'experiment_log.jsonl').read_text(encoding='utf-8').splitlines())
            if r['status']=='completed' and r['experiment'][:4] in [f'E{i}' for i in range(135,142)]]
    assert len(runs)==7
    for r in runs:
        assert sha(r['output'])==r['output_sha256']
        for path,h in r['input_dependencies'].items():
            assert sha(path)==h
    a,b,c,d,e,f,g = [load(r['output']) for r in runs]
    pages = [p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56]
    anchors = CombinedVerifier.source_anchors(type('Audit',(),{'counts':Counter()})())
    assert all(v['gate_passed'] and v['numeric']==pages[50] for v in (a,b,d,e,f,g))
    assert not c['gate_passed'] and all('unknown' not in k for k in c['cases'])
    audit = {r['page']:r['canonical']['segment_ends'] for r in load('results/E026-boundary-audit-314198a84563.json')['pages']}
    raw = {p['page']:(to_indices(p['runes']),audit[p['id']]) for p in pages if p['rune_count']}
    rows = corpus()
    chapters = load('experiments/fragment_benchmark_plan.json')['training_chapters']
    train = [tuple(w) for r in rows if r['chapter'] in chapters for w in r['words']]
    held = [tuple(w) for r in rows if r['chapter'] in ['X','XI','XII'] for w in r['words']]
    known = []
    for fixture in load('known_solutions/fixtures.json'):
        if fixture.get('eligible_language_training') and fixture['id'].startswith('LP1-'):
            v = to_indices(fixture['plaintext_runes'])
            for pid in fixture['page_ids']:
                ends = audit[pid]
                known.extend(tuple(v[j:k]) for j,k in zip(ends[:-2],ends[1:-1]))
                v = v[ends[-1]:]
    rec = dict(anchors=anchors,pair_checks=validate_models(a,b,c,d,raw,[train,known,held]),
               page_inverses=verify_pages(raw,e,f,g,train),verifier=sha('scripts/verify_phase40.py'),
               seconds=time.perf_counter()-tick)
    with (ROOT/'results/phase40_validation.json').open('x',encoding='utf-8') as fp:
        fp.write(json.dumps(rec,ensure_ascii=False,indent=2)+'\n')
    print({k:v for k,v in rec.items() if k!='anchors'})


if __name__=='__main__':
    main()
