"""E094. Exact minimum over all 24,389 local key-difference schedules."""
import random
import time
from transition_scan import sources, load, to_indices, registered, DEPS, ANCHOR
from attack_support import training_fixtures
from heldout_language import corpus
from liberprimus.collisions import steps, envelope, binomial_lower, blocks

PLAN = 'experiments/collision_bound_plan.json'
SECTIONS = 'experiments/section_plan.json'
CORPUS = 'experiments/fragment_benchmark_plan.json'


def windows(sequences):
    result = []
    for seq in sequences:
        result.extend(zip(seq,seq[1:],seq[2:],seq[3:]))
    assert 0 < len(result) <= 300000
    return result


def tail(model,n,count):
    val = binomial_lower(n,count,model['minimum'],model['windows'])
    return dict(blocks=n, observed=count, lower_expectation=n*model['q'],
                probability_bound=val, adjusted_bound=min(1.,22*val))


def encrypt(block,t):
    key = [23]
    for v in t:
        key.append((key[-1]-11*v)%29)
    c = [(11*x+k)%29 for x,k in zip(block,key)]
    assert [(y-k)*pow(11,-1,29)%29 for y,k in zip(c,key)] == list(block)
    mask = [u==v for u,v in zip(steps(block),t)]
    assert mask == [x==y for x,y in zip(c,c[1:])]
    return any(mask)


def controls(model,bank,n,i):
    rng = random.Random(3301095+i)
    result = {}
    for kind in ('minimizer','independent','avoidance'):
        count = 0
        for _ in range(n):
            t = model['target'] if kind=='minimizer' else [rng.randrange(29) for _ in range(3)]
            for _ in range(1000):
                hit = encrypt(rng.choice(bank),t)
                if kind!='avoidance' or not hit:
                    break
            else:
                raise TimeoutError('Avoidance rejection cap')
            count += hit
        result[kind] = tail(model,n,count)
    result['passed'] = all((result[k]['adjusted_bound']<=.05)==(k=='avoidance') for k in result)
    return result


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    groups = {'pooled':[p['id'] for p in pages]}
    groups.update({s['id']:s['page_ids'] for s in load(SECTIONS)['sections']})
    assert len(groups)==11
    n = sum(p['rune_count']//4 for p in pages)
    rows = corpus()
    train = load(CORPUS)['training_chapters']
    held = load(CORPUS)['heldout_chapters']
    books = [[x for w in r['words'] for x in w] for r in rows if r['chapter'] in train]
    extra = [x for r in rows if r['chapter'] in held for w in r['words'] for x in w]
    lp = [to_indices(f['plaintext_runes']) for f in training_fixtures()]
    assert len(lp)==6
    models, trials = {}, []
    for i,(name,seqs) in enumerate([('Emerson',books),('LP1',lp)]):
        bank = windows(seqs)
        low,total,t = envelope(bank)
        model = dict(minimum=low,windows=total,target=list(t),q=low/total)
        models[name] = model
        trials.append(controls(model,bank,n,i))
    gate = all(u['passed'] for u in trials)
    out = dict(models=models,controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if not gate:
        return out
    pos = 0
    held_blocks = []
    stats = {}
    for p in pages:
        seq = to_indices(p['runes'])
        held_blocks.extend(blocks(extra[pos:pos+len(seq)]))
        pos += len(seq)
        chunks = blocks(seq)
        stats[p['id']] = dict(blocks=len(chunks),remainder=len(seq)%4,
                              hit_starts=[4*j for j,w in enumerate(chunks) if 0 in steps(w)])
    assert len(held_blocks)==n and pos==12956
    out['by_page'] = stats
    out['unknown'] = {}
    for name,model in models.items():
        out['unknown'][name] = {}
        out.setdefault('external',{})[name] = tail(model,n,sum(encrypt(w,model['target']) for w in held_blocks))
        for group,ids in groups.items():
            if time.perf_counter()>deadline:
                raise TimeoutError('Collision envelope')
            size = sum(stats[k]['blocks'] for k in ids)
            count = sum(len(stats[k]['hit_starts']) for k in ids)
            out['unknown'][name][group] = tail(model,size,count)
    return out


if __name__ == '__main__':
    registered('E094-collision-bound', load(PLAN), DEPS+list(load(ANCHOR)['anchors']['files'])+
               [PLAN,SECTIONS,CORPUS,'experiments/collision_bound.py','experiments/heldout_language.py',
                'src/liberprimus/collisions.py','src/liberprimus/word_model.py','sources/emerson_manifest.json',
                'data/raw/gutenberg/pg2944.txt','known_solutions/fixtures.json'], run)
