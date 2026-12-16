"""Independent arithmetic checks. Shares source parser and corpus tokenization."""
import json
import math
import time
from collections import Counter,defaultdict
import numpy as np
from verify_terminated_benchmark import ROOT,load,sha,to_indices,corpus
from verify_affine_feedback_unknown import CombinedVerifier


def bank(words):
    s,ends = [],set()
    for w in words:
        s.extend(w)
        ends.add(len(s))
    for j in range(len(s)-3):
        yield tuple(s[j:j+4]),flags(j,ends)


def flags(i,e):
    return int(i+1 in e)+2*int(i+2 in e)+4*int(i+3 in e)


def minimum(samples,m):
    if not samples:
        assert m is None
        return
    cube = np.zeros((30,30,30),dtype=np.int64)
    for w in samples:
        if (0,0) in zip(w,w[1:]):
            continue
        required = [(w[i+1]-x)%29 for i,x in enumerate(w[:3]) if x]
        cube[tuple(required+[29]*(3-len(required)))] += 1
    # Number avoiding all three equalities by three matrix contractions.
    free = 1-np.eye(29,30,dtype=np.int64)
    counts = np.einsum('abc,ia,jb,kc->ijk',cube,free,free,free,optimize=True)
    assert m['n']==len(samples) and m['forced']==len(samples)-cube.sum()
    assert m['minimum']==len(samples)-counts.max()==len(samples)-counts[tuple(m['target'])]


def bounds(raw,f,rows):
    sets = [[] for _ in range(8)]
    for words in rows:
        for w,k in bank(words):
            sets[k].append(w)
    lp = []
    for r in load('known_solutions/fixtures.json'):
        if r['id'].startswith('LP1-') and r.get('eligible_language_training'):
            lp.extend(w for w,_ in bank([to_indices(r['plaintext_runes'])]))
    obs = 0
    sizes = Counter()
    for c,e in raw.values():
        for i in range(0,len(c)-3,4):
            sizes[flags(i,e)] += 1
            obs += any(x==y for x,y in zip(c[i:i+3],c[i+1:i+4]))
    assert obs==f['observed'] and sizes.total()==f['blocks']
    for i,groups in enumerate(([sum(sets,[])],[lp],sets)):
        r = f['results'][i]
        poly = np.array([1.])
        for k,(g,m) in enumerate(zip(groups,r['models'],strict=True)):
            minimum(g,m)
            n = sizes[k] if i==2 else sizes.total()
            if n:
                q = m['minimum']/len(g)
                term = [math.comb(n,j)*q**j*(1-q)**(n-j) for j in range(min(n,obs)+1)]
                poly = np.convolve(poly,term)[:obs+1]
        assert math.isclose(min(1.,3*sum(poly)),r['adjusted'],rel_tol=1e-10)
    return obs


def predictor(s,e,r,counts,base,lengths):
    j,key = r['start'],r['key']
    prior = [base]*len(s)
    for a,b in zip(e[:-2],e[1:-1]):
        for i in range(a,b):
            prior[i] = [(counts[b-a,i-a,x]+29*base[x])/(lengths[b-a]+29) for x in range(29)]
    for period,value in enumerate(r['curve'],3):
        # Forward pass from a flat measure on the initial phase, clamp at crib.
        mass = [1.]*period
        for i,c in enumerate(s):
            if i==j:
                mass = [mass[0]]+[0.]*(period-1)
            nxt = [0.]*period
            for u,weight in enumerate(mass):
                if u>=3:
                    nxt[u] += weight*prior[i][0]
                    nxt[(u+1)%period] += weight*(1-prior[i][0])
                else:
                    x = (c-key[u])%29
                    nxt[(u+int(x!=0))%period] += weight*(1. if j<=i<j+4 else 29*prior[i][x])
            mass = nxt
        if not sum(mass):
            assert value is None
        else:
            assert abs(math.log(sum(mass))-value)<1e-8
    assert max(x for x in r['curve'] if x is not None)==r['score']
    assert 1+sum(x>=r['score']-1e-8 for x in r['null'])==round(r['p']*2000)


def main():
    tick = time.perf_counter()
    runs = [r for r in map(json.loads,(ROOT/'experiment_log.jsonl').read_text(encoding='utf-8').splitlines())
            if r['status']=='completed' and r['experiment'][:4] in [f'E{i}' for i in range(123,129)]]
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
    train = load('experiments/fragment_benchmark_plan.json')['training_chapters']
    rows = [r['words'] for r in corpus() if r['chapter'] in train]
    words = [w for row in rows for w in row]
    counts = Counter((len(w),j,x) for w in words for j,x in enumerate(w))
    marginal = Counter(x for w in words for x in w)
    base = [(marginal[x]+1)/(marginal.total()+29) for x in range(29)]
    lengths = Counter(map(len,words))
    first = Counter(w[0] for w in words)
    trans = Counter((x,y) for w in words for x,y in zip(w,w[1:]))
    tot = Counter(x for x,y in trans.elements())
    models = defaultdict(Counter)
    for row in rows:
        for w in row:
            for i,(x,y) in enumerate(zip(w,w[1:])):
                models[0,len(w),i][y if not x else 29] += 1
                models[0][y if not x else 29] += 1
        for u,w in zip(row,row[1:]):
            models[1,len(u),len(w)][w[0] if not u[-1] else 29] += 1
            models[1][w[0] if not u[-1] else 29] += 1
    scores = [0.,0.]
    cribs = defaultdict(list)
    for pid,(s,ends) in raw.items():
        t = c['unknown']['pages'][str(pid)]
        p = to_indices(t['plaintext_runes'])
        j = 0
        parts = [0.,0.]
        assert len(p)==len(s)
        for i,x in enumerate(p):
            assert (x+t['key'][j])%29==s[i]
            j += int(x!=0)
            if i+1==t['split']:
                assert j==t['cursor']
            if i==0 or i in ends:
                prob = (first[x]+.5)/(len(words)+14.5)
            else:
                prob = (trans[p[i-1],x]+5*(marginal[x]+.5)/(marginal.total()+14.5))/(tot[p[i-1]]+5)
            parts[int(i>=t['split'])] += math.log(prob)
        assert j==t['end'] and abs(parts[0]-t['train'])<1e-8 and abs(parts[1]-t['test'])<1e-8
        assert t['p']==(1+sum(x>=t['test']-1e-8 for x in t['null']))/5000
        for a1,b1 in zip(ends[:-2],ends[1:-1]):
            u = ends[ends.index(b1)+1] if b1<ends[-2] else None
            if b1-a1==3 and (s[a1+1]-s[a1])%29==3:
                cribs['FOR'].append((pid,a1))
            if b1-a1==2 and u and (u-b1,(s[b1]-s[b1-1])%29) in ((1,24),(2,2)):
                cribs['OF A' if u-b1==1 else 'OF THE'].append((pid,a1))
            for i in range(a1,b1 if u else b1-1):
                diff = (s[i+1]-s[i])%29
                if diff:
                    kind = int(i+1==b1)
                    g = models[kind,b1-a1,u-b1 if kind else i-a1]
                    h = models[kind]
                    def weight(x):
                        return (g[x]+20*h[x]/h.total())/(g.total()+20)
                    scores[kind] += math.log(weight(29)+29*weight(diff))
    for k,v in cribs.items():
        assert v==[(r['page'],r['start']) for r in d['cases'][k]['hits']]
    for score,t in zip([sum(scores)]+scores,b['unknown']['tests']):
        assert abs(score-t['score'])<1e-8
        assert (1+sum(x>=score-1e-8 for x in t['null']))/10000==t['p']
    for pid,r in e['unknown'].items():
        predictor(*raw[int(pid)],r,counts,base,lengths)
    record = dict(anchors=anchors,delta=scores,inverses=len(raw),cribs={k:len(v) for k,v in cribs.items()},
                  phase_scores=120,repeat_blocks=bounds(raw,f,rows),minima=9,
                  verifier=sha('scripts/verify_phase38.py'),seconds=time.perf_counter()-tick)
    with (ROOT/'results/phase38_validation.json').open('x',encoding='utf-8') as fp:
        fp.write(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print({k:v for k,v in record.items() if k!='anchors'})


if __name__=='__main__':
    main()
