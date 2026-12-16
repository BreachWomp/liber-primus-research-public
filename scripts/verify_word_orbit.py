"""Separate second-difference lookup and literal replay for E087/E088."""
from collections import Counter, defaultdict
import json
import random
import sys
import time
from verify_terminated_benchmark import ROOT, load, sha, to_indices, tokenize, corpus
from verify_affine_feedback_unknown import CombinedVerifier


def second(word):
    return tuple((x-2*y+z) % 29 for x, y, z in zip(word, word[1:], word[2:]))


def verify_row(r, dictionary, deadline):
    c, ends = r['cipher'], r['ends']
    n = len(c)
    assert 0 < n <= 1024 and ends[-1] == n and ends == sorted(set(ends))
    spans = [(s, e) for s, e in zip(ends, ends[1:]) if 4 <= e-s <= 14]
    assert sum(e-s for s, e in spans) == r['eligible_runes']
    scores = [Counter() for _ in c]
    witness = []
    for mode in range(2):
        seq = c if not mode else [(c[i]-c[i-1]) % 29 for i in range(n)]
        for length in sorted(set(e-s for s, e in spans)):
            assert time.perf_counter() < deadline
            starts = [s for s, e in spans if e-s == length]
            for i in range(n):
                window = [seq[(i+j) % n] for j in range(length)]
                curvature = second(window)
                rules = set()
                for a in range(1, 29):
                    for word in dictionary.get(tuple(a*z % 29 for z in curvature), ()):
                        k = (word[0]-a*window[0]) % 29
                        b = (word[1]-a*window[1]-k) % 29
                        assert all((a*x+b*j+k) % 29 == word[j] for j, x in enumerate(window))
                        rules.add((mode, a, b))
                        if i in starts and [mode, a, b] == r['winner']:
                            previous = c[i-1]
                            for j, p in enumerate(word):
                                x = (p-k-b*j)*pow(a, -1, 29) % 29
                                previous = (previous+x) % 29 if mode else x
                                assert previous == c[i+j]
                            witness.append((i, word, k))
                for start in starts:
                    for key in rules:
                        scores[(i-start) % n][key] += length
    assert sorted(witness) == sorted((h['start'], tuple(h['word']), h['k']) for h in r['matches'])
    maxima = [max(row.values(), default=0) for row in scores]
    assert maxima == r['maxima'] and maxima[0] == r['score']
    ties = sorted(k for k, v in scores[0].items() if v == maxima[0])
    assert (len(ties) or 1624) == r['tie_count']
    assert list(ties[0] if ties else (0, 1, 0)) == r['winner']
    assert sum(v >= maxima[0] for v in maxima) == r['equal_or_better']
    return len(witness)


def main(stage):
    tick = time.perf_counter()
    ident = stage+'-word-orbits'
    events = [json.loads(s) for s in (ROOT/'experiment_log.jsonl').read_text(encoding='utf-8').splitlines() if ident in s]
    ev = next(e for e in reversed(events) if e['experiment'] == ident and e['status'] == 'completed')
    assert ev['wall_seconds'] < 180 and sha(ev['output']) == ev['output_sha256']
    for path, digest in ev['input_dependencies'].items():
        assert sha(path) == digest
    data = load(ev['output'])
    assert data['stage'] == stage and ev['parameters'] == load('experiments/word_orbit_plan.json') | dict(stage=stage)
    raw = (ROOT/'data/raw/gutenberg/pg2944.txt').read_bytes().decode('utf-8-sig')
    rows = corpus()
    vocab = set()
    for row in rows:
        if row['chapter'] in ('I','III','IV','V','VI','VII','VIII','IX'):
            lo, hi = row['source_character_range']
            vocab.update(tokenize(raw[lo:hi])[0])
    assert len(vocab) == data['model_types']
    dictionary = defaultdict(list)
    for word in vocab:
        if 4 <= len(word) <= 14:
            dictionary[second(word)].append(word)
    cases = data['cases']
    result = dict(id=ident, output=ev['output'], sha256=sha(ev['output']), fingerprint=ev['fingerprint'],
                  verifier_sha256=sha('scripts/verify_word_orbit.py'), rotations=0, matched_words=0)
    if stage == 'E087':
        assert len(cases) == 12
        exact = aligned = covered = 0
        for i, r in enumerate(cases):
            assert r['case'] == i
            chapter = ('X','XI','XII')[i//2 % 3]
            source = [x for x in rows if x['chapter']==chapter and sum(map(len, x['words']))>=760][6+i//6]
            assert r['source_character_range'] == source['source_character_range']
            assert r['chapter'] == chapter and r['paragraph'] == source['paragraph']
            lo, hi = r['source_character_range']
            rng = random.Random(3301087+i)
            a, b = rng.randint(1, 28), rng.randint(0, 28)
            assert r['injected'] == [i%2, a, b]
            offset = 0
            for j, word in enumerate(tokenize(raw[lo:hi])[0]):
                k = rng.randint(0, 28)
                assert k == r['offsets'][j]
                if j and 4 <= len(word) <= 14 and word in vocab:
                    assert dict(start=offset, word=list(word), k=k) in r['matches']
                    covered += 1
                for pos, p in enumerate(word):
                    x = r['cipher'][offset] - (r['cipher'][offset-1] if i%2 and offset else 0)
                    assert (a*x+b*pos+k)%29 == p
                    offset += 1
                assert r['ends'][j] == offset
                if offset >= 260:
                    break
            assert len(r['cipher']) == offset and len(r['offsets']) == len(r['ends']) == j+1
            exact += r['winner'] == r['injected'] and r['tie_count'] == 1
            aligned += (offset-r['equal_or_better'])/(offset-1) > .95
        result.update(gate_passed=exact == 12 and aligned >= 10, exact_rules=exact,
                      above_95_percent=aligned, verified_in_vocabulary_truths=covered)
        target = 'results/phase32_controls_validation.json'
    else:
        assert stage == 'E088' and load('results/phase32_controls_validation.json')['gate_passed']
        result['anchors'] = CombinedVerifier.source_anchors(type('Audit', (), {'counts': Counter()})())
        pages = [p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56]
        audit = {p['page']:p['canonical']['segment_ends'] for p in load('results/E026-boundary-audit-314198a84563.json')['pages']}
        assert [data['numeric_page']] == [p for p in pages if not p['rune_count']]
        assert len(cases) == 55
        for r, p in zip(cases, [p for p in pages if p['rune_count']], strict=True):
            assert r['page'] == p['id'] and r['source_refs'] == p['source_refs']
            assert r['cipher'] == to_indices(p['runes']) and r['ends'] == audit[p['id']]
            assert r['runes_sha256'] == p['runes_sha256']
            assert r['raw_p'] == r['equal_or_better']/len(r['cipher'])
            assert r['adjusted_p'] == min(1., 56*r['raw_p'])
        rng = random.Random(3301088)
        observed = sum(row['score'] for row in cases)
        assert observed == data['observed'] and len(data['null_sums'])==9999
        for total in data['null_sums']:
            assert total == sum(r['maxima'][rng.randrange(len(r['cipher']))] for r in cases)
        count = sum(x >= observed for x in data['null_sums'])
        assert count == data['exceedances'] and data['pooled_p'] == (count+1)/10000
        assert data['adjusted_p'] == min(1.,56*(count+1)/10000)
        result.update(observed=observed, exceedances=count, adjusted_p=data['adjusted_p'])
        target = 'results/phase32_unknown_validation.json'
    for r in cases:
        result['matched_words'] += verify_row(r, dictionary, tick+180)
        result['rotations'] += len(r['cipher'])
    result['seconds'] = time.perf_counter()-tick
    assert result['seconds'] < 180
    with (ROOT/target).open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    print({k:v for k,v in result.items() if k != 'anchors'})


if __name__ == '__main__':
    main(sys.argv[1])
