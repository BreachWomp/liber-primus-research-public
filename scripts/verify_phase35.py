"""Source-anchored independent recount and scalar inverse checks for phase 35."""
from collections import Counter,defaultdict
import math
import json
import time
import numpy as np
from verify_terminated_benchmark import ROOT,load,sha,to_indices,corpus
from verify_affine_feedback_unknown import CombinedVerifier


def bank_tables(rows):
    # For each type and slope a, each edge supplies one and only one b.
    vocab = Counter(tuple(w) for r in rows for w in r['words'] if 2<=len(w)<=14)
    totals = Counter()
    freq = defaultdict(Counter)
    weights = defaultdict(Counter)
    for word,num in vocab.items():
        n = len(word)
        totals[n] += num
        for a in range(1,29):
            bins = {}
            for j,(x,y) in enumerate(zip(word,word[1:])):
                b = (y-a*x)%29
                bins[b] = bins.get(b,0)+(1<<j)
            for b,m in bins.items():
                k = (a-1)*29+b
                freq[n,m][k] += num
                weights[n][k] += num
    logs = {}
    def get(n,m):
        if (n,m) not in logs:
            c = freq[n,m] if m else {j:totals[n]-v for j,v in weights[n].items()}
            hits = m.bit_count()
            pseudo = 20*28**(n-1-hits)/29**(n-1)
            logs[n,m] = np.log([(c.get(i,0 if m else totals[n])+pseudo)/(totals[n]+20) for i in range(812)])
        return logs[n,m]
    return get


def check_words(b,c,pages,rows,deadline):
    get = bank_tables(rows)
    groups = load('experiments/section_plan.json')['sections']
    ends = {r['page']:r['canonical']['segment_ends'] for r in
            load('results/E026-boundary-audit-314198a84563.json')['pages']}
    rng = np.random.default_rng(3503107)
    observed = {}
    changes = []
    for p in pages:
        pid = p['id']
        spans = ends[pid]
        edges = []
        sites = []
        score = np.zeros(812)
        for start,end in zip(spans[:-2],spans[1:-1]):
            n = end-start
            if not 2<=n<=14:
                continue
            mask = 0
            for j in range(start,end-1):
                if p['runes'][j]==p['runes'][j+1]:
                    mask |= 1<<(j-start)
                    sites.append(len(edges))
                edges.append((start,n,1<<(j-start)))
            score += get(n,mask)
        observed[pid] = len(edges),len(sites),score
        if not sites:
            continue
        idx = rng.integers(0,len(edges),size=(4999,len(sites)))
        for _ in range(100):
            bad = np.array([len(set(row))!=len(sites) for row in idx])
            if not bad.any():
                break
            idx[bad] = rng.integers(0,len(edges),size=(int(bad.sum()),len(sites)))
        assert not bad.any()
        changes.append((pid,edges,sites,idx))
    reference = []
    for j,g in enumerate(b['unknown']['groups']):
        subset = list(observed) if not j else groups[j-1]['page_ids']
        size = sum(observed[k][0] for k in subset)
        hits = sum(observed[k][1] for k in subset)
        ratio = (math.comb(2*hits,hits)*math.comb(2*(size-hits),size-hits))
        # Beta(1/2,1/2) integral per binary string.
        base = math.log(ratio)-size*math.log(4)-math.log(math.comb(size,hits))
        values = sum(observed[k][2] for k in subset)-base
        assert np.allclose(values,g['scores'],atol=1e-7,rtol=0)
        if j:
            reference.append(values)
    def adjust(batch,j,edges,indices,sign):
        words = {}
        for edge in indices:
            start,n,bit = edges[edge]
            words[start,n] = words.get((start,n),0)|bit
        for (_,n),m in words.items():
            batch[j] += sign*(get(n,m)-get(n,0))
    ref = np.array(reference)
    peaks = []
    for start in range(0,4999,64):
        if time.perf_counter()>deadline:
            raise TimeoutError('Word verifier')
        length = min(64,4999-start)
        batch = np.tile(ref,(length,1,1))
        for pid,edges,sites,idx in changes:
            delta = np.zeros((length,812))
            adjust(delta,0,edges,sites,-1)
            delta[:] = delta[0].copy()
            for j,selection in enumerate(idx[start:start+length]):
                adjust(delta,j,edges,selection,1)
            for j,g in enumerate(groups):
                if pid in g['page_ids']:
                    batch[:,j] += delta
        peaks.extend(batch.max(axis=(1,2)))
    assert np.allclose(peaks,c['unknown']['maxima']['null'],atol=1e-7,rtol=0)
    return int(sum(x>=ref.max()-1e-8 for x in peaks))


def check_record(r,rule,lp,rank):
    plain,c = r['plain'],r['cipher']
    p = plain[::-1] if rule['reverse'] else plain
    got = [p[0]]
    j = 0
    key = rule['key']
    for x,y in zip(p,p[1:]):
        z = (x*rule['a']+rule['b'])%29
        k = key[j%len(key)]
        if z==y:
            delta = 0
        elif rank:
            symbols = list(range(29))
            if rule['swap']:
                symbols[z],symbols[-1] = symbols[-1],symbols[z]
                symbols.pop()
            else:
                symbols.remove(z)
            delta = 1+((symbols.index(y)-k)*pow(rule['m'],-1,28))%28
        else:
            delta = ((y-z)*pow(k,-1,29))%29
        got.append((got[-1]+delta)%29)
        if delta or not rule['skip']:
            j += 1
    assert got==(c[::-1] if rule['reverse'] else c)
    score = math.fsum(lp[x,y] for x,y,u,v in zip(plain,plain[1:],c,c[1:]) if u!=v)
    assert abs(score-r['score'])<1e-7


def replay(t,lp,rank):
    r = t['rule']
    key = r['key']
    ref = t['transfer']
    gen = np.random.default_rng(ref['seed'])
    size = len(ref['null'])
    total = np.zeros(size)
    for rec in t['records']:
        if rec['training']:
            continue
        c = rec['cipher']
        d = [(v-u)%29 for u,v in zip(c,c[1:])]
        values = [x for x in d if x]
        data = gen.permuted(np.tile(values,(size,1)),axis=1).T
        if r['reverse']:
            d.reverse()
            data = 29-data[::-1]
        prev = np.full(size,c[-1 if r['reverse'] else 0])
        pos = 0
        for i,symbol in enumerate(d):
            target = (r['a']*prev+r['b'])%29
            if not symbol:
                prev = target
                continue
            x = data[pos]
            k = key[(pos if r['skip'] else i)%len(key)]
            pos += 1
            if rank:
                unit = (r['m']*(x-1)+k)%28
                out = np.where(unit==target,28,unit) if r['swap'] else unit+(unit>=target)
            else:
                out = (target+x*k)%29
            total += lp[out,prev] if r['reverse'] else lp[prev,out]
            prev = out
    assert np.allclose(total,ref['null'],atol=1e-7,rtol=0)


def main():
    tick = time.perf_counter()
    runs = [r for r in map(json.loads,(ROOT/'experiment_log.jsonl').read_text(encoding='utf-8').splitlines())
            if r['status']=='completed' and r['experiment'][:4] in [f'E{i}' for i in range(105,111)]]
    assert len(runs)==6
    for r in runs:
        assert sha(r['output'])==r['output_sha256']
        for f,h in r['input_dependencies'].items():
            assert sha(f)==h
    a,b,c,d,e,f = [load(r['output']) for r in runs]
    pages = [p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56]
    anchors = CombinedVerifier.source_anchors(type('Audit',(),{'counts':Counter()})())
    assert all(t['numeric']==pages[50] for t in (a,b,c,d,e,f))
    assert not d['gate_passed'] and 'unknown' not in d and all(t['gate_passed'] for t in (a,b,c,e,f))
    rows = [r for r in corpus() if r['chapter'] in load('experiments/fragment_benchmark_plan.json')['training_chapters']]
    hits = check_words(b,c,pages,rows,tick+115)
    assert hits==c['unknown']['maxima']['exceedances']
    counts = np.full((29,29),.5)
    for row in rows:
        seq = [v for w in row['words'] for v in w]
        for x,y in zip(seq,seq[1:]):
            counts[x,y] += 1
    lp = np.log(counts/counts.sum(axis=1,keepdims=True))
    records = draws = 0
    for obj in (a,d,e,f):
        unknown = obj.get('unknown',[])
        if isinstance(unknown,dict):
            unknown = [unknown]
        for i,t in enumerate(obj['controls']+unknown):
            manuscript = i>=len(obj['controls'])
            for row in t['records']:
                if manuscript:
                    assert row['cipher']==to_indices(pages[int(row['page'][-2:])]['runes'])
                check_record(row,t['rule'],lp,obj is a)
                records += 1
            test = t['transfer']
            assert abs(sum(r['score'] for r in t['records'] if not r['training'])-test['observed'])<1e-7
            assert sum(x>=test['observed']-1e-7 for x in test['null'])==test['exceedances']
            if manuscript:
                replay(t,lp,obj is a)
                draws += len(test['null'])
    result = dict(anchors=anchors,word_scores=812*11,local_maxima=4999,local_exceedances=hits,
                  records=records,transfer_draws=draws,verifier=sha('scripts/verify_phase35.py'),
                  seconds=time.perf_counter()-tick)
    payload = json.dumps(result,indent=2,ensure_ascii=False)
    with (ROOT/'results/phase35_validation.json').open('x',encoding='utf-8') as fp:
        fp.write(payload+'\n')
    print({k:v for k,v in result.items() if k!='anchors'})


if __name__=='__main__':
    main()
