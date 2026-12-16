"""Shared keyed word positions on raw runes or page differences."""
from .alphabet import validate_indices
from .markers import positions


def slot(cell,kind):
    length,j = cell
    if kind=='start':
        return (j,)
    if kind=='end':
        return (length-1-j,)
    if kind=='cell':
        return cell
    raise ValueError('Unknown position convention')


def stream(seq,mode):
    c = validate_indices(seq)
    if mode=='C':
        return c
    if mode=='D':
        return [(x-y)%29 for x,y in zip(c,[0]+c)]
    raise ValueError('Unknown stream')


def apply(seq,ends,mode,kind,a,key,*,encrypt=False):
    if not 1<=a<29:
        raise ValueError('Invalid multiplier')
    cells = positions(seq,ends)
    offsets = [key[slot(cell,kind)] for cell in cells]
    validate_indices(offsets)
    if not encrypt:
        return [(a*x+k)%29 for x,k in zip(stream(seq,mode),offsets)]
    inv = pow(a,-1,29)
    values = [(x-k)*inv%29 for x,k in zip(validate_indices(seq),offsets)]
    if mode=='D':
        for i in range(1,len(values)):
            values[i] = (values[i]+values[i-1])%29
    elif mode!='C':
        raise ValueError('Unknown stream')
    return values
