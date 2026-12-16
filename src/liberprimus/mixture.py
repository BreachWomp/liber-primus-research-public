"""NumPy runner for conservative evidence factors over additive shift mixtures."""
import numpy as np


def edge_rows(bank,j,hold):
    """Fixed contribution and unnormalized rows grouped by consumed key slot."""
    n = len(bank)
    delta = (bank[:,j+1]-bank[:,j])%29
    if hold:
        slot = (bank[:,:j]!=0).sum(axis=1)
        active = bank[:,j]!=0
    else:
        slot = np.full(n,j)
        active = np.ones(n,dtype=bool)
    fixed = np.bincount(delta[~active],minlength=29)/n
    groups = {}
    for k in sorted(set(slot[active].tolist())):
        freq = np.bincount(delta[active&(slot==k)],minlength=29)/n
        groups[k] = np.array([np.roll(freq,d) for d in range(29)])
    return fixed,groups


def edge_factor(bank,j,hold,q,iterations=2048):
    fixed,groups = edge_rows(bank,j,hold)
    rows = np.array(list(groups.values()))
    weights = np.full(rows.shape[:2],1/29)
    for _ in range(iterations):
        p = fixed+(rows*weights[:,:,None]).sum(axis=(0,1))
        weights *= rows@(q/np.maximum(p,1e-12))
        weights /= weights.sum(axis=1,keepdims=True)
    p = fixed+(rows*weights[:,:,None]).sum(axis=(0,1))
    ratio = q/np.maximum(p,1e-12)
    ceiling = fixed@ratio+(rows@ratio).max(axis=1).sum()
    factor = ratio/(ceiling+1e-12)
    return factor,float(q@np.log(factor)),float(ceiling)


def maximum(bank,hold,factors):
    """Any edge-average factor has additive expected payoffs per active slot."""
    rewards = np.zeros_like(factors)
    value = 0.
    for j,f in enumerate(factors):
        fixed,groups = edge_rows(bank,j,hold)
        value += fixed@f
        for k,r in groups.items():
            rewards[k] += r@f
    return float(value+rewards.max(axis=1).sum()),rewards.argmax(axis=1)


def encrypt_steps(words,d,hold):
    """Each row carries a full word and a vector of key increments."""
    delta = np.diff(words,axis=1)
    if not hold:
        return (delta+d)%29
    active = words[:,:-1]!=0
    slot = np.cumsum(active,axis=1)-active
    return (delta+np.take_along_axis(np.broadcast_to(d,delta.shape),slot,axis=1)*active)%29


def factors_for(bank,hold,q):
    rows = [edge_factor(bank,j,hold,q) for j in range(bank.shape[1]-1)]
    f = np.array([r[0] for r in rows])
    best = int(np.argmax([r[1] for r in rows]))
    single = np.zeros_like(f)
    single[best] = f[best]
    return (f/len(f),single),dict(best=best,log_growth=[r[1] for r in rows],
                                  ceiling=[r[2] for r in rows])


def values(steps,f):
    return f[np.arange(len(f)),steps].sum(axis=-1)
