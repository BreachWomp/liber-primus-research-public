"""E099. Profile all 29 offsets per slot, per unit multiplier, without key enumeration."""
import random
import time
import numpy as np
from marker_scan import (DEPS,inputs,sources,layouts,registered,load,positions,probabilities,
                         control_pages,transform)
from liberprimus.word_position import slot, stream, apply

PLAN = 'experiments/word_position_plan.json'
KINDS = ('start','end','cell')
SYMBOL = (np.arange(1,29)[:,None,None]*np.arange(29)[None,None,:]+np.arange(29)[None,:,None])%29


def formula(cells,kind):
    keys = sorted({slot(c,kind) for c in cells})
    return keys,np.array([keys.index(slot(c,kind)) for c in cells])


def table(ids,symbols,lookup):
    size = symbols.shape[0]
    length = len(lookup)
    offsets = 29*(np.arange(size)[:,None]*length+ids)
    hist = np.bincount((symbols+offsets).ravel(),minlength=size*length*29)
    return np.einsum('bcx,cakx->bcak',hist.reshape(size,length,29),lookup,optimize=False)


def profile(full,groups):
    if len(set(groups))==len(groups):
        totals = full
    else:
        totals = np.zeros((len(full),int(groups.max())+1,28,29))
        for i,k in enumerate(groups):
            totals[:,k] += full[:,i]
    values = totals.max(axis=3).sum(axis=1)
    return values,totals


def tail(score,null):
    k = sum(x>=score-1e-7 for x in null)
    p = (k+1)/(len(null)+1)
    return dict(score=score,null=null,exceedances=k,p=p,adjusted_p=min(1.,6*p))


def analyze(data,mode,kinds,model,draws,seed,deadline):
    cells = sorted({c for seq,ends in data.values() for c in positions(seq,ends)})
    assert 0<len(cells)<=1024
    idx = {c:i for i,c in enumerate(cells)}
    logs = np.log([model.get(c,model[None]) for c in cells])
    lookup = np.ascontiguousarray(logs[:,SYMBOL])
    formulas = {kind:formula(cells,kind) for kind in kinds}
    pages = []
    for n,(seq,ends) in sorted(data.items()):
        ids = np.array([idx[c] for c in positions(seq,ends)])
        pages.append((n,np.array(stream(seq,mode)),ids))
    even = [(x,ids) for n,x,ids in pages if n%2==0]
    ids = np.concatenate([ids for x,ids in even])
    arrays = np.concatenate([x for x,_ in even])
    raw = table(ids,arrays[None],lookup)
    rng = np.random.default_rng(seed)
    shifts = np.column_stack([rng.integers(len(x),size=draws) for x,_ in even])
    nulls = {kind:[] for kind in kinds}
    for i in range(0,draws,16):
        if time.perf_counter()>deadline:
            raise TimeoutError('Word position scan')
        rotated = np.concatenate([x[(np.arange(len(x))+shifts[i:i+16,j,None])%len(x)]
                                  for j,(x,_) in enumerate(even)],axis=1)
        full = table(ids,rotated,lookup)
        for kind in kinds:
            values,_ = profile(full,formulas[kind][1])
            nulls[kind].extend(values.max(axis=1).tolist())
    output = []
    for kind in kinds:
        names,groups = formulas[kind]
        values,totals = profile(raw,groups)
        a = int(np.flatnonzero(values[0]>=values.max()-1e-8)[0])+1
        slab = totals[0,:,a-1]
        key = (slab>=slab.max(axis=1,keepdims=True)-1e-8).argmax(axis=1)
        mapping = dict(zip(names,key.tolist()))
        missing = sorted(set(range(len(names)))-set(groups[ids].tolist()))
        first = tail(float(values[0,a-1]),nulls[kind])
        rng = np.random.default_rng(seed+1)
        observed = [0.,0.]
        draws_odd = np.zeros(draws)
        records = []
        for n,x,labels in pages:
            cipher,ends = data[n]
            plain = apply(cipher,ends,mode,kind,a,mapping)
            inverse = apply(plain,ends,mode,kind,a,mapping,encrypt=True)
            assert inverse==cipher
            observed[n%2] += float(logs[labels,plain].sum())
            records.append(dict(page=f'LP2-{n:02}',plain=plain,inverse=inverse))
            if n%2:
                rot = (np.arange(len(x))[:,None]+np.arange(len(x)))%len(x)
                scores = logs[labels,(a*x[rot]+key[groups[labels]])%29].sum(axis=1)
                draws_odd += scores[rng.integers(len(x),size=draws)]
        assert abs(observed[0]-first['score'])<1e-7
        second = tail(observed[1],draws_odd.tolist())
        output.append(dict(mode=mode,kind=kind,a=a,key=key.tolist(),slots=names,unseen=missing,
                           seed=seed,records=records,discovery=first,transfer=second,
                           passed=max(first['adjusted_p'],second['adjusted_p'])<=.05))
    return output


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    words,plain,ends = inputs()
    model = probabilities(words)
    trials = []
    for i in range(6):
        mode,kind = ('C','D')[i//3],KINDS[i%3]
        raw = control_pages(pages,plain,ends,(i%3)*13000,21)
        truth = {n:transform(c,(21,1,'prime',True,11)) for n,(c,_) in raw.items()}
        names = sorted({slot(cell,kind) for c,cuts in raw.values() for cell in positions(c,cuts)})
        rng = random.Random(3401099+i)
        a = rng.randrange(1,29)
        key = {name:rng.randrange(29) for name in names}
        data = {n:(apply(truth[n],cuts,mode,kind,a,key,encrypt=True),cuts) for n,(_,cuts) in raw.items()}
        t, = analyze(data,mode,[kind],model,199,3402099+2*i,deadline)
        hits = [u==v for row in t['records'] if (n:=int(row['page'][-2:]))%2
                for u,v in zip(row['plain'],truth[n],strict=True)]
        t.update(injected_a=a,injected_offsets=list(key.values()),accuracy=sum(hits)/len(hits))
        trials.append(t)
    gate = all(t['a']==t['injected_a'] and t['accuracy']>=.9 and t['passed'] for t in trials)
    out = dict(controls=trials,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        data,_ = layouts(pages)
        out['unknown'] = [t for mode in ('C','D') for t in
                          analyze(data,mode,KINDS,model,999,3403099,deadline)]
    return out


if __name__=='__main__':
    registered('E099-word-position',load(PLAN)|{'numpy':np.__version__},
               DEPS+[PLAN,'src/liberprimus/word_position.py','experiments/word_position.py'],run)
