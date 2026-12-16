"""Optional NumPy research scorer. Unknown phases are integrated as fresh shifts."""
import numpy as np


def ratios(texts, prior, start, key, periods):
    """Bidirectional conditional log scores for a three-shift OF THE anchor."""
    widths = np.array(periods)
    if len(key)!=3 or min(periods)<3:
        raise ValueError('Three fixed phases required')
    left = np.cumsum(widths)-widths
    right = left+widths-1
    n = int(widths.sum())
    known = (left[:,None]+np.arange(3)).ravel()
    answer = np.zeros((len(texts),len(periods)))
    for backward in (True,False):
        rows = np.zeros((len(texts),n))
        rows[:,left if backward else left+3%widths] = 1.
        steps = range(start-1,-1,-1) if backward else range(start+4,texts.shape[1])
        for i in steps:
            probs = prior[i]
            x = (texts[:,i,None]-np.asarray(key))%29
            coeff = 29*probs[x]
            stop = np.tile(coeff*(x==0),len(widths))
            go = np.tile(coeff*(x!=0),len(widths))
            stay = probs[0]
            if backward:
                # The phase before a hold is unchanged. Before an advance it is one lower.
                adj = np.roll(rows,-1,axis=1)
                adj[:,right] = rows[:,left]
                fixed = rows[:,known]*stop+adj[:,known]*go
                rows *= stay
                rows += adj*(1-stay)
                rows[:,known] = fixed
            else:
                adj = rows*(1-stay)
                adj[:,known] = rows[:,known]*go
                fixed = rows[:,known]*stop
                rows *= stay
                rows[:,known] = fixed
                wrap = rows[:,left]+adj[:,right]
                rows[:,1:] += adj[:,:-1]
                rows[:,left] = wrap
        # Sum over the unknown page-edge phase.
        totals = np.add.reduceat(rows,left,axis=1)
        with np.errstate(divide='ignore'):
            answer += np.log(totals)
    return answer
