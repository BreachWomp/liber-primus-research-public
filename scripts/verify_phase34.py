"""Independent marker likelihood calculation via Newton identities and null replay."""
from collections import Counter,defaultdict
import json
import math
import time
import numpy as np
from verify_terminated_benchmark import ROOT,load,sha,to_indices,corpus
from verify_affine_feedback_unknown import CombinedVerifier


def fit():
    cells = defaultdict(Counter)
    train = load('experiments/fragment_benchmark_plan.json')['training_chapters']
    for row in corpus():
        if row['chapter'] not in train:
            continue
        for word in row['words']:
            for j,x in enumerate(word):
                for key in (None,(len(word),j),role(len(word),j)):
                    cells[key][x] += 1
    base = (np.array([cells[None][x] for x in range(29)])+.5)/(cells[None].total()+14.5)
    out = {None:base}
    for key,c in cells.items():
        if key is not None:
            out[key] = (np.array([c[x] for x in range(29)])+20*base)/(c.total()+20)
    return out


def role(n,j):
    return 'single' if n==1 else 'start' if j==0 else 'end' if j+1==n else 'middle'


def normalizer(logs,k):
    w = np.exp(logs.astype(np.longdouble))
    sums = [(w**i).sum(axis=0) for i in range(1,k+1)]
    poly = [np.ones(w.shape[1],dtype=np.longdouble)]
    for j in range(1,k+1):
        poly.append(sum((-1)**i*sums[i]*poly[j-i-1] for i in range(j))/j)
    return np.log(poly[-1].astype(float)/math.comb(len(w),k))


def samples(rng,n,k):
    draws = rng.integers(0,n,(19999,k))
    for _ in range(100):
        bad = np.zeros(len(draws),dtype=bool)
        for i in range(k):
            for j in range(i):
                bad |= draws[:,i]==draws[:,j]
        if not bad.any():
            return draws
        draws[bad] = rng.integers(0,n,(int(bad.sum()),k))
    raise TimeoutError('Duplicate rejection cap')


def main():
    tick = time.perf_counter()
    files = [json.loads(s) for s in (ROOT/'experiment_log.jsonl').read_text(encoding='utf-8').splitlines()]
    ids = [f'E{i:03}' for i in range(97,105)]
    runs = [r for r in files if r['status']=='completed' and r['experiment'][:4] in ids]
    assert [r['experiment'][:4] for r in runs]==ids
    for r in runs:
        assert sha(r['output'])==r['output_sha256']
        for f,h in r['input_dependencies'].items():
            assert sha(f)==h
    a,b,c,d,e,f,g,h = [load(r['output']) for r in runs]
    anchors = CombinedVerifier.source_anchors(type('Audit',(),{'counts':Counter()})())
    pages = [p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56]
    assert all(t['gate_passed'] and t['numeric']==pages[50] for t in (a,b,c,d,e,f,g,h))
    audit = {r['page']:r['canonical'] for r in load('results/E026-boundary-audit-314198a84563.json')['pages']}
    groups = load('experiments/section_plan.json')['sections']
    model = fit()
    rng = np.random.default_rng(3403101)
    global_scores = np.zeros((2,29))
    scores = np.zeros((10,20000,12))
    records = []
    sites = []
    observed = {}
    locations = {}
    for page in pages:
        if time.perf_counter()>tick+100:
            raise TimeoutError('Source verifier')
        pid = page['id']
        seq = page['runes']
        if not seq:
            continue
        meta = audit[pid]
        ends = meta['segment_ends']
        cells = [(t-s,i-s) for s,t in zip([0]+ends,ends) for i in range(s,t)]
        locations[pid] = cells
        hits = [j+1 for j,(u,v) in enumerate(zip(seq,seq[1:])) if u==v]
        for j in hits:
            length,pos = cells[j]
            records.append(dict(page=pid,index=j,layout_offset=meta['rune_character_offsets'][j],
                                runes=seq[j-1:j+1],length=length,position=pos))
        if hits:
            p = np.array([model.get(v,model[None]) for v in cells[1:]])
            logs = np.log(p)-np.log1p(-p)
            global_scores[page['page']%2] += logs[np.array(hits)-1].sum(axis=0)-normalizer(logs,len(hits))
        kept = [j for j in hits if len(ends)>2 and j-1>=ends[0] and j<ends[-2]]
        row, = [v for v in b['unknown']['pages'] if v['page']==pid]
        assert kept==row['kept']
        observed[pid] = np.zeros(12)
        if not kept:
            continue
        if 15<=page['page']<=22:
            for j in kept:
                n,x = cells[j-1]
                sites.append(dict(page=pid,index=j-1,position=x,length=n,pair=seq[j-1:j+1],
                                  segment=seq[j-1-x:j-1-x+n]))
        pool = range(ends[0]+1,ends[-2])
        alt = []
        for offset in (0,-1):
            for m in (21,27,28):
                for rough in (False,True):
                    v = [cells[j+offset] for j in pool]
                    p = np.array([model.get(role(*z) if rough else z,model[None])[m] for z in v])
                    alt.append(np.log(p/(1-p)))
        logs = np.array(alt).T
        indices = np.vstack(([pool.index(j) for j in kept],samples(rng,len(pool),len(kept))))
        values = logs[indices].sum(axis=1)-normalizer(logs,len(kept))
        assert np.allclose(values[0],row['scores'],atol=1e-8,rtol=0)
        observed[pid] = values[0]
        for j,group in enumerate(groups):
            if pid in group['page_ids']:
                scores[j] += values
    assert a['records']==records and f['sites']==sites
    for i,split in enumerate(('discovery','transfer')):
        assert np.allclose(a['unknown'][split]['scores'],global_scores[i],rtol=0,atol=1e-7)
    for profile in d['unknown']['profiles']:
        assert abs(sum(row['best'] for row in profile['records'])-profile['total'])<1e-7
        for row in profile['records']:
            j, = [j for j,t in enumerate(groups) if t['id']==row['group']]
            assert np.allclose(scores[j,0],row['scores'],atol=1e-8,rtol=0)
    maxima = scores[:,1:].max(axis=(0,2))
    assert np.allclose(maxima,e['unknown']['maxima'],atol=1e-7,rtol=0)
    ge = int((maxima>=scores[:,0].max()-1e-8).sum())
    assert ge==e['unknown']['exceedances']
    for t in f['unknown']:
        assert sum(x>=t['score']-1e-8 for x in t['maxima'])==t['exceedances']
    for run in c['unknown']:
        key = dict(zip(map(tuple,run['slots']),run['key']))
        totals = [0.,0.]
        for row in run['records']:
            pid = row['page']
            n = int(pid[-2:])
            cipher = to_indices(pages[n]['runes'])
            assert cipher==row['inverse']
            for i,((l,j),x) in enumerate(zip(locations[pid],row['plain'],strict=True)):
                addr = {'start':(j,),'end':(l-1-j,),'cell':(l,j)}[run['kind']]
                prev = cipher[i-1] if i and run['mode']=='D' else 0
                assert (x-key[addr])%29==(cipher[i]-prev)*run['a']%29
                totals[n%2] += math.log(model.get((l,j),model[None])[x])
        for i,name in enumerate(('discovery','transfer')):
            assert abs(totals[i]-run[name]['score'])<1e-7
    for run in g['controls']+[g['unknown']]:
        rule = run['best']
        for r in run['records']:
            if run is g['unknown']:
                assert r['cipher']==to_indices(pages[int(r['page'][-2:])]['runes'])
            assert r['anchor']==r['cipher'][-1]
            p,cipher = r['plain'],r['cipher']
            assert len(p)+1==len(cipher)
            for i,x in enumerate(p):
                delta = (cipher[i]-cipher[i+1])%29
                assert (x==28)==(delta==0)
                if delta:
                    part = p[:i] if rule['mode']<2 else p[i+1:]
                    cursor = len(part)-(part.count(28) if rule['mode']%2 else 0)
                    assert x==(rule['a']*(delta-1)+rule['key'][cursor%rule['period']])%28
    for run in [a['unknown'],*c['unknown'],g['unknown']]:
        for name in ('discovery','transfer'):
            r = run[name]
            threshold = r.get('score',r.get('observed'))-(1e-8 if run is a['unknown'] else 1e-7)
            assert sum(v>=threshold for v in r['null'])==r['exceedances']
    local, = [r for r in h['unknown'] if r['group']=='LP2-15_22' and r['endpoint']==-1]
    probability = 1.
    for pid in groups[3]['page_ids']:
        cuts = audit[pid]['segment_ends']
        edges = range(cuts[0],cuts[-2]-1)
        m = sum(i not in cuts and i+1 not in cuts for i in edges)
        active = [r for r in sites if r['page']==pid]
        assert all(0<r['position']<r['length']-1 for r in active)
        for j in range(len(active)):
            probability *= (m-j)/(len(edges)-j)
    assert math.isclose(local['p'],probability,rel_tol=1e-12)
    record = dict(anchors=anchors,all_repeat_endpoints=len(records),selected_sites=len(sites),
                  interior_probability=probability,
                  replayed_maxima=len(maxima),exceedances=ge,word_position_pages=330,reverse_pages=40,
                  verifier=sha('scripts/verify_phase34.py'),seconds=time.perf_counter()-tick)
    with (ROOT/'results/phase34_final_validation.json').open('x',encoding='utf-8') as fp:
        json.dump(record,fp,indent=2,ensure_ascii=False)
        fp.write('\n')
    print({k:v for k,v in record.items() if k!='anchors'})


if __name__=='__main__':
    main()
