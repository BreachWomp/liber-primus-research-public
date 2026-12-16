"""Modular scaling of a pair residual. The boundary symbol is copied."""
from .alphabet import validate_indices


def crypt(values,reverse,skip,a,b,key,*,encrypt=False):
    v = validate_indices(values)
    if not v or not 1<=a<=28 or not 0<=b<=28 or not 1<=len(key)<=8 or 0 in validate_indices(key):
        raise ValueError('Invalid data, relation or multiplier')
    if reverse:
        v.reverse()
    out = [v[0]]
    j = 0
    for x,y in zip(v,v[1:]):
        k = key[j%len(key)]
        if encrypt:
            d = (y-a*x-b)*pow(k,-1,29)%29
            out.append((out[-1]+d)%29)
        else:
            d = (y-x)%29
            out.append((a*out[-1]+b+k*d)%29)
        j += int(bool(d) or not skip)
    return out[::-1] if reverse else out
