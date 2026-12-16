"""Reversible reverse differences with the final rune as explicit state."""
from math import gcd
from .alphabet import validate_indices

UNITS = tuple(a for a in range(1,28) if gcd(a,28)==1)


def cursors(values,mode):
    if mode not in range(4):
        raise ValueError('Invalid cursor mode')
    result = [0]*len(values)
    count = 0
    for i in (range(len(values)) if mode<2 else reversed(range(len(values)))):
        result[i] = count
        count += int(mode%2==0 or values[i]!=0)
    return result


def crypt(values,mode,a,key,*,anchor=None):
    v = validate_indices(values)
    if a not in UNITS or not 1<=len(key)<=16 or 28 in validate_indices(key):
        raise ValueError('Invalid step parameters')
    if anchor is None:
        if not v:
            raise ValueError('Missing anchor')
        d = [(x-y)%29 for x,y in zip(v,v[1:])]
        return [28 if x==0 else (a*(x-1)+key[j%len(key)])%28
                for x,j in zip(d,cursors(d,mode))]
    acc, = validate_indices([anchor])
    seq = [acc]
    inv = pow(a,-1,28)
    indices = cursors([int(x!=28) for x in v],mode)
    for x,j in zip(reversed(v),reversed(indices)):
        step = 0 if x==28 else 1+(x-key[j%len(key)])*inv%28
        acc = (acc+step)%29
        seq.append(acc)
    return seq[::-1]
