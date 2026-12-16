"""E103. Conditional attack on nonzero steps, with zero locations held fixed."""
import random
import time
import numpy as np
from marker_scan import DEPS,inputs,sources,registered,load,to_indices
from liberprimus.reverse_marker import UNITS,cursors,crypt

PLAN = 'experiments/reverse_marker_plan.json'
TRAIN = (16,18,19,20,22)
TEST = (15,17,21)


def matrices(data,ids,draws,seed):
    rng = np.random.default_rng(seed)
    cols = []
    pointers = [[] for _ in range(4)]
    for n in ids:
        c = data[n]
        delta = [(u-v)%29 for u,v in zip(c,c[1:])]
        x = np.array([v-1 for v in delta if v])
        cols.append(np.vstack((x,rng.permuted(np.broadcast_to(x,(draws,len(x))),axis=1))))
        for mode in range(4):
            pointers[mode].extend(j for j,v in zip(cursors(delta,mode),delta) if v)
    return np.hstack(cols),np.array(pointers)


def optimize(x,positions,table,deadline):
    result = []
    best = None
    for start in range(0,len(x),32):
        if time.perf_counter()>deadline:
            raise TimeoutError('Reverse marker')
        rows = x[start:start+32]
        size = len(rows)
        maxima = np.full(size,-np.inf)
        for mode in range(4):
            for period in range(1,17):
                bins = (np.arange(size)[:,None]*period+positions[mode]%period)*28+rows
                counts = np.bincount(bins.ravel(),minlength=size*period*28).reshape(-1,28)
                scores = (counts@table).reshape(size,period,12,28)
                partial = scores.max(axis=3)
                total = partial.sum(axis=1)
                maxima = np.maximum(maxima,total.max(axis=1))
                if start==0:
                    j = int(np.flatnonzero(total[0]>=total[0].max()-1e-8)[0])
                    value = float(total[0,j])
                    if best is None or value>best['score']+1e-8:
                        key = (scores[0,:,j]>=partial[0,:,j,None]-1e-8).argmax(axis=1).tolist()
                        best = dict(score=value,mode=mode,a=UNITS[j],period=period,key=key)
        result.extend(maxima.tolist())
    return best,result


def tail(scores):
    count = sum(x>=scores[0]-1e-7 for x in scores[1:])
    return dict(observed=scores[0],null=scores[1:],exceedances=count,p=(count+1)/len(scores))


def analyze(data,lp,draws,seed,deadline):
    x,idx = matrices(data,TRAIN,draws,seed)
    table = lp[(np.arange(28)[:,None,None]*np.array(UNITS)[None,:,None]+np.arange(28))%28]
    best,totals = optimize(x,idx,table.reshape(28,-1),deadline)
    first = tail(totals)
    y,pointers = matrices(data,TEST,draws,seed+1)
    mode,a,key = best['mode'],best['a'],best['key']
    pred = (a*y+np.array(key)[pointers[mode]%len(key)])%28
    second = tail(lp[pred].sum(axis=1).tolist())
    records = []
    for n,c in sorted(data.items()):
        p = crypt(c,mode,a,key)
        assert crypt(p,mode,a,key,anchor=c[-1])==c
        records.append(dict(page=f'LP2-{n:02}',cipher=c,plain=p,anchor=c[-1],training=n in TRAIN))
    for group,r in ((True,first),(False,second)):
        score = sum(float(lp[x]) for t in records if t['training']==group for x in t['plain'] if x!=28)
        assert abs(score-r['observed'])<1e-7
    return dict(best=best,seed=seed,records=records,discovery=first,transfer=second,
                passed=max(first['p'],second['p'])<=.05,scored=[x.shape[1],y.shape[1]])


def run():
    deadline = time.perf_counter()+177
    pages = sources()
    words,plain,_ = inputs()
    counts = np.bincount([x for w in words for x in w],minlength=29)[:28]+.5
    lp = np.log(counts/counts.sum())
    controls = []
    for i,a in enumerate((1,5,11,27)):
        rng = random.Random(3401103+i)
        key = [rng.randrange(28) for _ in range(16)]
        pos = 13000*i
        truth,data = {},{}
        for n in range(15,23):
            size = pages[n]['rune_count']-1
            truth[n] = plain[pos:pos+size]
            pos += size
            data[n] = crypt(truth[n],i,a,key,anchor=rng.randrange(29))
        t = analyze(data,lp,99,3402103+2*i,deadline)
        b = t['best']
        t['exact'] = (b['a']==a and b['mode']==i and b['key']==key and
                      [r['plain'] for r in t['records']]==list(truth.values()))
        t.update(injected=dict(mode=i,a=a,key=key))
        controls.append(t)
    gate = all(t['exact'] and t['passed'] for t in controls)
    out = dict(controls=controls,gate_passed=gate,new_decryptions=[],numeric=pages[50])
    if gate:
        data = {n:to_indices(pages[n]['runes']) for n in range(15,23)}
        out['unknown'] = analyze(data,lp,999,3403103,deadline)
    return out


if __name__=='__main__':
    registered('E103-reverse-marker',load(PLAN)|{'numpy':np.__version__},DEPS+[PLAN,
               'src/liberprimus/reverse_marker.py','experiments/reverse_marker.py',
               'results/E102-marker-stress-c778eb86724b.json'],run)
