"""E125. Exact fixed-key decryption, prefix selection and suffix prediction."""
from collections import Counter
import time
import numpy as np
from word_equality import layouts
from hold_gate import registered, load, sources, inputs, hold_transform, windows, DEPS as PRIOR
from attack_support import digest, key_catalog, stream_catalog, training_fixtures, to_runes, transliterate

PLAN = 'experiments/hold_keys_plan.json'
GATE = 'results/E123-hold-gate-6d8cc977047c.json'
REFS = {r for f in training_fixtures() for r in f['source_refs'] if r.startswith('relikd:pages/solved_')}
FILES = {f['local_path']:f['sha256'] for f in load('sources/manifest.json')['files'] if f['id'] in REFS}
DEPS = PRIOR+[PLAN,GATE,'experiments/hold_keys.py']+list(FILES)


def catalog(n):
    assert len(REFS)==len(FILES) and all(digest(k)==v for k,v in FILES.items())
    keys = []
    labels = []
    cycles = key_catalog()
    assert len(cycles)==381
    for i,r in enumerate(cycles):
        w = r['indices']
        for j in range(len(w)):
            v = w[j:]+w[:j]
            keys.append((v*(1+n//len(w)))[:n])
            labels.append(('cycle',i,j))
    for name,w in stream_catalog(n+256).items():
        for j in range(256):
            keys.append(w[j:j+n])
            labels.append((name,None,j))
    arr = np.array(keys,dtype=np.int32)%29
    return (np.stack((arr,-arr),axis=1).reshape(-1,n)%29).astype(np.int16),labels


def language():
    train = inputs()[0]
    freq = np.full(29,.5)
    trans = np.zeros((29,29))
    start = np.full(29,.5)
    for w in train:
        start[w[0]] += 1
        for x in w:
            freq[x] += 1
        for x,y in zip(w,w[1:]):
            trans[x,y] += 1
    trans += 5*freq/freq.sum()
    return np.log(np.vstack((trans/trans.sum(axis=1,keepdims=True),start/start.sum())))


def decode(values,ends,keys,lp,cursor):
    rows = np.arange(max(len(keys),len(values)))
    total = np.zeros(len(rows))
    prev = 29
    for i,x in enumerate(values.T):
        y = (x-keys[rows if len(keys)>1 else 0,cursor])%29
        total += lp[29 if i in ends else prev,y]
        cursor = cursor+(y!=0).astype(np.int32)
        prev = y
    return total,cursor


def test(c,e,keys,labels,lp,draws,seed,deadline):
    if time.perf_counter()>deadline:
        raise TimeoutError('Held-key transfer')
    split = next(j for j in e if j*5>=3*len(c))
    assert split<len(c)
    train,index = decode(np.array([c[:split]]),set(e),keys,lp,0)
    win = int(np.argmax(train))
    key = keys[win,:len(c)].astype(int).tolist()
    plain,end = hold_transform(c,key)
    assert hold_transform(plain,key,decrypt=False)==(c,end)
    assert int(index[win])==sum(x!=0 for x in plain[:split])
    delta = np.diff(c[split-1:])%29
    rng = np.random.default_rng(seed)
    ds = np.tile(delta,(draws+1,1))
    use = delta!=0
    ds[1:,use] = rng.permuted(ds[1:,use],axis=1)
    suffix = (c[split-1]+np.cumsum(ds,axis=1))%29
    scores,final = decode(suffix,{j-split for j in e},keys[[win]],lp,int(index[win]))
    assert end==final[0]
    high = int((scores[1:]>=scores[0]-1e-8).sum())
    return dict(seed=seed,n=len(c),split=split,cursor=int(index[win]),end=end,
                recipe=labels[win//2]+(1 if win%2==0 else -1,),index=win,
                key=key,plaintext_runes=to_runes(plain),transliteration=transliterate(plain),
                train=float(train[win]),test=float(scores[0]),exceed=high,
                p=(1+high)/(1+draws),null=scores[1:].tolist())


def run():
    assert load(GATE)['gate_passed']
    deadline = time.perf_counter()+177
    pages = sources()
    keys,labels = catalog(max(p['rune_count'] for p in pages))
    lp = language()
    fs = [r['key_indices'] for r in load('known_solutions/fixtures.json') if r['skip_positions']]
    streams = stream_catalog(600)
    spec = [(0,0,fs[0],1),(0,1,fs[1],1),(0,2,streams['prime_totient'][51:],-1),
            (0,3,streams['integer_totient'][127:],1),(2,49,fs[0],-1),(3,19,streams['prime'][200:],-1)]
    examples = {i:{j:(p,e) for j,p,k,e in windows(i)} for i in [0,2,3]}
    controls = []
    for i,(w,j,k,sign) in enumerate(spec):
        p,e = examples[w][j]
        c,_ = hold_transform(p,[(sign*x)%29 for x in k],decrypt=False,repeat=True)
        record = test(c,e,keys,labels,lp,399,3812500+i,deadline)
        record['exact'] = record['plaintext_runes']==to_runes(p)
        controls.append(record)
    gate = all(r['exact'] for r in controls) and sum(r['p']<=.05 for r in controls)>=4
    out = dict(gate_passed=gate,controls=controls,recipes=len(keys),numeric=pages[50],new_decryptions=[])
    if gate:
        data,_ = layouts(pages)
        trials = {pid:test(c,e,keys,labels,lp,4999,3812600+pid,deadline) for pid,(c,e) in data.items()}
        observed = sum(t['test'] for t in trials.values())
        null = np.sum([t['null'] for t in trials.values()],axis=0)
        out['unknown'] = dict(pages=trials,pooled=observed,mean=float(null.mean()),
                              p=(1+int(np.sum(null>=observed-1e-8)))/5000)
    return out


if __name__=='__main__':
    registered('E125-hold-keys',load(PLAN)|{'numpy':np.__version__},DEPS,run)
