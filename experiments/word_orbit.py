"""Bounded control and unknown-page experiments for H054."""
import random
import sys
import time
from attack_support import load, to_indices, digest
from heldout_language import corpus
from liberprimus.boundaries import parse_layout
from liberprimus.difference_substitution import integrate, differences
from liberprimus.word_orbits import index_words, profiles
from registry import registered

PLAN = 'experiments/word_orbit_plan.json'
GATE = 'results/phase32_controls_validation.json'
DEPS = [PLAN, 'experiments/word_orbit.py', 'experiments/heldout_language.py',
        'experiments/attack_support.py', 'experiments/fragment_benchmark_plan.json',
        'sources/emerson_manifest.json', 'data/raw/gutenberg/pg2944.txt',
        'scripts/word_orbit_supervisor.py', 'scripts/run_context_calibration.py',
        'scripts/run_word_orbit.py'] + ['src/liberprimus/'+name+'.py' for name in
        ('alphabet', 'boundaries', 'difference_substitution', 'word_orbits',
         'ciphers', 'decoding', 'word_model')]


def control(rows, case):
    chapter = ('X', 'XI', 'XII')[(case // 2) % 3]
    row = [r for r in rows if r['chapter'] == chapter and
           sum(map(len, r['words'])) >= 760][6 + case // 6]
    rng = random.Random(3301087 + case)
    a, b = rng.randrange(1, 29), rng.randrange(29)
    values, ends, offsets = [], [], []
    for word in row['words']:
        k = rng.randrange(29)
        offsets.append(k)
        values.extend((p-b*j-k)*pow(a, -1, 29) % 29 for j, p in enumerate(word))
        ends.append(len(values))
        if len(values) >= 260:
            break
    cipher = integrate(values) if case % 2 else values
    return dict(case=case, chapter=chapter, paragraph=row['paragraph'],
                source_character_range=row['source_character_range'], cipher=cipher,
                ends=ends, injected=[case % 2, a, b], offsets=offsets)


def run(stage):
    tick = time.perf_counter()
    def check():
        if time.perf_counter()-tick > 178:
            raise TimeoutError('Word-orbit budget')
    rows = corpus()
    train = load('experiments/fragment_benchmark_plan.json')['training_chapters']
    words = {w for r in rows if r['chapter'] in train for w in r['words']}
    assert len(words) <= 20000
    index = index_words(words)
    out = dict(stage=stage, model_types=len(words), cases=[], new_decryptions=[])
    if stage == 'E087':
        for case in range(12):
            item = control(rows, case)
            result = profiles(item['cipher'], item['ends'], index, check)
            out['cases'].append(item | result)
    else:
        assert load(GATE)['gate_passed']
        for p in load('transcriptions/pages.json'):
            if p['edition'] != 'LP2' or p['page'] > 55:
                continue
            layout = parse_layout(p['text_with_layout'])
            assert layout['runes'] == p['runes']
            item = dict(page=p['id'], source_refs=p['source_refs'], ends=layout['segment_ends'],
                        cipher=to_indices(p['runes']), runes_sha256=p['runes_sha256'])
            if not item['cipher']:
                assert p['id'] == 'LP2-50'
                out['numeric_page'] = p
                continue
            result = profiles(item['cipher'], item['ends'], index, check)
            ratio = result['equal_or_better']/len(item['cipher'])
            out['cases'].append(item | result | dict(raw_p=ratio, adjusted_p=min(1., 56*ratio)))
        assert len(out['cases']) == 55 and 'numeric_page' in out
        rng = random.Random(3301088)
        observed = sum(row['score'] for row in out['cases'])
        sims = []
        for _ in range(9999):
            check()
            sims.append(sum(rng.choice(row['maxima']) for row in out['cases']))
        exceed = sum(v >= observed for v in sims)
        out.update(observed=observed, null_sums=sims, exceedances=exceed,
                   pooled_p=(exceed+1)/10000, adjusted_p=min(1., 56*(exceed+1)/10000))
    check()
    out['wall_seconds'] = time.perf_counter()-tick
    return out


if __name__ == '__main__':
    stage = sys.argv[1]
    assert stage in ('E087', 'E088')
    deps = DEPS.copy()
    if stage == 'E088':
        assert load(GATE)['gate_passed']
        deps += [GATE, 'scripts/verify_word_orbit.py', 'transcriptions/pages.json',
                 'sources/manifest.json', 'results/E026-boundary-audit-314198a84563.json']
        paths = {r['id']: r['local_path'] for r in load('sources/manifest.json')['files']}
        deps += [paths[ref] for p in load('transcriptions/pages.json')
                 if p['edition']=='LP2' and p['page']<=55 for ref in p['source_refs']]
    registered(stage+'-word-orbits', load(PLAN) | dict(stage=stage), deps, lambda: run(stage))
