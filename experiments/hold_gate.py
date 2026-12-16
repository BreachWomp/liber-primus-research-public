"""E123. Establish the exact encrypted-hold identities before any manuscript search."""
from itertools import product, islice
import random
from f_cursor import DEPS as PRIOR, load, inputs, sources, registered, known, to_indices, prime_totients
from liberprimus.hold import hold_transform, required_shifts

PLAN = 'experiments/hold_gate_plan.json'
DEPS = PRIOR+[PLAN,'src/liberprimus/hold.py','scripts/hold_supervisor.py','experiments/hold_gate.py']


def check(p,key):
    c,j = hold_transform(p,key,decrypt=False,repeat=True)
    assert hold_transform(c,key,repeat=True)==(p,j) and j==len(p)-p.count(0)
    k = required_shifts(p,c)
    assert k==[key[i%len(key)] for i in range(j+int(p[-1]==0))]
    assert all((c[i+1]-c[i])%29==p[i+1] for i,x in enumerate(p[:-1]) if x==0)
    a,u = hold_transform(c[:len(c)//2],key,repeat=True)
    b,v = hold_transform(c[len(a):],key,start=u,repeat=True)
    assert a+b==p and v==j
    return tuple(c)


def windows(i):
    _,held,ends = inputs()
    rng = random.Random(381230+i)
    pos = (271,13480,26530,40111)[i]
    for page in sources():
        n = page['rune_count']
        if not n:
            continue
        p = held[pos:pos+n]
        cuts = [j for j in range(1,n) if pos+j in ends]+[n]
        assert len(p)==n
        key = [rng.randrange(29) for _ in range((8,13,31,n)[i])]
        yield page['page'],p,key,cuts
        pos += n


def run():
    historical,_ = known()
    fixtures = {f['id']:f for f in load('known_solutions/fixtures.json')}
    for r in historical:
        f = fixtures[r['id']]
        p,c = to_indices(f['plaintext_runes']),to_indices(f['ciphertext_runes'])
        key = f['key_indices'] or [x%29 for x in islice(prime_totients(),len(p))]
        trial = check(p,key)
        r['changed'] = [j for j,x in enumerate(c) if trial[j]!=x]
        assert set(r['changed'])<=set(r['positions'])
        r['compatible_any_stream'] = required_shifts(p,c) is not None
    tests = 0
    for k in range(29):
        out = {check(list(p),[k,(k+1)%29]) for p in product(range(29),repeat=2)}
        assert len(out)==29**2
        tests += len(out)
    for n in range(1,8):
        for key in ([0],[1,28],[0,2,5]):
            out = {check(list(p),key) for p in product([0,1,28],repeat=n)}
            assert len(out)==3**n
            tests += len(out)
    controls = []
    for i in range(4):
        total = count = doubled = 0
        for pid,p,key,e in windows(i):
            c = check(p,key)
            total += len(c)
            count += p[:-1].count(0)
            doubled += sum(x==y==0 for x,y in zip(p,p[1:]))
        controls.append(dict(runes=total,holds=count,double=doubled))
    return dict(gate_passed=True,historical=historical,toy=tests,controls=controls,
                numeric=sources()[50],new_decryptions=[])


if __name__=='__main__':
    _,files = known()
    registered('E123-hold-gate',load(PLAN),DEPS+list(files),run)
