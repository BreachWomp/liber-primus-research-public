"""E138. Robust two-edge factors from exact renormalization of marginal products."""
from mix_pairs import (DEPS as PRIOR,registered,load,sources,layouts,all_banks,reference,words_by_length,
                       simulate,components,time,np)
from mix_pairs import GATE,check

PLAN = 'experiments/mix_product_plan.json'
FAILED = 'results/E137-mix-pairs-c204887754ae.json'
DEPS = PRIOR+[PLAN,FAILED,'experiments/mix_product.py']


def select(marginal,banks,q):
    f,g = np.array(marginal[:2])*len(marginal)
    sets = [np.ones_like(q),np.outer(f,g),(f[:,None]+g[None,:])/2,
            np.broadcast_to(f[:,None],q.shape),np.broadcast_to(g[None,:],q.shape)]
    parts = components(banks)
    # Exact expected factor table by the four possible advance patterns.
    def normalize(v):
        both,x,y,none = parts.transpose(1,0,2,3)
        mass = np.fft.ifft2(np.fft.fft2(both).conj()*np.fft.fft2(v)).real
        for j in range(29):
            row = np.roll(x,j,axis=1)+np.roll(y,j,axis=2)+none
            mass[:,j,:] += (row*v).sum(axis=(1,2))[:,None]
        return v/(mass.max()+1e-10)
    return max([sets[0]]+[normalize(v) for v in sets[1:]],key=lambda v:(q*np.log(v)).sum())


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
    marginals = load(GATE)['factors']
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
            f = select(marginals[k][str(n)],sources_n,q)
            ceilings[n] = check(f,sources_n)
            model[n] = f
        models.append(model)
        checks.append(ceilings)
        for sign in (1,-1):
            control = simulate(model,subset,sizes,q,4013800+len(cases),sign)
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
    registered('E138-mix-product',load(PLAN)|{'numpy':np.__version__},DEPS,run)
