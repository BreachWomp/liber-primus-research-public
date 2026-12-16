"""Audit stored phase 41 runs against the original transcriptions."""
from collections import Counter
import json
import math
import time
from verify_terminated_benchmark import ROOT,load,sha,to_indices,corpus
from verify_affine_feedback_unknown import CombinedVerifier


def verify_pages(raw,b,train):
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
                offset = s[i-1] if i and rule['difference'] else 0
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
    return total_pages


def distribution(bank,n,max_size):
    counts = Counter(w for w in bank if len(w)==n)
    den = counts.total()
    # Coefficients in z (draws) and u (distinct types).
    dp = [[0.]*(max_size+1) for _ in range(max_size+1)]
    dp[0][0] = 1.
    for count in counts.values():
        for i in range(max_size,0,-1):
            for j in range(1,i+1):
                scale = (count/den)**j/math.factorial(j)
                for k in range(i-j+1):
                    dp[i][k+1] += dp[i-j][k]*scale
    return [[row[i-j]*math.factorial(i) for j in range(i+1)] for i,row in enumerate(dp)]


def lower(laws,cap):
    p = [1.]
    for law in laws:
        p = [sum(p[j]*law[i-j] for j in range(min(i+1,len(p))) if i-j<len(law))
             for i in range(min(cap+1,len(p)+len(law)-1))]
    return sum(p)


def words_check(raw,d,e,banks):
    words = {str(i):[tuple(s[j:k]) for j,k in zip(ends[:-2],ends[1:-1])] for i,(s,ends) in raw.items()}
    for n in (2,3):
        caps = []
        local = Counter()
        for mode in (False,True):
            all_sigs = Counter()
            for pid,block in words.items():
                counts = Counter(tuple((w[i]-mode*w[i-1])%29 for i in range(1,n)) for w in block if len(w)==n)
                all_sigs.update(counts)
                local[pid] = max(local[pid],max(counts.values(),default=0))
            caps.append(max(all_sigs.values()))
        assert caps+[local.total()]==d['unknown']['pooled'][str(n)]['bounds']
    for case in e['unknown']:
        m = case['depth']
        cap = 0
        for pid,block in words.items():
            for n,row in case['rows'][pid].items():
                items = [w for w in block if len(w)==int(n)]
                assert len(items)==row['size']
                for mode,label in enumerate(['raw','step']):
                    sig = {tuple((w[i]-mode*w[i-1])%29 for i in range(m,len(w))) for w in items}
                    assert len(items)-len(sig)==row[label]
                cap += max(row['raw'],row['step'])
        for bank,model in zip(banks,case['models']):
            laws = []
            for n in range(m+2,9):
                sizes = [row[str(n)]['size'] for row in case['rows'].values()]
                table = distribution(bank,n,max(sizes))
                laws.extend(table[i] for i in sizes)
            assert cap==model['pooled']['cap']
            assert math.isclose(lower(laws,cap),model['pooled']['lower'],rel_tol=1e-8)


def duplicate(s,n,t=1):
    return sum(v-1 for v in Counter((j%t,tuple(s[j:j+n])) for j in range(len(s)-n+1)).values())


def sliding(grams,width):
    counter = Counter(grams[:width])
    freq = Counter([width-len(counter)])
    for i in range(width,len(grams)):
        counter[grams[i]] += 1
        prev = grams[i-width]
        counter[prev] -= 1
        if not counter[prev]:
            del counter[prev]
        freq[width-len(counter)] += 1
    return {str(k):v for k,v in freq.items()}


def streams(raw,f,g,lp1,held):
    for case in f['tests']+g['tests']:
        n,t,m = case['length'],case.get('period',1),case.get('depth',1)
        if t==1:
            grams = [tuple(held[j:j+n]) for j in range(len(held)-n+1)]
            assert sum(duplicate(s,n) for s in lp1)==sum(case['lp1'].values())
        cap,laws = 0,[]
        for pid,(s,_) in raw.items():
            diffs = [(x-y)%29 for x,y in zip(s[1:],s)]
            row = case['rows'][str(pid)]
            assert duplicate(s[m:],n-m,t)==row['raw']
            assert duplicate(diffs[m-1:],n-m,t)==row['step']
            cap += max(row['raw'],row['step'])
            law = case['laws'][str(pid)]
            if t==1:
                assert sliding(grams,len(s)-n+1)==law
            denom = len(held)-len(s)+1
            assert sum(law.values())==denom
            laws.append([law.get(str(i),0)/denom for i in range(max(map(int,law))+1)])
        rec = case['cases']['pooled'] if t==1 else case['independent']
        assert cap==rec['cap'] and math.isclose(lower(laws,cap),rec['lower'],rel_tol=1e-9)
        if t>1:
            v = case['volume']
            assert sum(v['histogram'])==len(held)-sum(len(s) for s,_ in raw.values())+1
            assert sum(v['histogram'][:cap+1])==v['lower_count']


def main():
    tick = time.perf_counter()
    runs = [r for r in map(json.loads,(ROOT/'experiment_log.jsonl').read_text(encoding='utf-8').splitlines())
            if r['status']=='completed' and r['experiment'][:4] in [f'E{i}' for i in range(142,149)]]
    assert len(runs)==7
    for r in runs:
        assert sha(r['output'])==r['output_sha256']
        for path,h in r['input_dependencies'].items():
            assert sha(path)==h
    a,b,c,d,e,f,g = [load(r['output']) for r in runs]
    pages = [p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56]
    anchors = CombinedVerifier.source_anchors(type('Audit',(),{'counts':Counter()})())
    assert all(v['gate_passed'] and v['numeric']==pages[50] for v in (a,b,d,e,f,g))
    assert not c['gate_passed'] and all('unknown' not in k for k in c['sections'])
    audit = {r['page']:r['canonical']['segment_ends'] for r in load('results/E026-boundary-audit-314198a84563.json')['pages']}
    raw = {p['page']:(to_indices(p['runes']),audit[p['id']]) for p in pages if p['rune_count']}
    rows = corpus()
    chapters = load('experiments/fragment_benchmark_plan.json')['training_chapters']
    train = [tuple(w) for r in rows if r['chapter'] in chapters for w in r['words']]
    held = [tuple(w) for r in rows if r['chapter'] in ['X','XI','XII'] for w in r['words']]
    known = []
    lp1 = []
    for fixture in load('known_solutions/fixtures.json'):
        if fixture.get('eligible_language_training') and fixture['id'].startswith('LP1-'):
            v = to_indices(fixture['plaintext_runes'])
            for pid in fixture['page_ids']:
                ends = audit[pid]
                lp1.append(v[:ends[-1]])
                known.extend(tuple(v[j:k]) for j,k in zip(ends[:-2],ends[1:-1]))
                v = v[ends[-1]:]
    words_check(raw,d,e,[train,known])
    streams(raw,f,g,lp1,[x for w in held for x in w])
    rec = dict(anchors=anchors,page_inverses=verify_pages(raw,b,train),
               word_models=6,stream_cases=len(f['tests'])+len(g['tests']),
               seconds=time.perf_counter()-tick,verifier=sha('scripts/verify_phase41.py'))
    with (ROOT/'results/phase41_validation.json').open('x',encoding='utf-8') as fp:
        fp.write(json.dumps(rec,ensure_ascii=False,indent=2)+'\n')
    print({k:v for k,v in rec.items() if k!='anchors'})


if __name__=='__main__':
    main()
