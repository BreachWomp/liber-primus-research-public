"""E097. Conditional log likelihood of lexical repeat positions."""
import random
import time
import numpy as np
from transition_scan import sources, load, to_indices, registered, DEPS as PRIOR, ANCHOR
from heldout_language import corpus
from liberprimus.boundaries import parse_layout
from liberprimus.markers import positions, repeat_sites, probabilities, log_normalizer
from liberprimus.step_cipher import transform
from liberprimus.alphabet import LATIN

PLAN = 'experiments/marker_plan.json'
CORPUS = 'experiments/fragment_benchmark_plan.json'
AUDIT = 'results/E026-boundary-audit-314198a84563.json'
DEPS = PRIOR + list(load(ANCHOR)['anchors']['files']) + [CORPUS,PLAN,AUDIT,'scripts/marker_supervisor.py',
        'experiments/marker_scan.py','experiments/heldout_language.py','src/liberprimus/word_model.py',
        'src/liberprimus/boundaries.py','src/liberprimus/markers.py','src/liberprimus/step_cipher.py',
        'sources/emerson_manifest.json','data/raw/gutenberg/pg2944.txt']


def inputs():
    rows = corpus()
    train = load(CORPUS)['training_chapters']
    words = [w for r in rows if r['chapter'] in train for w in r['words']]
    plain,ends = [],set()
    for r in rows:
        if r['chapter'] in ('X','XI','XII'):
            for w in r['words']:
                plain.extend(w)
                ends.add(len(plain))
    return words,plain,ends


def layouts(pages):
    audit = {r['page']:r['canonical']['segment_ends'] for r in load(AUDIT)['pages']}
    data,records = {},[]
    for p in pages:
        layout = parse_layout(p['text_with_layout'])
        ends = layout['segment_ends']
        assert layout['runes']==p['runes'] and ends==audit[p['id']]
        if not p['rune_count']:
            continue
        seq = to_indices(p['runes'])
        data[p['page']] = seq,ends
        pos = positions(seq,ends)
        for i in repeat_sites(seq):
            length,j = pos[i]
            records.append(dict(page=p['id'],index=i,layout_offset=layout['rune_character_offsets'][i],
                                runes=p['runes'][i-1:i+1],length=length,position=j))
    return data,records


def control_pages(pages,plain,ends,start,marker):
    data = {}
    rule = (marker,1,'prime',True,11)
    for p in pages:
        size = p['rune_count']
        if not size:
            continue
        cuts = [i for i in range(1,size) if i+start in ends]+[size]
        truth = plain[start:start+size]
        c = transform(truth,rule,encrypt=True)
        assert len(truth)==size and transform(c,rule)==truth
        assert repeat_sites(c)==[i for i in range(1,size) if truth[i]==marker]
        data[p['page']] = c,cuts
        start += size
    return data


def part(data,model,split,seed,draws,deadline,fixed=None):
    rng = random.Random(seed+split)
    total = np.zeros(29)
    null = np.zeros((draws,29 if fixed is None else 1))
    count = 0
    for n,(seq,ends) in data.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('Lexical position test')
        if n%2!=split:
            continue
        hits = repeat_sites(seq)
        k = len(hits)
        if not k:
            continue
        assert k<=64
        count += k
        p = np.array([model.get(key,model[None]) for key in positions(seq,ends)[1:]])
        odds = p/(1-p)
        denom = np.array([log_normalizer(v.tolist(),k) for v in odds.T])
        table = np.log(odds)
        total += table[np.array(hits)-1].sum(axis=0)-denom
        if fixed is not None:
            table = table[:,[fixed]]
            denom = denom[[fixed]]
        pool = range(len(table))
        for i in range(0,draws,256):
            size = min(256,draws-i)
            which = [rng.sample(pool,k) for _ in range(size)]
            null[i:i+size] += table[which].sum(axis=1)-denom
    idx = int(total.argmax()) if fixed is None else fixed
    best = null.max(axis=1)
    ge = int((best>=total[idx]-1e-8).sum())
    return dict(marker=idx,latin=LATIN[idx],events=count,score=float(total[idx]),scores=total.tolist(),
                seed=seed+split,null=best.tolist(),exceedances=ge,p=(ge+1)/(draws+1))


def trial(data,model,seed,draws,deadline):
    a = part(data,model,0,seed,draws,deadline)
    b = part(data,model,1,seed,draws,deadline,a['marker'])
    return dict(discovery=a,transfer=b,passed=max(a['p'],b['p'])<=.05)


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    words,plain,ends = inputs()
    model = probabilities(words)
    trials = []
    markers = (21,27,28)
    for start in (0,13000,26000,39000):
        for m in markers:
            data = control_pages(pages,plain,ends,start,m)
            t = trial(data,model,3401097+2*len(trials),199,deadline)
            t.update(marker=m,start=start,exact=t['discovery']['marker']==m)
            trials.append(t)
    success = [sum(t['marker']==m and t['exact'] and t['passed'] for t in trials) for m in markers]
    gate = sum(success)>=9 and min(success)>=2
    out = dict(controls=trials,success=success,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        data,records = layouts(pages)
        out['records'] = records
        out['unknown'] = trial(data,model,3403097,9999,deadline)
    return out


if __name__ == '__main__':
    registered('E097-marker',load(PLAN)|{'numpy':np.__version__},DEPS,run)
