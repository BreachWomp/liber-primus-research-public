"""Independent arithmetic, source, mask and forced-prediction checks for E118-E122."""
from collections import Counter
from itertools import combinations, cycle, islice
import json
import math
import time
from verify_terminated_benchmark import ROOT,load,sha,to_indices,corpus
from verify_affine_feedback_unknown import CombinedVerifier


def controls(records):
    fixtures = {f['id']:f for f in load('known_solutions/fixtures.json')}
    primes = [i for i in range(2,500) if all(i%d for d in range(2,math.isqrt(i)+1))]
    total = 0
    for r in records:
        f = fixtures[r['id']]
        s = to_indices(f['ciphertext_runes'])
        p = to_indices(f['plaintext_runes'])
        key = list(islice(cycle(f['key_indices']),len(p))) or [i-1 for i in primes]
        # Enumerate only branches surviving each exact equality check.
        states = [()]
        for i,(x,y) in enumerate(zip(p,s,strict=True)):
            take = [m for m in states if (x+key[i-len(m)])%29==y]
            states = take+([m+(i,) for m in states] if x==y==0 else [])
        assert states==[tuple(r['positions'])]==[tuple(i for i,x in enumerate(p) if not x)]
        assert r['paths']=={str(len(p)-len(states[0])):[1,list(states[0])]}
        total += len(states[0])
    return total


def double(c,e,bank,cases):
    global_counts = Counter(x for w in bank for x in w)
    weights = Counter((len(w),j,x) for w in bank for j,x in enumerate(w))
    sizes = Counter(map(len,bank))
    logs = {}
    for a,b in zip(e[:-2],e[1:-1]):
        for i in range(a,b):
            for x in range(29):
                mu = (global_counts[x]+1)/(global_counts.total()+29)
                logs[i,x] = math.log(29*(weights[b-a,i-a,x]+29*mu)/(sizes[b-a]+29))
    rest = [i for i,x in enumerate(c) if x==0 and i not in (27,35)]
    assert len(rest)==9
    count = 0
    for t in cases:
        p = t['period']
        strict = feasible = 0
        high = -math.inf
        for bits in range(512):
            skip = {27,35}|{i for j,i in enumerate(rest) if bits>>j&1}
            active = [j for j in range(len(c)) if j not in skip]
            u,v = (active.index(i)%p for i in (26,34))
            assert (v-u)%p==7%p
            if u==v:
                continue
            key = {u:(c[26]-3)%29,v:(c[34]-3)%29}
            assert key[u]==14 and key[v]==22
            feasible += 1
            buckets = [set() for _ in range(p)]
            preds = []
            for j,i in enumerate(active):
                r = j%p
                buckets[r].add(c[i])
                if r in key and c[i] and e[0]<=i<e[-2] and i not in (26,34):
                    preds.append([i,(c[i]-key[r])%29])
            strict += all(key[r] not in values if r in key else len(values)<29
                          for r,values in enumerate(buckets))
            score = math.fsum(logs[i,x] for i,x in preds)
            high = max(score,high)
            if set(t['mask'])==skip:
                assert t['predictions']==preds and abs(t['score']-score)<1e-8
                count += 1
        assert (feasible,strict)==(t['feasible'],t['strict'])
        if feasible:
            assert abs(high-t['score'])<1e-8
            assert sum(x>=high-1e-8 for x in t['null'])==t['exceed']
            assert (t['exceed']+1)/2000==t['p']
    assert count==30
    return count*512


def main():
    tick = time.perf_counter()
    runs = [r for r in map(json.loads,(ROOT/'experiment_log.jsonl').read_text(encoding='utf-8').splitlines())
            if r['status']=='completed' and r['experiment'][:4] in [f'E{i}' for i in range(118,123)]]
    assert len(runs)==5
    for r in runs:
        assert sha(r['output'])==r['output_sha256']
        for path,h in r['input_dependencies'].items():
            assert sha(path)==h
    a,b,c,d,f = [load(r['output']) for r in runs]
    pages = [p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56]
    anchors = CombinedVerifier.source_anchors(type('Audit',(),{'counts':Counter()})())
    assert all(v['gate_passed'] and v['numeric']==pages[50] for v in (a,b,c,d,f))
    audit = {r['page']:r['canonical']['segment_ends'] for r in load('results/E026-boundary-audit-314198a84563.json')['pages']}
    raw = {p['page']:(to_indices(p['runes']),audit[p['id']]) for p in pages if p['rune_count']}
    hits = [[] for _ in range(29)]
    matches = []
    gaps = Counter()
    same = Counter()
    for pid,(s,e) in raw.items():
        items = [(i,s[i:j]) for i,j in zip(e[:-2],e[1:-1])]
        for i,w in items:
            if len(w)==2:
                hits[w[-1]].append([pid,i])
        matches.extend(j-i for (i,u),(j,v) in combinations(items,2) if 2<=len(u)<=8 and u==v)
        for i,x in enumerate(s):
            if x:
                for j in range(i+1,len(s)):
                    if s[j]==0:
                        break
                    gaps[j-i] += 1
                    same[j-i] += int(s[j]==x)
    for t in f['unknown']['pooled']:
        for field,counts in [('opportunities',gaps),('observed',same)]:
            assert t[field]==sum(v for k,v in counts.items() if k%t['period']==0)
    for t in f['unknown']['peaks']:
        assert t['adjusted']==(1+sum(x>=t['z']-1e-8 for x in f['unknown']['null']))/5000
    for model in b['models']:
        for t in model['tests']:
            assert t['observed']==sum(x%t['period']==0 for x in matches)
            assert sum(n for k,n in t['histogram'])==19999
            assert t['low']==sum(n for k,n in t['histogram'] if k<=t['observed'])
            assert t['adjusted']==min(1.,128*((t['low']+1)/20000))
    train = [tuple(w) for r in corpus() if r['chapter'] in load('experiments/fragment_benchmark_plan.json')['training_chapters'] for w in r['words']]
    known = []
    for fixture in load('known_solutions/fixtures.json'):
        if fixture.get('eligible_language_training') and fixture['id'].startswith('LP1-'):
            v = to_indices(fixture['plaintext_runes'])
            for pid in fixture['page_ids']:
                ends = audit[pid]
                known.extend(tuple(v[j:k]) for j,k in zip(ends[:-2],ends[1:-1]))
                v = v[ends[-1]:]
    for m,bank in zip(c['models'],[train,known]):
        assert hits==m['locations']
        rate = bank.count((3,0))/sum(len(w)==2 for w in bank)
        n = sum(map(len,hits))
        for loc,adj in zip(hits,m['adjusted']):
            term = acc = (1-rate)**n
            for k in range(len(loc)):
                term *= (n-k)/(k+1)*rate/(1-rate)
                acc += term
            assert math.isclose(min(1,58*acc),adj)
    record = dict(anchors=anchors,known_skips=controls(a['known']),histograms=128,
                  of_slots=hits[0],feasible_masks=double(*raw[27],train,d['cases']),
                  pooled_periods=63,verifier=sha('scripts/verify_phase37.py'),seconds=time.perf_counter()-tick)
    with (ROOT/'results/phase37_validation.json').open('x',encoding='utf-8') as fp:
        fp.write(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print({k:v for k,v in record.items() if k!='anchors'})


if __name__=='__main__':
    main()
