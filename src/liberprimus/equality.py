"""Necessary equality conditions under fixed-length word resets."""
from collections import Counter
from .alphabet import validate_indices
from .boundaries import segments


def interior(seq,ends):
    return [(start,tuple(word)) for start,word in zip(ends[:-2],segments(seq,ends)[1:-1])]


def signature(word,mode):
    w = validate_indices(word)
    if not w:
        raise ValueError('Empty word')
    if mode=='exact':
        return tuple(w)
    if mode=='delta':
        return tuple((y-x)%29 for x,y in zip(w,w[1:]))
    if mode=='affine':
        v = [(x-w[0])%29 for x in w]
        inv = pow(next((x for x in v if x),1),-1,29)
        return tuple(x*inv%29 for x in v)
    raise ValueError('Unknown invariant')


def collisions(words,mode='exact'):
    counts = Counter(signature(w,mode) for w in words)
    return sum(k*(k-1)//2 for k in counts.values())
