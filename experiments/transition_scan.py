"""E092. Choose one directed relation on even pages, then freeze it."""
import random
import time
import numpy as np
from attack_support import load, to_indices, digest
from registry import registered
from liberprimus.transitions import MAPS, adjacency, residual, count_rule

PLAN = 'experiments/transition_plan.json'
ANCHOR = 'results/phase32_unknown_validation.json'
PAGES = 'transcriptions/pages.json'
DEPS = ['experiments/attack_support.py', 'scripts/transition_supervisor.py',
        'scripts/run_context_calibration.py', 'experiments/transition_scan.py',
        PAGES, ANCHOR, 'sources/manifest.json', PLAN] + [
        'src/liberprimus/'+name+'.py' for name in ('alphabet', 'ciphers', 'decoding', 'transitions')]
RULES = np.array(MAPS)
X = np.arange(29)
INDEX = 29*X + (RULES[:, :1]*X + RULES[:, 1:]) % 29
WEIGHTS = np.where(RULES[:, 0] == 1, 29, 28)


def sources():
    anchors = load(ANCHOR)['anchors']
    assert digest('sources/manifest.json') == anchors['manifest_sha256']
    for path, sha in anchors['files'].items():
        assert digest(path) == sha
    pages = [p for p in load(PAGES) if p['edition']=='LP2' and p['page']<56]
    assert [p['page'] for p in pages] == list(range(56))
    assert [p['id'] for p in pages if not p['rune_count']] == ['LP2-50']
    assert sum(p['rune_count'] for p in pages) <= 16000
    for p in pages:
        assert len(p['runes']) == p['rune_count'] <= 1024
    return pages


def synthetic(pages, i, a, b, weight):
    rng = random.Random(3301092+i)
    choices = [[y for y in range(29) if y != x
                for _ in range(weight if y == (a*x+b)%29 else 1)] for x in range(29)]
    data = {}
    for p in pages:
        if p['rune_count']:
            c = [rng.randrange(29)]
            for _ in range(p['rune_count']-1):
                labels = choices[c[-1]]
                c.append(labels[rng.randrange(len(labels))])
            data[p['page']] = c
    return data


def distribution(matrices, draws, seed, deadline):
    rng = np.random.default_rng(seed)
    ids = np.arange(len(matrices))[None, :, None, None]
    for start in range(0, draws, 64):
        if time.perf_counter() > deadline:
            raise TimeoutError('Transition calibration')
        shape = (min(64, draws-start), len(matrices), 29)
        perm = rng.permuted(np.broadcast_to(X, shape), axis=-1)
        yield matrices[ids, perm[..., :, None], perm[..., None, :]].sum(axis=1)


def analyze(data, split, draws, seed, deadline, fixed=None):
    numbers = sorted(n for n in data if n%2 == split)
    matrices = np.array([adjacency(data[n]) for n in numbers])
    repeats = int(matrices.trace(axis1=1, axis2=2).sum())
    matrices[:, X, X] = 0
    n = int(matrices.sum())
    counts = matrices.sum(axis=0).ravel()[INDEX].sum(axis=1)
    scores = 812*counts - n*WEIGHTS
    if fixed is None:
        k = int(np.abs(scores).argmax())
        sign = 1 if scores[k] >= 0 else -1
    else:
        k, sign = fixed['index'], fixed['sign']
    a, b = MAPS[k]
    hits = int(counts[k])
    observed = int(scores[k])*sign
    page_hits = [int(count_rule(m, a, b)) for m in matrices]
    assert sum(page_hits) == hits and observed == sign*residual(hits, n, a)
    null = []
    for batch in distribution(matrices, draws, seed, deadline):
        flat = batch.reshape(len(batch), -1)
        if fixed is None:
            all_scores = 812*flat[:,INDEX].sum(axis=2) - n*WEIGHTS
            null.extend(np.abs(all_scores).max(axis=1).tolist())
        else:
            null.extend((sign*(812*flat[:,INDEX[k]].sum(axis=1) - n*WEIGHTS[k])).tolist())
    ge = sum(v >= observed for v in null)
    out = dict(pages=[f'LP2-{p:02}' for p in numbers], unequal=n, repeats=repeats,
               index=k, a=a, b=b, sign=sign, observed=observed, hits=hits,
               expected=n*int(WEIGHTS[k])/812, by_page=page_hits, seed=seed,
               null=null, exceedances=ge, p=(1+ge)/(1+draws))
    if fixed is None:
        out['all_hits'] = counts.tolist()
    return out


def evaluate(data, seed, draws, deadline):
    first = analyze(data, 0, draws, seed, deadline)
    second = analyze(data, 1, draws, seed+1, deadline, first)
    return dict(discovery=first, transfer=second, passed=max(first['p'], second['p']) <= .05)


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    controls = []
    for i, (a, b, w) in enumerate([(1,7,0), (28,5,0), (9,2,3), (1,19,3)]):
        trial = evaluate(synthetic(pages,i,a,b,w), 3302092+2*i, 199, deadline)
        r = trial['discovery']
        trial.update(injected=[a,b,w], exact=(r['a'],r['b'],r['sign'])==(a,b,1 if w else -1))
        controls.append(trial)
    gate = all(t['passed'] and t['exact'] for t in controls)
    result = dict(controls=controls, gate_passed=gate, numeric=pages[50],
                  hashes={p['id']:p['runes_sha256'] for p in pages}, new_decryptions=[])
    if gate:
        data = {p['page']:to_indices(p['runes']) for p in pages if p['rune_count']}
        result['unknown'] = evaluate(data, 3303092, 9999, deadline)
    return result


if __name__ == '__main__':
    registered('E092-affine-transitions', load(PLAN)|{'numpy':np.__version__},
               DEPS + list(load(ANCHOR)['anchors']['files']), run)
