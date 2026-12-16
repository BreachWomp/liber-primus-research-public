"""E136. Word-wise switching of clocks and plaintext banks."""
import time
import numpy as np
from word_equality import lp1,groups,interior
from marker_scan import corpus,CORPUS
from mix_envelope import DEPS as PRIOR,registered,load,sources,layouts,banks,words_by_length,reference,encrypt_steps,values
from liberprimus.mixture import edge_rows

PLAN = 'experiments/mix_robust_plan.json'
GATE = 'results/E135-mix-envelope-b3c4eaadf161.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/mix_robust.py']


def all_banks():
    pool = [w for s,e in lp1().values() for j,w in interior(s,e)]
    held = [w for r in corpus() if r['chapter'] in ('X','XI','XII') for w in r['words']]
    return [banks()]+[{n:np.array([w for w in base if len(w)==n],dtype=np.int16)
                       for n in range(2,11)} for base in (pool,held)]


def fit(rows,q):
    fixed = np.stack([r[0] for r in rows])
    matrix = np.zeros((len(rows),max(len(r[1]) for r in rows),29,29))
    for k,(_,groups) in enumerate(rows):
        if groups:
            matrix[k,:len(groups)] = list(groups.values())
    slots = np.arange(matrix.shape[1])
    p = (fixed+matrix.mean(axis=2).sum(axis=1)).mean(axis=0)
    best = -np.inf
    for t in range(2048):
        f = q/np.maximum(p,1e-14)
        val = matrix@f
        winners = val.argmax(axis=2)
        payoffs = fixed@f+val.max(axis=2).sum(axis=1)
        k = payoffs.argmax()
        ceiling = payoffs[k]+1e-12
        score = q@np.log(f)-np.log(ceiling)
        if score>best:
            answer = f/ceiling
            best = score
        vertex = fixed[k]+matrix[k,slots,winners[k]].sum(axis=0)
        p += (vertex-p)*(2/(t+3))
    assert max(fixed@answer+(matrix@answer).max(axis=2).sum(axis=1))<=1+1e-10
    return answer


def coefficients(b,deadline):
    q = reference(1/150)
    tables = [{} for _ in range(4)]
    for n in range(2,11):
        arrays = [[] for _ in range(4)]
        for j in range(n-1):
            if time.perf_counter()>deadline:
                raise TimeoutError('Robust mixtures')
            rows = [edge_rows(bank[n],j,h) for bank in b for h in (False,True)]
            for k,subset in enumerate((rows[:2],rows[2:4],rows[4:],rows)):
                arrays[k].append(fit(subset,q)/(n-1))
        for table,array in zip(tables,arrays):
            table[n] = np.array(array)
    return tables


def bound(total):
    return min(1.,88*np.exp(-max(0.,float(total))))


def control(b,counts,model,k,sign,seed):
    rng = np.random.default_rng(seed)
    q = reference(1/150)
    null = ref = 0.
    for n,count in counts.items():
        choices = rng.integers(3,size=count) if k==3 else np.full(count,k)
        pause = rng.integers(2,size=count)
        for j in range(3):
            for h in (0,1):
                size = int(np.sum((choices==j)&(pause==h)))
                if size:
                    bank = b[j][n]
                    sample = bank[rng.integers(len(bank),size=size)]
                    key = rng.integers(29,size=(size,n-1))
                    d = (encrypt_steps(sample,key,h)*sign)%29
                    null += np.log(values((d*sign)%29,model[n])).sum()
        ref += np.log(values(rng.choice(29,size=(count,n-1),p=q),model[n])).sum()
    return dict(seed=seed,null=float(null),reference=float(ref))


def evaluate(data,model,sign):
    logs = {}
    for pid,(s,e) in data.items():
        vals = [sum(model[len(w)][j,sign*(y-x)%29] for j,(x,y) in enumerate(zip(w,w[1:])))
                for _,w in interior(s,e) if len(w) in model]
        logs[f'LP2-{pid:02}'] = (float(np.log(vals).sum()),float(np.log(np.mean(vals))) if vals else 0.)
    results = {}
    for name,_,ids in groups():
        total,collapsed = np.sum([row for pid,row in logs.items() if ids is None or pid in ids],axis=0)
        results[name] = dict(log=float(total),adjusted=float(bound(total)),page_average=float(collapsed))
    return results


def run():
    assert load(GATE)['gate_passed']
    deadline = time.perf_counter()+177
    pages = sources()
    data,_ = layouts(pages)
    sizes = {n:len(w) for n,w in words_by_length(data).items()}
    b = all_banks()
    models = coefficients(b,deadline)
    cases = []
    for k,model in enumerate(models):
        for sign in (1,-1):
            check = control(b,sizes,model,k,sign,4013600+len(cases))
            cases.append(dict(bank=k,sign=sign,control=check))
    passed = all(bound(c['control']['null'])>.05 and (c['bank']!=0 or bound(c['control']['reference'])<=.05)
                 for c in cases)
    if passed:
        alt = data.copy()
        s,e = data[35]
        alt[35] = s,[j for j in e if j!=80]
        for c in cases:
            model = models[c['bank']]
            c.update(unknown=evaluate(data,model,c['sign']),alternate=evaluate(alt,model,c['sign'])['pooled'])
    return dict(cases=cases,factors=[{n:v.tolist() for n,v in model.items()} for model in models],
                numeric=pages[50],gate_passed=passed,new_decryptions=[])


if __name__=='__main__':
    registered('E136-mix-robust',load(PLAN)|{'numpy':np.__version__},DEPS,run)
