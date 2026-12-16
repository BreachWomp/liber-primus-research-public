"""E117. Distribution-free capacity of a phase-dependent word map."""
from collections import Counter
import time
from phase_equality import (DEPS,lp1,interior,inputs,registered,load,sources,layouts,bins,
                            PLAN as PREV,PRIOR)

PLAN = 'experiments/phase_capacity_plan.json'


def top(items):
    counts = Counter(items)
    return sum(counts.values()),[sum(k for w,k in counts.most_common(r)) for r in (1,5)]


def mass(words):
    return [top(tuple(w) for w in words if len(w)==l) for l in (2,3)]


def benchmark(data,deadline,control):
    words = [w for seq,ends in data.values() for _,w in interior(seq,ends)]
    counts = mass(words)
    output = []
    for clock in ('rune','word'):
        for period in range(1,65):
            if time.perf_counter()>deadline:
                raise TimeoutError('Capacity')
            groups = bins(data,clock,period)
            pairs = 0
            bounds = [[0,0],[0,0]]
            for (page,l,phase),items in groups.items():
                c = Counter(items)
                if control:
                    shift = 1+(page+phase+l)%28
                    ciphertext = [tuple((x+shift)%29 for x in w) for w in items]
                    assert [tuple((x-shift)%29 for x in w) for w in ciphertext]==items
                    assert sorted(c.values())==sorted(Counter(ciphertext).values())
                pairs += sum(n*(n-1)//2 for n in c.values())
                if l in (2,3):
                    v = sorted(c.values(),reverse=True)
                    bounds[l-2][0] += v[0]
                    bounds[l-2][1] += sum(v[:5])
            if control:
                assert all(bounds[j][k]>=counts[j][1][k] for j in (0,1) for k in (0,1))
            output.append(dict(clock=clock,period=period,pairs=pairs,capacity=bounds))
    return dict(masses=counts,profile=output)


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    train,held,cuts = inputs()
    tests = []
    for pos in (0,13000,26000):
        data = {}
        for page in pages:
            l = page['rune_count']
            if l:
                data[page['page']] = (held[pos:pos+l],[j for j in range(1,l) if pos+j in cuts]+[l])
                pos += l
        tests.append(benchmark(data,deadline,True))
    tests.append(benchmark(dict(enumerate(lp1().values())),deadline,True))
    raw,_ = layouts(pages)
    primary = benchmark(raw,deadline,False)
    s,e = raw[35]
    raw[35] = s,[j for j in e if j!=80]
    return dict(controls=tests,gate_passed=True,train=mass(train),unknown=primary,
                alternate=benchmark(raw,deadline,False),numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E117-phase-capacity',load(PLAN),DEPS+[PREV,PRIOR,PLAN,
               'experiments/phase_equality.py','src/liberprimus/occupancy.py','experiments/phase_capacity.py'],run)
