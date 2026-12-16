"""Shared keyed step cipher with exact phase randomization on the training split."""
from itertools import islice
import time
import numpy as np
from transition_scan import sources, load, to_indices, registered, DEPS, ANCHOR
from heldout_language import corpus
from liberprimus.step_cipher import RULES, transform, primes

PLAN = 'experiments/step_cipher_plan.json'
CORPUS = 'experiments/fragment_benchmark_plan.json'
PRIME = np.array(list(islice(primes(),1024)))-1


def steps(seq):
    return np.diff(seq,prepend=0)%29


def score(d,rule,logp,all_offsets=False):
    marker,sign,mode,skip,b = rule
    nz = d != 0
    base = np.cumsum(nz)-1 if skip else np.arange(len(d))
    shift = sign*(base if mode=='linear' else PRIME[base])
    offsets = np.arange(28)[:,None] if all_offsets else b
    rank = (d-1+shift+offsets)%28
    plain = np.where(nz,rank+(rank>=marker),marker)
    return logp[plain[..., :-1],plain[..., 1:]].sum(axis=-1)


def tail(value,null):
    k = int((null>=value-1e-7).sum())
    return dict(observed=float(value),null=null.tolist(),exceedances=k,p=(1+k)/(1+len(null)))


def scan(data,logp,seed,draws,deadline):
    even = [steps(v) for n,v in data.items() if n%2==0]
    table = np.array([[score(d,r,logp,True) for r in RULES[::28]] for d in even])
    scores = table.sum(axis=0).ravel()
    k = int(scores.argmax())
    rule = RULES[k]
    rng = np.random.default_rng(seed)
    shifts = rng.integers(0,28,size=(draws,len(even)))
    null = []
    for start in range(0,draws,128):
        if time.perf_counter()>deadline:
            raise TimeoutError('Step search')
        block = shifts[start:start+128]
        total = np.zeros((len(block),len(RULES)//28,28))
        for page,t in enumerate(table):
            total += t.T[(block[:,page,None]+np.arange(28))%28].transpose(0,2,1)
        null.extend(total.max(axis=(1,2)))
    first = tail(scores[k],np.array(null))
    second_scores = np.zeros(draws)
    observed = 0.
    rng = np.random.default_rng(seed+1)
    records = []
    for n,c in data.items():
        if time.perf_counter()>deadline:
            raise TimeoutError('Fixed rule transfer')
        plain = transform(c,rule)
        inverse = transform(plain,rule,encrypt=True)
        assert inverse==c
        records.append(dict(page=f'LP2-{n:02}',plain=plain,inverse=inverse))
        d = steps(c)
        actual = logp[plain[:-1],plain[1:]].sum()
        assert abs(actual-score(d,rule,logp))<1e-7
        if n%2:
            observed += actual
            nz = d!=0
            values = rng.permuted(np.broadcast_to(d[nz],(draws,int(nz.sum()))),axis=1)
            for i in range(0,draws,256):
                v = values[i:i+256]
                mat = np.broadcast_to(d,(len(v),len(d))).copy()
                mat[:,nz] = v
                marker,sign,mode,skip,b = rule
                cursor = np.cumsum(nz)-1 if skip else np.arange(len(d))
                rank = (mat-1+b+sign*(cursor if mode=='linear' else PRIME[cursor]))%28
                out = np.where(nz,rank+(rank>=marker),marker)
                second_scores[i:i+len(v)] += logp[out[:,:-1],out[:,1:]].sum(axis=1)
    second = tail(observed,second_scores)
    return dict(rule=list(rule),scores=scores.tolist(),seed=seed,records=records,discovery=first,
                transfer=second,passed=max(first['p'],second['p'])<=.05)


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    train = load(CORPUS)['training_chapters']
    counts = np.full((29,29),.5)
    extra = []
    for r in corpus():
        seq = [x for w in r['words'] for x in w]
        if r['chapter'] in train:
            np.add.at(counts,(seq[:-1],seq[1:]),1)
        elif r['chapter'] in ('X','XI','XII'):
            extra.extend(seq)
    logp = np.log(counts/counts.sum(axis=1,keepdims=True))
    trials = []
    for i,rule in enumerate([(21,-1,'linear',False,4),(27,1,'prime',True,21),(28,-1,'prime',False,8)]):
        pos = i*13000
        truth = {}
        for page in pages:
            n = page['rune_count']
            if n:
                truth[page['page']] = extra[pos:pos+n]
                assert len(truth[page['page']])==n
                pos += n
        data = {n:transform(p,rule,encrypt=True) for n,p in truth.items()}
        trial = scan(data,logp,3307096+2*i,199,deadline)
        trial.update(injected=list(rule),exact=(list(rule)==trial['rule'] and
                     [r['plain'] for r in trial['records']]==list(truth.values())))
        trials.append(trial)
    gate = all(u['passed'] and u['exact'] for u in trials)
    out = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        data = {p['page']:to_indices(p['runes']) for p in pages if p['rune_count']}
        out['unknown'] = scan(data,logp,3306096,9999,deadline)
    return out


if __name__ == '__main__':
    registered('E096-step-cipher',load(PLAN)|{'numpy':np.__version__},DEPS+
               list(load(ANCHOR)['anchors']['files'])+[PLAN,CORPUS,'experiments/step_cipher.py',
                'experiments/heldout_language.py','src/liberprimus/step_cipher.py',
                'src/liberprimus/word_model.py','sources/emerson_manifest.json',
                'data/raw/gutenberg/pg2944.txt'],run)
