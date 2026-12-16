"""Audit stored phase 42 runs against the original transcriptions."""
from collections import Counter
import json
import math
import time
from verify_terminated_benchmark import ROOT,load,sha,to_indices,corpus
from verify_affine_feedback_unknown import CombinedVerifier


def verify_pages(raw,b,f,train):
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
        result = 0.
        for a,z in zip([0]+ends,ends):
            for i in range(a,z):
                x = p[i]
                old = p[i-1] if i else 0
                offset = (2*s[i-1] if i else 0)-(s[i-2] if i>=2 else 0)
                assert (offset+rule['sign']*(x-rule['key'][old]))%29==s[i]
                base = (freq[x]+1)/(total+29)
                q = base if not a or z==len(s) else (pos[z-a,i-a,x]+29*base)/(sizes[z-a]+29)
                u = (start[x]+.5)/(len(train)+14.5) if i==a else (
                    pair[old,x]+5*(freq[x]+.5)/(total+14.5))/(prev[old]+5)
                result += math.log(29*math.sqrt(q*u))
        return result

    total_pages = 0
    for t in b['trials']:
        rule = t['fit']['rule']
        test = t['test']
        for part,score,held in [(t['fit']['fitted'],rule['score'],False),(test['plain'],test['scores'][0],True)]:
            assert set(part)=={str(i) for i in raw if (i%4==t['fold'])==held}
            assert abs(sum(replay(pid,v,rule) for pid,v in part.items())-score)<1e-6
            total_pages += len(part)
        assert test['p']==sum(x>=test['scores'][0]-1e-8 for x in test['scores'])/5000
    for mode in f['modes']:
        for partition in mode['unknown']:
            for rec in partition:
                score = 0.
                assert set(rec['train']).isdisjoint(rec['test'])
                for pid,text in rec['plain'].items():
                    s,ends = raw[int(pid)]
                    p = to_indices(text)
                    c = d = 0
                    for y,x in zip(s,p,strict=True):
                        h = (d,c,(c-d)%29)[mode['mode']]
                        m,k = rec['key'][h]
                        d = (d+pow(m,-1,29)*(x-k))%29
                        c = (c+d)%29
                        assert c==y
                    if int(pid) in rec['test']:
                        for a,z in zip([0]+ends,ends):
                            for i in range(max(a,2),z):
                                base = (freq[p[i]]+1)/(total+29)
                                prob = base if not a or z==len(s) else (pos[z-a,i-a,p[i]]+29*base)/(sizes[z-a]+29)
                                score += math.log(prob)
                    total_pages += 1
                assert abs(score-rec['scores'][0])<1e-6
                assert rec['p']==sum(x>=score-1e-8 for x in rec['scores'])/5000
    return total_pages


def lower(laws,cap):
    p = [1.]
    for law in laws:
        p = [sum(p[j]*law[i-j] for j in range(min(i+1,len(p))) if i-j<len(law))
             for i in range(min(cap+1,len(p)+len(law)-1))]
    return sum(p)


def cap(q,n):
    return len(q)-n+1-len({tuple(q[i:i+n]) for i in range(len(q)-n+1)})


def verify_bounds(raw,b,c,e,g):
    totals = [[[0]*29 for _ in range(29)] for _ in range(3)]
    for pid,(s,_) in raw.items():
        key = str(pid)
        d = [(y-x)%29 for x,y in zip(s,s[1:])]
        curvature = [(y-x)%29 for x,y in zip(d,d[1:])]
        ratios = [next(r for r in range(29) if r*x%29==y) if x else 29 for x,y in zip(d,d[1:])]
        for mode,(q,run) in enumerate([(curvature,b),(ratios,e)]):
            for j,n in enumerate([3,4,5]):
                r = run['tests'][j]['rows'][key]
                assert cap(q,n)==r['cap']
                if n==4:
                    spans = [i+1 for i in range(len(q)-n+1) if q[i:i+n] in
                             [q[k:k+n] for k in range(i)]]
                    assert sorted(spans)==sorted(i for group in r['starts'] for i in group[1:])
                if j:
                    prefix = range(29) if not mode else [29]+[d[0]*i%29 for i in range(1,29)]
                    assert max(cap([x]+q,n) for x in prefix)==g['full'][mode][key][j-1]
        best = [0]*3
        triples = list(zip(s,s[1:],s[2:]))
        for a in range(29):
            for z in range(29):
                seq = bytes((r-a*y-z*x)%29 for x,y,r in triples)
                for j,n in enumerate([3,4,5]):
                    v = len(seq)-n+1-len({seq[i:i+n] for i in range(len(seq)-n+1)})
                    totals[j][a][z] += v
                    best[j] = max(best[j],v)
        assert best==[t['rows'][key]['cap'] for t in c['tests']]
    assert totals==[t['common'] for t in c['tests']]


def check_tail(laws,res):
    tabs = []
    for row in laws.values():
        n = sum(row.values())
        tabs.append([row.get(str(i),0)/n for i in range(1+max(map(int,row)))])
    assert math.isclose(lower(tabs,res['cap']),res['lower'],rel_tol=1e-9)


def main():
    tick = time.perf_counter()
    runs = [r for r in map(json.loads,(ROOT/'experiment_log.jsonl').read_text(encoding='utf-8').splitlines())
            if r['status']=='completed' and r['experiment'][:4] in [f'E{i}' for i in range(149,156)]]
    assert len(runs)==7
    for r in runs:
        assert sha(r['output'])==r['output_sha256']
        for path,h in r['input_dependencies'].items():
            assert sha(path)==h
    a,b,c,d,e,f,g = [load(r['output']) for r in runs]
    pages = [p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56]
    anchors = CombinedVerifier.source_anchors(type('Audit',(),{'counts':Counter()})())
    assert all(v['gate_passed'] and v['numeric']==pages[50] for v in (a,b,c,d,e,f,g))
    audit = {r['page']:r['canonical']['segment_ends'] for r in load('results/E026-boundary-audit-314198a84563.json')['pages']}
    raw = {p['page']:(to_indices(p['runes']),audit[p['id']]) for p in pages if p['rune_count']}
    rows = corpus()
    chapters = load('experiments/fragment_benchmark_plan.json')['training_chapters']
    train = [tuple(w) for r in rows if r['chapter'] in chapters for w in r['words']]
    verify_bounds(raw,b,c,e,g)
    for j,item in enumerate(b['tests']):
        for run in (b,c,e):
            test = run['tests'][j]
            rec = test['cases']['pooled']
            assert rec['cap']==sum(r['cap'] for r in test['rows'].values())
            check_tail(item['laws'],rec)
        masked = d['tests'][j]
        for rows in masked['cases']:
            for law,res in zip(masked['laws'],rows):
                check_tail(law,res)
    rec = dict(anchors=anchors,page_inverses=verify_pages(raw,a,f,train),grid_checks=841*3*len(raw),
               pooled_laws=21,seconds=time.perf_counter()-tick,verifier=sha('scripts/verify_phase42.py'))
    with (ROOT/'results/phase42_validation.json').open('x',encoding='utf-8') as fp:
        fp.write(json.dumps(rec,ensure_ascii=False,indent=2)+'\n')
    print({k:v for k,v in rec.items() if k!='anchors'})


if __name__=='__main__':
    main()
