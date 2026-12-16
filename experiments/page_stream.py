"""Exact per-column maximum for a page-reset additive stream."""
import random
import time
from collections import Counter
import numpy as np
from word_orbit import DEPS, load, registered, corpus, to_indices

PLAN = 'experiments/page_stream_plan.json'


def fit(batch, table):
    size, pages, width = batch.shape
    if not (size <= 32 and 3 <= pages <= 46 and width == 200):
        raise ValueError('Outside declared search bounds')
    offsets = 29*np.arange(size*width).reshape(size, 1, width)
    counts = np.bincount((batch+offsets).ravel(), minlength=29*size*width)
    scores = (counts.reshape(-1,29) @ table).reshape(size,width,29)
    best = scores.max(axis=2)
    keys = (scores >= best[:,:,None]-1e-12).argmax(axis=2)
    return best.sum(axis=1), keys, best-np.partition(scores,-2,axis=2)[:,:,-2]


def scan(c, groups, table, seed, draws, deadline):
    rng = np.random.default_rng(seed)
    shifts = rng.integers(0,200,size=(draws,len(c)))
    result = []
    for name, ids in groups:
        block = c[ids]
        total, key, margins = fit(block[None],table)
        plain = (block-key[0])%29
        assert np.array_equal((plain+key[0])%29, block)
        nulls = []
        for start in range(0, draws, 32):
            if time.perf_counter() > deadline:
                raise TimeoutError('E090 budget')
            indices = (shifts[start:start+32,ids,None]+np.arange(200))%200
            rotated = block[np.arange(len(ids))[:,None],indices]
            nulls.extend(fit(rotated,table)[0].tolist())
        n = int(sum(v>=total[0]-1e-8 for v in nulls))
        prob = (n+1)/(draws+1)
        result.append(dict(group=name, indices=ids, score=float(total[0]), key=key[0].tolist(),
                           margins=margins[0].tolist(), plain=plain.tolist(), nulls=nulls,
                           exceedances=n, raw_p=prob, adjusted_p=min(1.,prob*len(groups))))
    return result


def run():
    tick = time.perf_counter()
    pages = [p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56]
    ids = [p['id'] for p in pages if p['rune_count']>=200]
    assert len(ids)==46
    groups = [('global', list(range(46)))]
    for section in load('experiments/section_plan.json')['sections']:
        selected = [ids.index(k) for k in section['page_ids'] if k in ids]
        if len(selected)>=3:
            groups.append((section['id'],selected))
    rows = corpus()
    train = load('experiments/fragment_benchmark_plan.json')['training_chapters']
    counts = Counter(x for r in rows if r['chapter'] in train for w in r['words'] for x in w)
    held = [x for r in rows if r['chapter'] in ('X','XI','XII') for w in r['words'] for x in w]
    freq = np.array([counts[i]+.5 for i in range(29)])
    table = np.log(freq/freq.sum())[(np.arange(29)[:,None]-np.arange(29))%29]
    controls=[]
    for i in range(4):
        rng = random.Random(3301090+i)
        key = np.array([rng.randrange(29) for _ in range(200)])
        plain = np.array(held[i*10000:i*10000+9200]).reshape(46,200)
        c = (plain+key)%29
        runs = scan(c,groups if i==0 else groups[:1],table,3302090+i,199,tick+178)
        for r in runs:
            r['key_correct'] = int(np.sum(np.array(r['key'])==key))
        controls.append(dict(injected=key.tolist(),runs=runs))
    passed = all(t['runs'][0]['key_correct']>=190 and
                 t['runs'][0]['exceedances']==0 for t in controls)
    result = dict(controls=controls, gate_passed=passed, pages=ids, new_decryptions=[],
                  excluded=[p for p in pages if p['id'] not in ids], counts=[counts[i] for i in range(29)])
    if passed:
        c = np.array([to_indices(p['runes'])[:200] for p in pages if p['id'] in ids])
        result['unknown'] = scan(c, groups, table,3303090,9999,tick+178)
    result['wall_seconds'] = time.perf_counter()-tick
    return result


if __name__ == '__main__':
    registered('E090-page-stream', load(PLAN)|{'numpy':np.__version__}, DEPS + [
        PLAN,'experiments/page_stream.py','experiments/section_plan.json',
        'transcriptions/pages.json','sources/manifest.json','results/phase32_unknown_validation.json'], run)
