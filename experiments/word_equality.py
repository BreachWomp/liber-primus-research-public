"""E114. Page-level equality constraints independent of the reset key."""
from collections import Counter,defaultdict
import random
import time
import numpy as np
from boundary_transfer import DEPS as PRIOR,groups,layouts,sources,inputs,registered,load
from marker_scan import AUDIT
from attack_support import training_fixtures,to_indices
from liberprimus.equality import interior,collisions,signature

PLAN = 'experiments/word_equality_plan.json'
DEPS = PRIOR+[PLAN,'src/liberprimus/equality.py','experiments/word_equality.py','known_solutions/fixtures.json']
MODES = ('exact','delta','affine')


def lp1():
    ends = {r['page']:r['canonical']['segment_ends'] for r in load(AUDIT)['pages']}
    raw = {}
    for f in training_fixtures():
        seq = to_indices(f['plaintext_runes'])
        pos = 0
        for pid in f['page_ids']:
            cuts = ends[pid]
            raw[pid] = seq[pos:pos+cuts[-1]],cuts
            pos += cuts[-1]
        assert pos==len(seq)
    return raw


def buckets(seq,ends):
    out = defaultdict(list)
    for start,w in interior(seq,ends):
        if 2<=len(w)<=8:
            out[len(w)].append((start,w))
    return out


def describe(raw):
    result = {}
    for pid,(seq,ends) in raw.items():
        stats = {}
        for length,words in buckets(seq,ends).items():
            record = dict(tokens=len(words),opportunities=len(words)*(len(words)-1)//2)
            for i,mode in enumerate(MODES):
                if length>=i+2:
                    eq = defaultdict(list)
                    for start,w in words:
                        eq[signature(w,mode)].append(start)
                    record[mode] = collisions([word for _,word in words],mode)
                    record[mode+'_matches'] = [v for v in eq.values() if len(v)>1]
            stats[length] = record
        result[pid] = stats
    return result


def control(pages,held,ends,i):
    rng = random.Random(3601114+i)
    pos = i*13000
    totals = Counter()
    for p in pages:
        length = p['rune_count']
        if not length:
            continue
        seq = held[pos:pos+length]
        assert len(seq)==length
        cuts = [j for j in range(1,length) if pos+j in ends]+[length]
        for l,words in buckets(seq,cuts).items():
            perm = list(range(29))
            rng.shuffle(perm)
            ciphers = [[],[],[]]
            for _,word in words:
                a,b = rng.randrange(1,29),rng.randrange(29)
                for j,(scale,shift) in enumerate(((1,0),(1,b),(a,b))):
                    v = [(scale*perm[x]+shift)%29 for x in word]
                    assert tuple(perm.index((y-shift)*pow(scale,-1,29)%29) for y in v)==word
                    ciphers[j].append(v)
            true = collisions([w for _,w in words])
            totals[l] += true
            for j,mode in enumerate(MODES):
                obs = collisions(ciphers[j],mode)
                assert obs>=true and (j!=0 or obs==true)
        pos += length
    return dict(by_length=totals,counts=[sum(v for l,v in totals.items() if l>=i+2) for i in range(3)])


def simulate(stats,bank,seed,deadline):
    rng = np.random.default_rng(seed)
    draws = 9999
    laws = {}
    for length in range(2,9):
        counts = Counter(tuple(w) for w in bank if len(w)==length)
        assert counts
        laws[length] = np.repeat(np.arange(len(counts)),list(counts.values()))
    samples = np.zeros((len(stats),3,draws),dtype=np.int32)
    for j,row in enumerate(stats.values()):
        for length in sorted(row):
            if time.perf_counter()>deadline:
                raise TimeoutError('Word simulation')
            n = row[length]['tokens']
            if n<2:
                continue
            left,right = np.triu_indices(n,1)
            for start in range(0,draws,256):
                x = rng.choice(laws[length],size=(min(256,draws-start),n))
                values = np.sum(x[:,left]==x[:,right],axis=1)
                samples[j,:min(3,length-1),start:start+len(x)] += values.astype(np.int32)
    tests = []
    for group,_,ids in groups():
        indices = [j for j,p in enumerate(stats) if ids is None or p in ids]
        for m,mode in enumerate(MODES):
            obs = sum(r.get(mode,0) for pid,row in stats.items() if ids is None or pid in ids
                      for r in row.values())
            vals = samples[indices,m].sum(axis=0)
            k = int((vals<=obs).sum())
            p = (k+1)/(draws+1)
            tests.append(dict(group=group,mode=mode,observed=obs,mean=float(vals.mean()),
                              lower=k,p=p,adjusted_p=min(1.,66*p),
                              histogram={int(x):int(y) for x,y in Counter(vals).items()}))
    return dict(seed=seed,tests=tests)


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    train,held,cuts = inputs()
    controls = [control(pages,held,cuts,i) for i in range(3)]
    known = lp1()
    bank = [w for seq,ends in known.values() for _,w in interior(seq,ends)]
    data,_ = layouts(pages)
    raw = {f'LP2-{n:02}':v for n,v in data.items()}
    stats = describe(raw)
    s,e = raw['LP2-35']
    alternate = describe({'LP2-35':(s,[p for p in e if p!=80])})
    tests = [simulate(stats,b,3603114+i,deadline) for i,b in enumerate((train,bank))]
    return dict(gate_passed=True,controls=controls,known=describe(known),pages=stats,
                alternate=alternate,unknown=tests,numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E114-word-equality',load(PLAN)|{'numpy':np.__version__},DEPS,run)
