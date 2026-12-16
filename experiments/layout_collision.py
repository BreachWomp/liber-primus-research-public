"""E095. Conditional block distributions and dependence sensitivity."""
import math
import random
import time
from transition_scan import sources, load, to_indices, registered, DEPS, ANCHOR
from collision_bound import CORPUS, encrypt, corpus, blocks, envelope, steps

PLAN = 'experiments/layout_collision_plan.json'
AUDIT = 'results/E026-boundary-audit-314198a84563.json'


def cuts(ends,i):
    return sum(1<<j for j in range(3) if i+j+1 in ends)


def flatten(words):
    seq, ends = [], set()
    for word in words:
        seq.extend(word)
        ends.add(len(seq))
    return seq, ends


def cdf(q,k):
    dp = [1.]+[0.]*k
    for p in q:
        for i in range(k,0,-1):
            dp[i] = dp[i]*(1-p)+dp[i-1]*p
        dp[0] *= 1-p
    return math.fsum(dp)


def grouped(pages,k,width):
    groups = []
    for page in pages:
        for i in range(0,len(page),width):
            group = page[i:i+width]
            groups.append((len(group),math.fsum(group)/len(group)))
    def bound(t):
        return math.exp(t*k+math.fsum(math.log1p(q*math.expm1(-t*n)) for n,q in groups))
    value,t = min((bound(i/1000),i/1000) for i in range(201))
    return dict(bound=value,t=t,groups=len(groups))


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    ends = {r['page']:set(r['canonical']['segment_ends']) for r in load(AUDIT)['pages']}
    rows = corpus()
    train = load(CORPUS)['training_chapters']
    banks = [[] for _ in range(8)]
    for r in rows:
        if r['chapter'] in train:
            seq, boundaries = flatten(r['words'])
            for i in range(len(seq)-3):
                banks[cuts(boundaries,i)].append(seq[i:i+4])
    assert sum(map(len,banks))<=300000
    models = [envelope(bank) if bank else None for bank in banks]
    minima = [v[0]/v[1] if v else None for v in models]
    masks = [[cuts(ends[p['id']],j) for j in range(0,p['rune_count']-3,4)] for p in pages]
    full = [v for page in masks for v in page]
    assert all(models[m] is not None for m in full)
    q = [minima[m] for m in full]
    rng = random.Random(3301096)
    trials = []
    for avoid in (False,True):
        count = 0
        for m in full:
            for _ in range(1000):
                hit = encrypt(rng.choice(banks[m]),models[m][2])
                if not avoid or not hit:
                    break
            else:
                raise TimeoutError('Rejection budget')
            count += hit
        trials.append(dict(hits=count,tail=cdf(q,count)))
    gate = trials[0]['tail']>.05 and trials[1]['tail']<=.05
    result = dict(controls=trials, gate_passed=gate, numeric=pages[50], new_decryptions=[],
                  models=models, masks=masks, frequencies=[full.count(i) for i in range(8)])
    if not gate:
        return result
    held = load(CORPUS)['heldout_chapters']
    text, boundaries = flatten([w for r in rows if r['chapter'] in held for w in r['words']])
    pos = hits = 0
    q2 = []
    for page in pages:
        length = page['rune_count']
        for j in range(pos,pos+length-3,4):
            m = cuts(boundaries,j)
            assert models[m] is not None
            hits += encrypt(text[j:j+4],models[m][2])
            q2.append(minima[m])
        pos += length
    assert len(q2)==len(q)==3219
    result['external'] = dict(hits=hits,expected=math.fsum(q2),tail=cdf(q2,hits))
    observed = sum(0 in steps(w) for p in pages for w in blocks(to_indices(p['runes'])))
    profiles = [[minima[m] for m in page] for page in masks]
    sensitivity = {}
    for width in (2,4,8,16,1024):
        if time.perf_counter()>deadline:
            raise TimeoutError('Sensitivity budget')
        sensitivity[str(width) if width!=1024 else 'page'] = grouped(profiles,observed,width)
    sensitivity['whole'] = grouped([q],observed,len(q))
    result['unknown'] = dict(blocks=len(q), observed=observed, expected=math.fsum(q),
                             tail=cdf(q,observed), sensitivity=sensitivity)
    return result


if __name__ == '__main__':
    registered('E095-layout-collisions',load(PLAN),DEPS+list(load(ANCHOR)['anchors']['files'])+
               [PLAN,AUDIT,CORPUS,'experiments/collision_bound.py','experiments/heldout_language.py',
                'src/liberprimus/collisions.py','src/liberprimus/word_model.py','sources/emerson_manifest.json',
                'data/raw/gutenberg/pg2944.txt','experiments/layout_collision.py'], run)
