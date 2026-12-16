"""E147. Repeated substrings without separators or independence within pages."""
import random
from collections import Counter, defaultdict
from plain_distinct import DEPS as PRIOR, load, registered, inputs, sources, windows, groups, lp1

PLAN = 'experiments/plain_stream_plan.json'
GATE = 'results/E146-plain-distinct-fbd8997bad91.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/plain_stream.py']


def matches(seq,length):
    hits = defaultdict(list)
    for i in range(len(seq)-length+1):
        hits[tuple(seq[i:i+length])].append(i)
    return [v for v in hits.values() if len(v)>1]


def excess(hits):
    return sum(len(v)-1 for v in hits)


def inspect(seq,length,m,record=False):
    diffs = [(b-a)%29 for a,b in zip(seq,seq[1:])]
    raw = matches(seq[m:],length-m)
    step = matches(diffs[m-1:],length-m)
    row = dict(n=max(0,len(seq)-length+1),raw=excess(raw),step=excess(step))
    row['cap'] = max(row['raw'],row['step'])
    if record:
        row.update(raw_positions=raw,step_positions=step)
    return row


def counts(total,pairs,n,length):
    # A hit at i counts iff its nearest preceding match is also in the window.
    change = [0]*(total-n+2)
    for prev,i in pairs:
        lo,hi = max(0,i+length-n),min(prev,total-n)
        if lo<=hi:
            change[lo] += 1
            change[hi+1] -= 1
    out = []
    x = 0
    for v in change[:-1]:
        x += v
        out.append(x)
    return out


def pairs_for(seq,length):
    return [(x,y) for hits in matches(seq,length) for x,y in zip(hits,hits[1:])]


def tail(rows,laws,pids):
    cap = sum(rows[i]['cap'] for i in pids)
    acc = Counter({0:1})
    denom = 1
    for pid in pids:
        dist = laws[pid]
        denom *= dist.total()
        new = Counter()
        for x,a in acc.items():
            for y,b in dist.items():
                if x+y<=cap:
                    new[x+y] += a*b
        acc = new
    p = acc.total()/denom
    return dict(cap=cap,lower=p,adjusted=min(1.,44*p),
                minimum=sum(min(laws[i]) for i in pids),zero_support=not acc)


def check(pages,length,m,rng,bulk,start):
    actual = cap = 0
    for pid,p,_,_ in pages:
        key = {}
        z = [0]*m
        c = []
        for x in p:
            k = key.setdefault(tuple(z[-m:]),rng.randrange(29))
            offset = c[-1] if c and pid%2 else 0
            c.append((offset+x-k)%29)
            z.append(x)
        dec = [0]*m
        for j,y in enumerate(c):
            dec.append((y-(c[j-1] if j and pid%2 else 0)+key[tuple(dec[-m:])])%29)
        assert dec[m:]==p
        hits = excess(matches(p,length))
        row = inspect(c,length,m)
        assert hits==bulk[len(p)][start] and hits<=row['step' if pid%2 else 'raw']
        actual += hits
        cap += row['cap']
        start += len(p)
    return [actual,cap]


def run():
    assert load(GATE)['gate_passed']
    cfg = load(PLAN)
    rng = random.Random(cfg['seed'])
    _,held,_ = inputs()
    samples = [list(windows(i)) for i in range(4)]
    sizes = {pid:len(p) for pid,p,_,_ in samples[0]}
    known = lp1()
    tests = []
    for length,m in cfg['cases_L_m']:
        toy = [0]*10+[1,2,3]*9+[0]*9
        for n in range(1,len(toy)+1):
            assert counts(len(toy),pairs_for(toy,length),n,length)==[
                excess(matches(toy[i:i+n],length)) for i in range(len(toy)-n+1)]
        pairs = pairs_for(held,length)
        bulk = {n:counts(len(held),pairs,n,length) for n in set(sizes.values())}
        ctrl = [check(sample,length,m,rng,bulk,start)
                for sample,start in zip(samples,[271,13480,26530,40111])]
        laws = {pid:Counter(bulk[n]) for pid,n in sizes.items()}
        tests.append(dict(length=length,depth=m,controls=ctrl,laws=laws,
                          lp1={k:excess(matches(v,length)) for k,(v,_) in known.items()}))
        del bulk
    pages = sources()
    from attack_support import to_indices
    for test in tests:
        length,m = test['length'],test['depth']
        rows = {p['page']:inspect(to_indices(p['runes']),length,m,length==5)
                for p in pages if p['rune_count']}
        assert set(rows)==set(sizes)
        test['rows'] = rows
        test['cases'] = {name:tail(rows,test['laws'],[i for i in rows if ids is None or f'LP2-{i:02}' in ids])
                         for name,_,ids in groups()}
    return dict(gate_passed=True,tests=tests,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E147-plain-stream',load(PLAN),DEPS,run)
