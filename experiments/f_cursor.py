"""E118. Validate cursor logic before examining unknown schedules."""
from itertools import product,islice,cycle
from collections import Counter
import random
import time
from word_equality import DEPS as PRIOR,load,registered,inputs,sources,to_indices
from attack_support import digest
from liberprimus.ciphers import vigenere,keystream,prime_totients
from liberprimus.f_cursor import distances,paths,forced_pairs,pair_counts

PLAN = 'experiments/f_cursor_plan.json'
DEPS = PRIOR+[PLAN,'experiments/f_cursor.py','scripts/f_supervisor.py','src/liberprimus/f_cursor.py']


def known():
    pages = {p['id']:p for p in load('transcriptions/pages.json')}
    manifest = {f['id']:f for f in load('sources/manifest.json')['files']}
    checks,files = [],{}
    for f in load('known_solutions/fixtures.json'):
        if not f['skip_positions']:
            continue
        records = [pages[k] for k in f['page_ids']]
        for r in records:
            for ref in r['source_refs']:
                entry = manifest[ref]
                path = entry['local_path']
                assert digest(path)==entry['sha256'] and len(entry['commit'])==40 and entry['retrieved_at_utc']
                files[path] = entry['sha256']
        raw = ''.join(p['runes'] for p in records)
        assert raw==f['ciphertext_runes']
        p,c = to_indices(f['plaintext_runes']),to_indices(raw)
        skips = f['skip_positions']
        stream = list(islice(cycle(f['key_indices']) if f['key_indices'] else prime_totients(),len(p)))
        assert keystream(c,stream,skip_positions=skips)==p
        assert keystream(p,stream,decrypt=False,skip_positions=skips)==c
        result = paths(p,c,stream)
        assert len(p)-len(skips) in result and all(c[i]==p[i]==0 for i in skips)
        checks.append(dict(id=f['id'],length=len(c),positions=skips,cipher_f=c.count(0),
                           plain_f=p.count(0),paths=result,all_f_correct=keystream(c,stream,
                           skip_positions=[i for i,x in enumerate(c) if x==0])==p))
    assert len(checks)==3
    return checks,files


def toy(deadline):
    tests = gaps = 0
    for size in range(1,8):
        for p in product(range(2),repeat=size):
            if time.perf_counter()>deadline:
                raise TimeoutError('Toy gate')
            fs = [i for i,v in enumerate(p) if not v]
            masks = [tuple(j for j,flag in zip(fs,m) if flag) for m in product((False,True),repeat=len(fs))]
            for i in range(size):
                for j in range(i+1,size+1):
                    assert set(distances(p,i,j))=={j-i-sum(i<=x<j for x in m) for m in masks}
                    gaps += 1
            for key in ((0,1),(2,0,1),(1,2)):
                expected = {}
                for m in masks:
                    c = tuple(vigenere(p,key,decrypt=False,skip_positions=m))
                    expected.setdefault(c,Counter())[size-len(m)] += 1
                for c,counts in expected.items():
                    dp = paths(p,c,list(islice(cycle(key),size)))
                    assert {k:v[0] for k,v in dp.items()}==counts
                    tests += 1
    return tests,gaps


def sample(pages,held,cuts,i):
    pos = i*13000
    rng = random.Random(3701118+i)
    per = (8,13,31,53)[i]
    hits = masks = 0
    for page in pages:
        length = page['rune_count']
        if not length:
            continue
        p = held[pos:pos+length]
        ends = [j for j in range(1,length) if pos+j in cuts]+[length]
        pos += length
        key = [rng.randrange(29) for _ in range(per)]
        m = [j for j,x in enumerate(p) if x==0 and rng.randrange(2)]
        c = vigenere(p,key,decrypt=False,skip_positions=m)
        states = paths(p,c,list(islice(cycle(key),length)))
        assert length-len(m) in states and vigenere(c,key,skip_positions=m)==p
        checks = list(forced_pairs(p,ends,per))
        assert pair_counts(p,ends)[per-1]==len(checks)
        for start,end,n in checks:
            assert c[start:start+n]==c[end:end+n]
        hits += len(checks)
        masks += len(m)
    return dict(period=per,forced=hits,skips=masks)


def run():
    deadline = time.perf_counter()+177
    checks,files = known()
    tested,gaps = toy(deadline)
    pages = sources()
    _,held,cuts = inputs()
    trials = [sample(pages,held,cuts,i) for i in range(4)]
    return dict(gate_passed=True,known=checks,files=files,toy_outputs=tested,toy_gaps=gaps,
                controls=trials,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    _,files = known()
    registered('E118-f-cursor',load(PLAN),DEPS+list(files),run)
