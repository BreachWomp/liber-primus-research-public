"""Short-word predictive check of a long-word rule fixed by E088."""
from collections import Counter
import math
import random
import time
from word_orbit import DEPS, load, registered, corpus, digest

PLAN = 'experiments/word_orbit_transfer_plan.json'
VALID = ['results/phase32_controls_validation.json', 'results/phase32_unknown_validation.json']


def signature(w):
    return tuple((b-a) % 29 for a, b in zip(w, w[1:]))


def language(rows):
    train = load('experiments/fragment_benchmark_plan.json')['training_chapters']
    counts = Counter(signature(w) for r in rows if r['chapter'] in train
                     for w in r['words'] if len(w) in (2, 3))
    totals = Counter()
    for key, count in counts.items():
        totals[len(key)] += count
    def score(key):
        n = 29**len(key)
        return math.log(n*(counts[key]+.5)/(totals[len(key)]+.5*n))
    return score


def check_case(item, index, score, deadline, truth=None):
    c, ends = item['cipher'], item['ends']
    mode, a, b = item['winner']
    assert mode == 0
    spans = [(s, e) for s, e in zip(ends, ends[1:-1]) if e-s in (2, 3)]
    slots = [j for s, e in spans for j in range(s, e)]
    edges = sorted({i for j in slots for i in (j-1, j)})
    def repeats(x):
        return sum(x[i]==x[i+1] for i in edges)
    def predict(x):
        return [tuple((a*d+b) % 29 for d in signature(x[s:e])) for s, e in spans]
    def total(x):
        return math.fsum(score(key) for key in predict(x))
    keys = predict(c)
    if truth is not None:
        assert keys == [signature(truth[s:e]) for s, e in spans]
    target = repeats(c)
    baseline = total(c)
    seed = 3306089+index if truth is not None else 3307089
    rng = random.Random(seed)
    values = [c[i] for i in slots]
    copy = c[:]
    sims = []
    draws = 199 if truth is not None else 9999
    for attempt in range(1, 500001):
        if time.perf_counter() > deadline:
            raise TimeoutError('E089 deadline')
        sample = values[:]
        rng.shuffle(sample)
        for i, x in zip(slots, sample):
            copy[i] = x
        if repeats(copy) == target:
            sims.append(total(copy))
            if len(sims) == draws:
                break
    else:
        raise TimeoutError('E089 proposal cap')
    exceed = sum(v >= baseline-1e-12 for v in sims)
    return dict(cipher=c, ends=ends, winner=item['winner'], spans=spans, signatures=keys,
                seed=seed, score=baseline, null_scores=sims, exceedances=exceed,
                raw_p=(exceed+1)/(draws+1), proposals=attempt, count=len(spans))


def run():
    tick = time.perf_counter()
    rows = corpus()
    score = language(rows)
    controls = []
    def source(chapter, rank):
        return [r for r in rows if r['chapter']==chapter and sum(map(len, r['words']))>=760][rank]
    previous = load(load(VALID[0])['output'])['cases']
    for i, r in enumerate(previous[::2]):
        row = source(r['chapter'], 6+i//3)
        p = [x for w in row['words'] for x in w][:len(r['cipher'])]
        controls.append(check_case(r, i, score, tick+178, p))
    for i in range(12):
        row = source(('X','XI','XII')[i%3], 6+i//3)
        plain, c, ends = [], [], []
        rng = random.Random(3305089+i)
        for word in row['words']:
            k = rng.randrange(29)
            c.extend(((p-27*j-k)*pow(11,-1,29))%29 for j,p in enumerate(word))
            plain.extend(word)
            ends.append(len(c))
            if len(c)>=600:
                break
        item = dict(cipher=c, ends=ends, winner=[0,11,27])
        checked = check_case(item, 6+i, score, tick+178, plain)
        controls.append(checked | dict(source_character_range=row['source_character_range']))
    passed = sum((199-r['exceedances'])/199>.95 for r in controls[6:])
    result = dict(controls=controls, passed=passed, gate_passed=passed>=10, new_decryptions=[])
    if passed>=10:
        pages = load(load(VALID[1])['output'])['cases']
        target = next(r for r in pages if r['page']=='LP2-25')
        assert target['winner']==[0,11,27] and target['tie_count']==1
        trial = check_case(target, 0, score, tick+178)
        result['target'] = trial | dict(page=target['page'], adjusted_p=min(1.,55*trial['raw_p']))
    result['wall_seconds'] = time.perf_counter()-tick
    return result


if __name__ == '__main__':
    paths = [load(p)['output'] for p in VALID]
    assert all(digest(path)==load(v)['sha256'] for path,v in zip(paths,VALID))
    registered('E089-short-transfer', load(PLAN), DEPS+VALID+paths+[
        PLAN, 'experiments/word_orbit_transfer.py', 'scripts/verify_word_orbit.py'], run)
