"""Separate scalar checks of the short-word test and fixed-stream transfer."""
from collections import Counter
import itertools
import json
import math
import random
import time
import numpy as np
from verify_terminated_benchmark import ROOT, sha, load, to_indices, corpus, tokenize


def completed(stage):
    with (ROOT/'experiment_log.jsonl').open(encoding='utf-8') as stream:
        events = [json.loads(line) for line in stream if stage+'-' in line]
    event, = [e for e in events if e['experiment'].startswith(stage+'-') and e['status']=='completed']
    assert sha(event['output'])==event['output_sha256']
    for path, digest in event['input_dependencies'].items():
        assert sha(path)==digest
    return load(event['output'])


def verify_short(data, training, pages, rows, deadline):
    freq = Counter(tuple((y-x)%29 for x,y in zip(w,w[1:])) for w in training if len(w) in (2,3))
    totals = Counter(len(w) for w in training)
    weights = {}
    for n in (1,2):
        for d in itertools.product(range(29),repeat=n):
            weights[d] = math.log((2*freq[d]+1)/(2*totals[n+1]+29**n))+n*math.log(29)
    old = completed('E087')['cases'][::2]
    base = next(r for r in completed('E088')['cases'] if r['page']=='LP2-25')
    assert base['winner']==[0,11,27] and base['tie_count']==1
    total = 0
    assert len(data['controls'])==18
    for i, t in enumerate(data['controls']+[data['target']]):
        c, ends = t['cipher'], t['ends']
        if i<6 or i==18:
            source = old[i] if i<6 else base
            assert all(t[k]==source[k] for k in ('cipher','ends','winner'))
        else:
            assert t['winner']==[0,11,27]
            row = [r for r in rows if r['chapter']==('X','XI','XII')[i%3]
                   and sum(map(len,r['words']))>=760][6+(i-6)//3]
            assert t['source_character_range']==row['source_character_range']
            rng = random.Random(3305089+i-6)
            pos=0
            for j,w in enumerate(row['words']):
                k=rng.randrange(29)
                assert [(11*x+27*u+k)%29 for u,x in enumerate(c[pos:ends[j]])]==list(w)
                pos=ends[j]
                if pos>=600:
                    break
            assert pos==len(c)
        mode,a,b = t['winner']
        assert mode==0
        spans = [[ends[j-1],ends[j]] for j in range(1,len(ends)-1) if ends[j]-ends[j-1] in (2,3)]
        assert spans==t['spans'] and len(spans)==t['count']
        slots=[j for lo,hi in spans for j in range(lo,hi)]
        def score(text):
            val=0.
            for lo,hi in spans:
                p=[(x*a+b*j)%29 for j,x in enumerate(text[lo:hi])]
                val+=weights[tuple((y-x)%29 for x,y in zip(p,p[1:]))]
            return val
        assert abs(score(c)-t['score'])<1e-9
        seed=3307089 if i==18 else 3306089+i
        assert t['seed']==seed
        rng=random.Random(seed)
        eq=lambda text:sum(x==y for x,y in zip(text,text[1:]))
        doubles=eq(c)
        accepted=0
        for attempt in range(t['proposals']):
            assert time.perf_counter()<deadline
            perm=slots[:]
            rng.shuffle(perm)
            copy=c[:]
            for j,u in zip(slots,perm):
                copy[j]=c[u]
            if eq(copy)==doubles:
                assert abs(score(copy)-t['null_scores'][accepted])<1e-9
                accepted+=1
                last=attempt
        assert last==t['proposals']-1 and accepted==len(t['null_scores'])==(9999 if i==18 else 199)
        assert t['exceedances']==sum(s>=t['score']-1e-12 for s in t['null_scores'])
        assert t['raw_p']==(t['exceedances']+1)/(accepted+1)
        total+=accepted
    assert data['passed']==sum(r['exceedances']<=9 for r in data['controls'][6:])==12
    assert data['target']['adjusted_p']==min(1.,55*data['target']['raw_p'])
    return total


def ref_fit(c, logs):
    scores=np.stack([logs[(c-k)%29].sum(axis=0) for k in range(29)])
    best=scores.max(axis=0)
    key=(scores>=best-1e-12).argmax(axis=0)
    return float(best.sum()),key.tolist(),best-np.sort(scores,axis=0)[-2]


def main():
    tick=time.perf_counter()
    rows=corpus()
    raw=(ROOT/'data/raw/gutenberg/pg2944.txt').read_bytes().decode('utf-8-sig')
    train, held=[],[]
    for row in rows:
        a,b=row['source_character_range']
        words=tokenize(raw[a:b])[0]
        if row['chapter'] in ('X','XI','XII'):
            held.extend(x for w in words for x in w)
        elif row['chapter']!='II':
            train.extend(words)
    pages={p['id']:p for p in load('transcriptions/pages.json') if p['edition']=='LP2' and p['page']<56}
    checked=verify_short(completed('E089'),train,pages,rows,tick+180)
    data=completed('E090')
    extra=completed('E091')
    freq=Counter(x for w in train for x in w)
    assert data['counts']==[freq[j] for j in range(29)]
    logs=np.array([math.log((freq[j]+.5)/(sum(freq.values())+14.5)) for j in range(29)])
    ids=[k for k,p in pages.items() if p['rune_count']>=200]
    assert data['pages']==ids and data['excluded']==[p for k,p in pages.items() if k not in ids]
    groups={'global':list(range(46))}
    for group in load('experiments/section_plan.json')['sections']:
        indices=[ids.index(k) for k in group['page_ids'] if k in ids]
        if len(indices)>=3:
            groups[group['id']]=indices
    direct=sampled=0
    assert len(data['controls'])==len(extra['controls'])==4
    assert extra['pages']==['LP2-49','LP2-51','LP2-53','LP2-55']
    assert extra['sizes']==[pages[k]['rune_count'] for k in extra['pages']]
    for i in range(5):
        if i<4:
            rng=random.Random(3301090+i)
            key=[rng.randrange(29) for _ in range(200)]
            assert key==data['controls'][i]['injected']
            c=(np.array(held[i*10000:i*10000+9200]).reshape(46,200)+key)%29
            runs=data['controls'][i]['runs']
        else:
            c=np.array([to_indices(pages[k]['runes'])[:200] for k in ids])
            runs=data['unknown']
        assert [r['group'] for r in runs]==(list(groups) if i in (0,4) else ['global'])
        draws=9999 if i==4 else 199
        rotations=np.random.Generator(np.random.PCG64(3303090 if i==4 else 3302090+i)).integers(0,200,(draws,46))
        for r in runs:
            indices=groups[r['group']]
            assert indices==r['indices']
            x=c[indices]
            observed,chosen,margin=ref_fit(x,logs)
            assert chosen==r['key'] and abs(observed-r['score'])<1e-8
            assert max(abs(margin-r['margins']))<1e-8
            assert np.array_equal((np.array(r['plain'])+chosen)%29,x)
            direct+=1
            if i<4:
                assert sum(a==b for a,b in zip(chosen,key))==r['key_correct']
            assert len(r['nulls'])==draws
            for rep in (0,draws//2,draws-1):
                rotated=np.stack([np.roll(c[j],-rotations[rep,j]) for j in indices])
                assert abs(ref_fit(rotated,logs)[0]-r['nulls'][rep])<1e-8
                sampled+=1
            assert r['exceedances']==sum(v>=observed-1e-8 for v in r['nulls'])
            assert r['raw_p']==(1+r['exceedances'])/(1+draws)
            assert r['adjusted_p']==min(1.,len(runs)*r['raw_p'])
        branch=extra['target'] if i==4 else extra['controls'][i]
        assert branch['key']==ref_fit(c[groups['LP2-40_55']],logs)[1]
        scores=[]
        offset=10000*i+9200
        correct=0
        for page,r in zip(extra['pages'],branch['rows'],strict=True):
            n=pages[page]['rune_count']
            text=r['cipher']
            if i==4:
                assert text==to_indices(pages[page]['runes'])
            else:
                true=held[offset:offset+n]
                offset+=n
                assert [(x-k)%29 for x,k in zip(text,key)]==true
                correct+=sum(x==y for x,y in zip(true,r['plain']))
            assert [(x+k)%29 for x,k in zip(r['plain'],branch['key'])]==text
            vector=np.array([logs[(np.roll(text,-s)-branch['key'][:n])%29].sum() for s in range(n)])
            assert max(abs(vector-r['scores']))<1e-8
            scores.append(vector)
        if i<4:
            assert correct==branch['correct'] and correct>=.6*sum(extra['sizes'])
        a,b,d,e=scores
        left=np.sort(np.add.outer(a,d).ravel())
        right=np.add.outer(b,e).ravel()
        threshold=sum(x[0] for x in scores)
        assert abs(threshold-branch['observed'])<1e-8
        count=int(np.sum(len(left)-np.searchsorted(left,threshold-1e-8-right)))
        assert count==branch['exceedances'] and len(left)*len(right)==branch['rotations']
        assert branch['raw_p']==count/branch['rotations']
        assert branch['sensitivity_p']==min(1.,10*branch['raw_p'])
        assert time.perf_counter()-tick<180
    result=dict(short_null_scores_replayed=checked,stream_fits_replayed=direct,
                stream_null_fits_sampled=sampled,stream_null_check='First, middle and last draw per test. All tail counts recomputed.',
                transfer_exact_distributions=5,transfer_rotations_per_case=extra['target']['rotations'],
                verifier_sha256=sha('scripts/verify_phase32_followups.py'),seconds=time.perf_counter()-tick)
    with (ROOT/'results/phase32_followups_validation.json').open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
    print(result)


if __name__=='__main__':
    main()
