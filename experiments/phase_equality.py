"""E116. Exact small-count tails for phase-dependent word resets."""
from collections import defaultdict,Counter
from itertools import product
import math
import random
import time
from word_equality import (DEPS,lp1,interior,collisions,inputs,registered,load,sources,layouts)
from liberprimus.occupancy import low_counts,combine

PLAN = 'experiments/phase_equality_plan.json'
PRIOR = 'results/E114-word-equality-1f32f3d8bd75.json'


def bins(data,clock,period):
    output = defaultdict(list)
    for n,(s,e) in data.items():
        for j,(offset,w) in enumerate(interior(s,e),1):
            if 2<=len(w)<=8:
                phase = (offset if clock=='rune' else j)%period
                output[n,len(w),phase].append(w)
    return output


def control(pages,held,ends,i):
    pos = 13000*i
    data = {}
    for p in pages:
        length = p['rune_count']
        if not length:
            continue
        data[p['page']] = (held[pos:pos+length],[j for j in range(1,length) if pos+j in ends]+[length])
        pos += length
    rng = random.Random(3601116+i)
    result = 0
    for words in bins(data,('rune','word','rune')[i],(2,7,23)[i]).values():
        key = list(range(29))
        rng.shuffle(key)
        c = [tuple(key[x] for x in w) for w in words]
        assert [tuple(key.index(y) for y in v) for v in c]==words
        assert collisions(c)==collisions(words)
        result += collisions(c)
    return result


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    train,held,cuts = inputs()
    known = [w for s,e in lp1().values() for _,w in interior(s,e)]
    dp = low_counts([1,2,3,4],7)
    for n in range(8):
        actual = [0]*3
        for trial in product(range(4),repeat=n):
            h = sum(k*(k-1)//2 for k in Counter(trial).values())
            if h<=2:
                actual[h] += math.prod(x+1 for x in trial)
        assert all(abs(u-v/10**n)<1e-12 for u,v in zip(dp[n],actual))
    controls = [control(pages,held,cuts,i) for i in range(3)]
    data,_ = layouts(pages)
    sizes = Counter()
    for (_,l,_),words in bins(data,'rune',1).items():
        sizes[l] = max(sizes[l],len(words))
    banks = []
    for bank in (train,known):
        lookup = {}
        for length,max_size in sizes.items():
            weights = list(Counter(tuple(w) for w in bank if len(w)==length).values())
            lookup[length] = low_counts(weights,max_size)
            assert all(abs(sum(row)-1)<1e-10 for row in lookup[length][:3])
        banks.append(lookup)
    records = []
    for clock in ('rune','word'):
        for period in range(1,65):
            if time.perf_counter()>deadline:
                raise TimeoutError('Phase occupancy')
            bucket = bins(data,clock,period)
            rows = [w for w in bucket.values() if len(w)>1]
            observed = sum(collisions(w) for w in rows)
            assert observed<=2
            hist = Counter((len(w[0]),len(w)) for w in rows)
            laws = []
            for lookup in banks:
                values = [1.,0.,0.]
                for (length,size),count in sorted(hist.items()):
                    for _ in range(count):
                        values = combine(values,lookup[length][size])
                p = min(1.,sum(values[:observed+1]))
                laws.append(dict(low_counts=values,tail_bound=p,adjusted_bound=min(1.,256*p)))
            records.append(dict(clock=clock,period=period,observed=observed,laws=laws,
                                buckets=[[l,n,k] for (l,n),k in sorted(hist.items())]))
    return dict(gate_passed=True,controls=controls,unknown=records,new_decryptions=[],numeric=pages[50])


if __name__=='__main__':
    registered('E116-phase-equality',load(PLAN),DEPS+[PLAN,PRIOR,'experiments/phase_equality.py',
               'src/liberprimus/occupancy.py'],run)
