"""E137. Joint constraints on two increments, allowing arbitrary switching."""
import time
import numpy as np
from mix_robust import (DEPS as PRIOR,registered,load,sources,layouts,all_banks,reference,
                        words_by_length,encrypt_steps)

PLAN = 'experiments/mix_pairs_plan.json'
GATE = 'results/E136-mix-robust-7ddd1e90d806.json'
DEPS = PRIOR+[PLAN,GATE,'experiments/mix_pairs.py']


def components(banks):
    parts = []
    for bank in banks:
        a,b = bank[:,0]!=0,bank[:,1]!=0
        d = np.diff(bank[:,:3],axis=1)%29
        def hist(mask):
            x,y = d[mask].T
            return np.bincount(29*x+y,minlength=841).reshape(29,29)/len(bank)
        zero = np.zeros((29,29))
        parts.append([hist(a|~a),zero,zero,zero])
        parts.append([hist(a&b),hist(a&~b),hist(~a&b),hist(~a&~b)])
    return np.array(parts)


def fit(parts,q):
    # Both active, only first, only second, neither. In either single case use shift 0.
    both,x,y,none = parts.transpose(1,0,2,3)
    fft = np.fft.fft2(both).conj()
    axis = np.arange(29)
    idx = (axis[None,:]-axis[:,None])%29
    # Stack pre-shifted one-active distributions for a matrix product.
    shared = (x[:,idx,:]+y[:,:,idx].transpose(0,2,1,3)).reshape(len(parts),29,-1)
    p = (none+both.mean(axis=(1,2),keepdims=True)+shared.mean(axis=1).reshape(-1,29,29)).mean(axis=0)
    best = -np.inf
    for t in range(768):
        ratio = q/np.maximum(p,1e-14)
        mass = np.fft.ifft2(fft*np.fft.fft2(ratio)).real
        mass += (shared@ratio.ravel())[:,:,None]+(none*ratio).sum(axis=(1,2))[:,None,None]
        k,u,v = np.unravel_index(mass.argmax(),mass.shape)
        ceiling = mass[k,u,v]+1e-10
        value = (q*np.log(ratio)).sum()-np.log(ceiling)
        if value>best:
            answer = ratio/ceiling
            best = value
        vertex = np.roll(both[k],(u,v),axis=(0,1))+shared[k,u].reshape(29,29)+none[k]
        p += (vertex-p)*(2/(t+3))
    return answer


def check(f,banks):
    shifts = np.indices((29,29)).reshape(2,-1).T
    ceiling = 0.
    for bank in banks:
        rows,counts = np.unique(bank[:,:3],axis=0,return_counts=True)
        a,b = rows[:,0]!=0,rows[:,1]!=0
        x,y = np.diff(rows,axis=1).T
        for hold in (False,True):
            for start in range(0,len(shifts),128):
                u,v = shifts[start:start+128].T[:,:,None]
                left = (x+(u*a if hold else u))%29
                right = (y+(np.where(a,v,u)*b if hold else v))%29
                ceiling = max(ceiling,float((f[left,right]@counts).max()/len(bank)))
    assert ceiling<=1+1e-9
    return ceiling


def simulate(models,banks,sizes,q,seed,sign):
    rng = np.random.default_rng(seed)
    scores = np.zeros(100)
    alt = np.zeros(100)
    for n,f in models.items():
        size = sizes[n]
        bankid = rng.integers(len(banks),size=100*size)
        holds = rng.integers(2,size=100*size)
        codes = np.zeros((100*size,2),dtype=np.int16)
        for k,source in enumerate(banks):
            for mode in (0,1):
                mask = (bankid==k)&(holds==mode)
                bank = source[n]
                plaintext = bank[rng.integers(len(bank),size=mask.sum()),:3]
                shifts = rng.integers(29,size=(len(plaintext),2))
                codes[mask] = (sign*encrypt_steps(plaintext,shifts,mode))%29
        x,y = (codes.T*sign)%29
        scores += np.log(f[x,y]).reshape(100,size).sum(axis=1)
        alt += np.log(f.ravel()[rng.choice(841,size=(100,size),p=q.ravel())]).sum(axis=1)
    return dict(seed=seed,null=scores.tolist(),alternative=alt.tolist(),
                false=int(sum(scores>=np.log(160))),power=int(sum(alt>=np.log(160))))


def evaluate(data,models,sign):
    logs = {}
    for n,words in words_by_length(data).items():
        if n>2:
            x,y = (sign*np.diff(words[:,:3],axis=1).T)%29
            logs[n] = float(np.log(models[n][x,y]).sum())
    score = sum(logs.values())
    return dict(log=score,by_length=logs,adjusted=float(min(1.,8*np.exp(-max(score,0)))))


def run():
    assert load(GATE)['gate_passed']
    deadline = time.perf_counter()+177
    pages = sources()
    data,_ = layouts(pages)
    sizes = {n:len(w) for n,w in words_by_length(data).items() if n>=3}
    banks = all_banks()
    q = np.outer(reference(1/150),reference(1/150))
    models = []
    checks = []
    cases = []
    for k in range(4):
        subset = banks[k:k+1] if k<3 else banks
        model,ceilings = {},{}
        for n in sizes:
            if time.perf_counter()>deadline:
                raise TimeoutError('Pair mixtures')
            sources_n = [b[n] for b in subset]
            f = fit(components(sources_n),q)
            ceilings[n] = check(f,sources_n)
            model[n] = f
        models.append(model)
        checks.append(ceilings)
        for sign in (1,-1):
            control = simulate(model,subset,sizes,q,4013700+len(cases),sign)
            cases.append(dict(bank=k,sign=sign,control=control))
    gate = all(t['control']['false']<=5 and (t['bank']!=0 or t['control']['power']>=50) for t in cases)
    if gate:
        alt = data.copy()
        s,e = alt[35]
        alt[35] = s,[j for j in e if j!=80]
        for c in cases:
            model = models[c['bank']]
            c.update(unknown=evaluate(data,model,c['sign']),alternate=evaluate(alt,model,c['sign']))
    return dict(gate_passed=gate,checks=checks,cases=cases,factors=[{n:v.tolist() for n,v in model.items()}
                for model in models],numeric=pages[50],new_decryptions=[])


if __name__=='__main__':
    registered('E137-mix-pairs',load(PLAN)|{'numpy':np.__version__},DEPS,run)
