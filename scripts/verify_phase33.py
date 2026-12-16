"""Independent recounts from source. Shares GP conventions, corpora and RNG."""
from collections import Counter
import json
import math
import time
import numpy as np
from verify_terminated_benchmark import ROOT,load,sha,to_indices,corpus
from verify_affine_feedback_unknown import CombinedVerifier
from liberprimus.boundaries import parse_layout


def direct_matrix(texts):
    matrix = np.zeros((29,29),dtype=np.int64)
    for seq in texts:
        for x,y in zip(seq,seq[1:]):
            matrix[x,y] += 1
    return matrix


def features(m):
    return [list(m.diagonal()),[m[x,y] for x in range(29) for y in range(29) if x!=y],
            [sum(m[x,(x+i)%29] for x in range(29)) for i in range(1,29)]]


def check_graph(a,b,data):
    rules = [(i,j) for i in range(1,29) for j in range(29) if (i,j)!=(1,0)]
    def scores(m):
        n = int(m.sum()-m.trace())
        counts = [sum(int(m[x,(i*x+j)%29]) for x in range(29) if x!=(i*x+j)%29)
                  for i,j in rules]
        return counts,[812*c-n*(28+(i==1)) for c,(i,j) in zip(counts,rules)]
    def dots(ms):
        return [int(np.dot(f,g)) for f,g in zip(*map(features,ms))]
    def sample(rows,seed):
        gen = np.random.default_rng(seed)
        prior = [direct_matrix([s]) for s in rows]
        for j in range(0,9999,64):
            p = gen.permuted(np.tile(np.arange(29),(min(64,9999-j),len(rows),1)),axis=2)
            for k in (0,4999,9998):
                if j<=k<j+len(p):
                    m = np.zeros((29,29),dtype=np.int64)
                    for source,labels in zip(prior,p[k-j]):
                        inv = np.argsort(labels)
                        m[np.ix_(inv,inv)] += source
                    yield k,m
    mats = []
    samples = []
    for split,name in enumerate(('discovery','transfer')):
        rows = [seq for n,seq in data.items() if n%2==split]
        m = direct_matrix(rows)
        mats.append(m)
        assert m.tolist()==b['matrices'][split]
        info = a[name]
        counts,r = scores(m)
        if split==0:
            assert counts==info['all_hits']
            idx = max(range(811),key=lambda j:abs(r[j]))
            sign = 1 if r[idx]>=0 else -1
        assert rules[idx]==(info['a'],info['b']) and sign==info['sign']
        assert r[idx]*sign==info['observed']
        for k,m2 in sample(rows,3303092+split):
            v = scores(m2)[1]
            assert (max(map(abs,v)) if not split else sign*v[idx])==info['null'][k]
        samples.append(dict(sample(rows,3305093+split)))
    keys = ('same','ordered','step')
    assert dots(mats)==[b[key]['score'] for key in keys]
    for k in (0,4999,9998):
        assert dots([s[k] for s in samples])==[b[key]['null'][k] for key in keys]


def minimum(bank):
    # Contract the complementary (all three targets missed) indicator tensor.
    v = np.array(bank,dtype=np.int64)
    x,y,z = (np.diff(v,axis=1)%29).T
    tensor = np.bincount(x*841+29*y+z,minlength=29**3).reshape((29,)*3)
    avoid = 1-np.eye(29,dtype=np.int64)
    miss = np.einsum('ijk,ia,jb,kc->abc',tensor,avoid,avoid,avoid,optimize=True)
    arg = int(miss.argmax())
    return [len(bank)-int(miss.max()),len(bank),[arg//841,(arg//29)%29,arg%29]]


def cdf(q,k):
    # Generating function product via balanced polynomial multiplication.
    polys = [np.array([1-p,p]) for p in q]
    while len(polys)>1:
        polys = [np.convolve(x,y)[:k+1] for x,y in zip(polys[::2],polys[1::2])] + (
            polys[-1:] if len(polys)%2 else [])
    return float(sum(polys[0][:k+1]))


def verify_bounds(c,d,rows,data,pages):
    banks = [[] for _ in range(8)]
    def mask(end,start):
        return int(''.join('1' if start+j in end else '0' for j in (3,2,1)),2)
    for r in rows:
        seq = []
        end = set()
        for word in r['words']:
            seq += list(word)
            end.add(len(seq))
        for i in range(len(seq)-3):
            banks[mask(end,i)].append(seq[i:i+4])
    fixtures = [to_indices(f['plaintext_runes']) for f in load('known_solutions/fixtures.json')
                if f['id'].startswith('LP1-') and f.get('eligible_language_training')]
    lp = [s[j:j+4] for s in fixtures for j in range(len(s)-3)]
    groups = {'pooled':[p['id'] for p in pages]}
    groups.update({s['id']:s['page_ids'] for s in load('experiments/section_plan.json')['sections']})
    q = []
    checks = {}
    for p,masks in zip(pages,d['masks'],strict=True):
        seq = data.get(p['page'],[])
        end = set(parse_layout(p['text_with_layout'])['segment_ends'])
        starts = list(range(0,len(seq)-3,4))
        assert [mask(end,i) for i in starts]==masks
        q.extend(d['models'][j][0]/d['models'][j][1] for j in masks)
        hits = [i for i in starts if any(seq[j]==seq[j+1] for j in range(i,i+3))]
        assert c['by_page'][p['id']]['hit_starts']==hits
        checks[p['id']] = (len(starts),len(hits))
    for name,bank in [('Emerson',sum(banks,[])),('LP1',lp)]:
        m = c['models'][name]
        assert minimum(bank)==[m['minimum'],m['windows'],m['target']]
        for g,ids in groups.items():
            n,k = map(sum,zip(*(checks[key] for key in ids)))
            row = c['unknown'][name][g]
            assert n==row['blocks'] and k==row['observed']
            assert math.isclose(cdf([m['q']]*n,k),row['probability_bound'],rel_tol=1e-10)
    assert [minimum(bank) if bank else None for bank in banks]==d['models']
    k = sum(x[1] for x in checks.values())
    assert k==d['unknown']['observed'] and math.isclose(cdf(q,k),d['unknown']['tail'],rel_tol=1e-10)
    for key,s in d['unknown']['sensitivity'].items():
        chunks = [[d['models'][j][0]/d['models'][j][1] for j in page] for page in d['masks']]
        if key=='whole':
            chunks = [q]
        width = int(key) if key.isdigit() else len(q)
        parts = [v[j:j+width] for v in chunks for j in range(0,len(v),width)]
        t = s['t']
        value = math.exp(k*t)*math.prod(1+(math.exp(-t*len(v))-1)*sum(v)/len(v) for v in parts)
        assert math.isclose(value,s['bound'],rel_tol=1e-10)
    return k


def check_step(e,rows,data,deadline):
    bigrams = Counter()
    for r in rows:
        seq = [v for w in r['words'] for v in w]
        bigrams.update(zip(seq,seq[1:]))
    probs = [[bigrams[i,j]+.5 for j in range(29)] for i in range(29)]
    logp = [[math.log(v/sum(row)) for v in row] for row in probs]
    primes = [n for n in range(2,9000) if all(n%k for k in range(2,math.isqrt(n)+1))]
    def decode(seq,rule):
        marker,sign,kind,skip,b = rule
        alphabet = list(range(29))
        alphabet.remove(marker)
        out = []
        cursor = 0
        for u,v in zip([0]+seq,seq):
            delta = (v-u)%29
            key = sign*(cursor if kind=='linear' else primes[cursor]-1)+b
            x = marker if not delta else alphabet[(delta+key-1)%28]
            reverse = 0 if x==marker else 1+(alphabet.index(x)-key)%28
            assert (u+reverse)%29==v
            out.append(x)
            cursor += int(bool(delta) or not skip)
        return out
    def score(p):
        return sum(logp[x][y] for x,y in zip(p,p[1:]))
    for trial in e['controls']+[e['unknown']]:
        for row in trial['records']:
            assert decode(row['inverse'],trial['rule'])==row['plain']
    u = e['unknown']
    assert [r['inverse'] for r in u['records']]==list(data.values())
    rules = [(m,s,k,h,i) for m in (21,27,28) for s in (-1,1) for k in ('linear','prime')
             for h in (False,True) for i in range(28)]
    scores = []
    for rule in rules:
        if time.perf_counter()>deadline:
            raise TimeoutError('Verifier')
        scores.append(sum(score(decode(v,rule)) for n,v in data.items() if n%2==0))
    assert np.allclose(scores,u['scores'],atol=1e-7,rtol=0)
    assert list(rules[np.argmax(scores)])==u['rule']
    assert abs(sum(score(decode(v,u['rule'])) for n,v in data.items() if n%2)-
               u['transfer']['observed'])<1e-7


def main():
    tick = time.perf_counter()
    anchors = CombinedVerifier.source_anchors(type('Audit',(),{'counts':Counter()})())
    pages = [p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56]
    data = {p['page']:to_indices(p['runes']) for p in pages if p['runes']}
    events = [json.loads(s) for s in (ROOT/'experiment_log.jsonl').read_text(encoding='utf-8').splitlines()]
    entries = []
    for num in range(92,97):
        matches = [r for r in events if r['experiment'].startswith(f'E{num:03}-') and r['status']=='completed']
        event, = matches
        for path,h in event['input_dependencies'].items():
            assert sha(path)==h
        assert sha(event['output'])==event['output_sha256']
        entries.append(dict(id=event['experiment'],output=event['output'],sha=event['output_sha256']))
    a,b,c,d,e = [load(r['output']) for r in entries]
    assert all(r['numeric']==pages[50] and r['gate_passed'] for r in (a,b,c,d,e))
    for r in (a,b,e):
        for case in r['controls']+[r['unknown']]:
            for key,v in case.items():
                if isinstance(v,dict) and 'null' in v:
                    k = sum(x>=v.get('observed',v.get('score'))-(1e-7 if r is e else 0) for x in v['null'])
                    assert k==v['exceedances'] and v['p']==(k+1)/(len(v['null'])+1)
    check_graph(a['unknown'],b['unknown'],data)
    rows = [r for r in corpus() if r['chapter'] in load('experiments/fragment_benchmark_plan.json')['training_chapters']]
    hits = verify_bounds(c,d,rows,data,pages)
    check_step(e,rows,data,tick+115)
    record = dict(entries=entries,anchors=anchors,graph_draws_per_partition=[0,4999,9998],
                  minima_checked=9,group_tails_checked=22,hit_blocks=hits,step_recipes_checked=672,
                  step_roundtrip_pages=4*55,verifier=sha('scripts/verify_phase33.py'),seconds=time.perf_counter()-tick)
    with (ROOT/'results/phase33_validation.json').open('x',encoding='utf-8') as f:
        json.dump(record,f,indent=2,ensure_ascii=False)
        f.write('\n')
    print({k:v for k,v in record.items() if k not in ('entries','anchors')})


if __name__=='__main__':
    main()
