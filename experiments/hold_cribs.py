"""E126. Exhaustive placement bounds from the successor of encrypted F."""
from math import comb
from collections import Counter
from marker_scan import corpus,CORPUS
from word_equality import lp1,interior,layouts
from hold_gate import registered,inputs,sources,load,hold_transform,required_shifts,windows,DEPS as PRIOR
from attack_support import to_runes

PLAN = 'experiments/hold_cribs_plan.json'
GATE = 'results/E123-hold-gate-6d8cc977047c.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/hold_cribs.py']
PHRASES = {'OF THE':((3,0),(2,18)),'OF A':((3,0),(24,)),'FOR':((0,3,4),)}


def samples(words,phrase):
    for i in range(len(words)-len(phrase)+1):
        block = words[i:i+len(phrase)]
        if all(len(w)==len(x) for (_,w),x in zip(block,phrase)):
            yield block[0][0],tuple(w for j,w in block)


def freq(groups,phrase):
    m = n = 0
    for words in groups:
        for i,block in samples(words,phrase):
            n += 1
            m += block==phrase
    return [m,n]


def points(data,phrase,truth=None):
    target = sum(phrase,())
    j = target.index(0)
    hits = []
    slots = 0
    law = [1.]
    planted = 0
    for pid,(s,e) in data.items():
        delta = [(b-a)%29 for a,b in zip(s,s[1:])]
        n = len(delta)-delta.count(0)
        k = delta.count(target[j+1])
        used = 0
        for i,block in samples(interior(s,e),phrase):
            slots += 1
            used += int(delta[i+j]!=0)
            values = sum(block,())
            key = required_shifts(target,values)
            assert (key is not None)==(delta[i+j]==target[j+1])
            if truth is not None and tuple(truth[pid][i:i+len(target)])==target:
                assert key
                planted += 1
            if key:
                assert hold_transform(target,key,decrypt=False)[0]==list(values)
                hits.append(dict(page=pid,start=i,cipher=to_runes(values),key=key))
        local = [comb(k,r)*comb(n-k,used-r)/comb(n,used) for r in range(used+1)]
        out = [0.]*(len(law)+used)
        for a,p in enumerate(law):
            for b,q in enumerate(local):
                out[a+b] += p*q
        law = out
    assert abs(sum(law)-1)<1e-8
    return dict(slots=slots,hits=hits,planted=planted,mean=sum(i*p for i,p in enumerate(law)),
                upper=sum(law[len(hits):]))


def run():
    assert load(GATE)['gate_passed']
    controls = []
    for i in range(4):
        data,truth = {},{}
        for pid,p,key,e in windows(i):
            data[pid] = hold_transform(p,key,repeat=True,decrypt=False)[0],e
            truth[pid] = p
        controls.append({name:points(data,w,truth) for name,w in PHRASES.items()})
    assert all(sum(r[name]['planted'] for r in controls)>0 for name in PHRASES)
    train = load(CORPUS)['training_chapters']
    banks = [[list(enumerate(r['words'])) for r in corpus() if r['chapter'] in train],
             [interior(s,e) for s,e in lp1().values()]]
    pages = sources()
    raw,_ = layouts(pages)
    cases = {}
    for name,w in PHRASES.items():
        rec = points(raw,w)
        n = rec['slots']
        models = [freq(groups,w) for groups in banks]
        rec['banks'] = models
        rec['lower'] = [sum(comb(n,k)*a**k*(b-a)**(n-k) for k in range(len(rec['hits'])+1))/b**n
                        for a,b in models]
        rec['lp1'] = {pid:freq([interior(s,e)],w) for pid,(s,e) in lp1().items()}
        cases[name] = rec
    s,e = raw[35]
    raw[35] = s,[j for j in e if j!=80]
    return dict(gate_passed=True,controls=controls,cases=cases,numeric=pages[50],new_decryptions=[],
                alternate={name:points(raw,w) for name,w in PHRASES.items()})


if __name__=='__main__':
    registered('E126-hold-cribs',load(PLAN),DEPS,run)
