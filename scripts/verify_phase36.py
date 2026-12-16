"""Independent recounts from page layouts, exact integer probability and scalar inverses."""
from collections import defaultdict, Counter
from itertools import combinations
import json
import math
import time
import numpy as np
from verify_terminated_benchmark import ROOT,load,sha,to_indices,corpus
from verify_affine_feedback_unknown import CombinedVerifier


def exact_law(bank,limit):
    # Insert 0, 1 or 2 copies into existing ordered strings of categorical draws.
    dp = [[0,0,0] for _ in range(limit+1)]
    dp[0][0] = 1
    for v in Counter(bank).values():
        before = dp
        dp = [row[:] for row in before]
        for j in range(1,len(dp)):
            for k in range(3):
                dp[j][k] += j*v*before[j-1][k]
                if k and j>=2:
                    dp[j][k] += math.comb(j,2)*v*v*before[j-2][k-1]
    return dp


def check_capacity(f,g,raw,train,known):
    lookups = []
    for words in (train,known):
        lookup = {}
        for length in range(2,9):
            bank = [w for w in words if len(w)==length]
            limit = max(sum(len(v)==length for _,_,v in words2) for words2 in raw.values())
            lookup[length] = (len(bank),exact_law(bank,limit))
        lookups.append(lookup)
    total = 0
    for case,other in zip(f['unknown'],g['unknown']['profile'],strict=True):
        clock,period = case['clock'],case['period']
        buckets = defaultdict(Counter)
        for page,records in raw.items():
            for j,pos,w in records:
                if 2<=len(w)<=8:
                    buckets[page,len(w),(pos if clock=='rune' else j)%period][w] += 1
        obs = sum(math.comb(x,2) for c in buckets.values() for x in c.values())
        assert obs==case['observed']==other['pairs']
        for length in (2,3):
            cap = [sum(sum(y for _,y in c.most_common(k)) for (_,l,_),c in buckets.items()
                       if l==length) for k in (1,5)]
            assert cap==other['capacity'][length-2]
        sizes = Counter((l,c.total()) for (_,l,_),c in buckets.items() if c.total()>=2)
        assert sorted([l,n,k] for (l,n),k in sizes.items())==case['buckets']
        for model,ref in zip(lookups,case['laws']):
            z = [1,0,0]
            denominator = 1
            for (l,n),mult in sizes.items():
                weight,law = model[l]
                a,b,c = law[n]
                denominator *= weight**(n*mult)
                for _ in range(mult):
                    x,y,u = z
                    z = [a*x,a*y+b*x,a*u+b*y+c*x]
            p = sum(z[:obs+1])/denominator
            assert math.isclose(p,ref['tail_bound'],rel_tol=1e-10)
            assert math.isclose(min(1.,p*256),ref['adjusted_bound'],rel_tol=1e-10)
            total += 1
    return total


def check_boundaries(result,conditional,layouts):
    rng = np.random.default_rng(3603111)
    draws = np.zeros(5000,dtype=int)
    dist = np.ones(1)
    for pid,(s,ends) in layouts.items():
        starts = [0]+ends[:-1]
        strata = defaultdict(list)
        for j in range(1,len(ends)-1):
            strata[ends[j]-starts[j]].append(j)
        idx = np.tile(np.arange(len(ends)),(5000,1))
        for members in strata.values():
            if len(members)>1:
                idx[1:,members] = rng.permuted(np.tile(members,(4999,1)),axis=1)
        first = np.array([s[j] for j in starts])
        last = np.array([s[j-1] for j in ends])
        for j in range(1,len(ends)):
            draws += (first[idx[:,j]]==last[idx[:,j-1]])
        n,m,k = len(s)-1,len(ends)-1,sum(x==y for x,y in zip(s,s[1:]))
        factor = [math.comb(k,h)*math.comb(n-k,m-h)/math.comb(n,m)
                  for h in range(min(m,k)+1)]
        dist = np.convolve(dist,factor)
    target = result['tests'][0]['deficit']
    assert np.array_equal(-draws,[target['observed']]+target['null'])
    observed = int(draws[0])
    tail = min(1.,2*min(sum(dist[:observed+1]),sum(dist[observed:])))
    assert math.isclose(tail,conditional['groups']['pooled']['p'],rel_tol=1e-11)
    return observed


def replay_transfer(t,models,raw):
    rule = t['rule']
    r = rule['reverse']
    start,lp = models[r]
    k = rule['key']
    transfer = t['transfer']
    gen = np.random.default_rng(transfer['seed'])
    n = len(transfer['null'])
    total = np.zeros(n+1)
    for rec in t['records']:
        assert raw[rec['page']]==(rec['cipher'],rec['ends'])
        if rec['training']:
            continue
        v,ends = rec['cipher'],rec['ends']
        cuts = {len(v)-j for j in ends} if r else {0,*ends[:-1]}
        v = v[::-1] if r else v
        diffs = [(x-y)%29 for x,y in zip(v,[0]+v)]
        matrix = np.tile(diffs,(n+1,1))
        for is_cut in (True,False):
            pick = [j for j,x in enumerate(diffs) if j and x and (j in cuts)==is_cut]
            matrix[1:,pick] = gen.permuted(matrix[1:,pick],axis=1)
        for j in range(len(v)):
            z = (rule['h'] if j in cuts else rule['a']*prev+rule['b'])
            x = (z+matrix[:,j]*k[j%len(k)])%29
            if j not in cuts and diffs[j]:
                total += lp[prev,x]
            prev = x
    assert np.allclose(total,[transfer['observed']]+transfer['null'],atol=1e-7,rtol=0)


def verify_state(e,train,raw):
    models = []
    for reverse in (False,True):
        bigrams = Counter()
        starts = Counter()
        for w in train:
            w = w[::-1] if reverse else w
            bigrams.update(zip(w,w[1:]))
            starts[w[0]] += 1
        m = np.array([[bigrams[x,y]+.5 for y in range(29)] for x in range(29)])
        v = np.array([starts[x]+.5 for x in range(29)])
        models.append((np.log(v/v.sum()),np.log(m/m.sum(axis=1,keepdims=True))))
    count = 0
    for t in e['controls']+e['unknown']:
        r = t['rule']
        start,lp = models[r['reverse']]
        key = r['key']
        scores = [0.,0.]
        for row in t['records']:
            c,p,ends = row['cipher'],row['plain'],row['ends']
            seq = [p[j:k] for j,k in zip([0]+ends,ends)]
            if r['reverse']:
                seq = [w[::-1] for w in reversed(seq)]
            got = []
            at = 0
            test = int(not row['training'])
            for word in seq:
                for j,x in enumerate(word):
                    base = r['h'] if not j else r['a']*word[j-1]+r['b']
                    d = (x-base)*pow(key[at%len(key)],-1,29)%29
                    got.append(((got[-1] if got else 0)+d)%29)
                    if not test or (j and d):
                        scores[test] += start[x] if not j else lp[word[j-1],x]
                    at += 1
            assert got==(c[::-1] if r['reverse'] else c)
            count += 1
        assert np.allclose(scores,[t['train_score'],t['transfer']['observed']],atol=1e-7,rtol=0)
        if 'injected' not in t:
            replay_transfer(t,models,raw)
    return count


def main():
    tick = time.perf_counter()
    runs = [r for r in map(json.loads,(ROOT/'experiment_log.jsonl').read_text(encoding='utf-8').splitlines())
            if r['status']=='completed' and r['experiment'][:4] in [f'E{i}' for i in range(111,118)]]
    assert len(runs)==7
    for r in runs:
        assert sha(r['output'])==r['output_sha256']
        for path,h in r['input_dependencies'].items():
            assert sha(path)==h
    a,b,c,d,e,f,g = [load(r['output']) for r in runs]
    assert not a['gate_passed'] and 'unknown' not in a
    pages = [p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56]
    anchors = CombinedVerifier.source_anchors(type('Audit',(),{'counts':Counter()})())
    assert all(v['gate_passed'] and v['numeric']==pages[50] for v in (b,c,d,e,f,g))
    audit = {r['page']:r['canonical']['segment_ends'] for r in load('results/E026-boundary-audit-314198a84563.json')['pages']}
    raw = {p['id']:(to_indices(p['runes']),audit[p['id']]) for p in pages if p['rune_count']}
    interior = {}
    totals = [0,0,0]
    for pid,(s,ends) in raw.items():
        items = [(j,ends[j-1],tuple(s[ends[j-1]:ends[j]])) for j in range(1,len(ends)-1)]
        interior[pid] = items
        for l in range(2,9):
            matches = [[],[],[]]
            for (_,i,u),(_,j,v) in combinations([r for r in items if len(r[-1])==l],2):
                delta = [(x-y)%29 for x,y in zip(u,v)]
                if u==v:
                    matches[0].append((i,j))
                if l>=3 and len(set(delta))==1:
                    matches[1].append((i,j))
                if l>=4 and any(all((m*(x-u[0])-y+v[0])%29==0 for x,y in zip(u,v)) for m in range(1,29)):
                    matches[2].append((i,j))
            record = d['pages'][pid].get(str(l),{})
            for j,name in enumerate(('exact','delta','affine')):
                pairs = [p for block in record.get(name+'_matches',[]) for p in combinations(block,2)]
                assert sorted(matches[j])==sorted(pairs)
                totals[j] += len(pairs)
    train = [tuple(w) for r in corpus() if r['chapter'] in load('experiments/fragment_benchmark_plan.json')['training_chapters'] for w in r['words']]
    known = []
    for fixture in load('known_solutions/fixtures.json'):
        if fixture.get('eligible_language_training') and fixture['id'].startswith('LP1-'):
            v = to_indices(fixture['plaintext_runes'])
            for pid in fixture['page_ids']:
                ends = audit[pid]
                known.extend(tuple(v[j:k]) for j,k in zip(ends[:-2],ends[1:-1]))
                v = v[ends[-1]:]
            assert not v
    for t in b['unknown']['tests']:
        for k in ('deficit','ratio'):
            res = t[k]
            assert res['exceedances']==sum(x>=res['observed']-1e-8 for x in res['null'])
    for case in d['unknown']:
        for t in case['tests']:
            assert sum(n for k,n in t['histogram'].items() if int(k)<=t['observed'])==t['lower']
    record = dict(anchors=anchors,cut_repeats=check_boundaries(b['unknown'],c['unknown'][0],raw),
                  cut_draws=4999,collisions=totals,phase_laws=check_capacity(f,g,interior,train,known),
                  state_records=verify_state(e,train,raw),state_draws=5997,
                  verifier=sha('scripts/verify_phase36.py'),seconds=time.perf_counter()-tick)
    payload = json.dumps(record,ensure_ascii=False,indent=2)
    with (ROOT/'results/phase36_validation.json').open('x',encoding='utf-8') as fp:
        fp.write(payload+'\n')
    print({k:v for k,v in record.items() if k!='anchors'})


if __name__=='__main__':
    main()
