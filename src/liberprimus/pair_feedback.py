"""Pair-dependent marker with reversible keyed ranks for the other 28 symbols."""
from math import gcd
from .alphabet import validate_indices

UNITS = tuple(x for x in range(1,28) if gcd(x,28)==1)


def unrank(r,y,swap):
    if not (0<=r<28 and 0<=y<29):
        raise ValueError('Bad rank or marker')
    if swap:
        return 28 if r==y else r
    return r+int(r>=y)


def rank(x,y,swap):
    if not (0<=x<29 and 0<=y<29) or x==y:
        raise ValueError('Not a nonmarker')
    if swap:
        return y if x==28 else x
    return x-int(x>y)


def crypt(values,reverse,skip,swap,m,key,a,b,*,encrypt=False):
    v = validate_indices(values)
    if not v or m not in UNITS or not 1<=a<=28 or not 0<=b<=28:
        raise ValueError('Invalid data or parameters')
    if not 1<=len(key)<=8 or 28 in validate_indices(key):
        raise ValueError('Invalid key')
    if reverse:
        v.reverse()
    out = [v[0]]
    j = 0
    inv = pow(m,-1,28)
    for prev,x in zip(v,v[1:]):
        y = (a*(prev if encrypt else out[-1])+b)%29
        k = key[j%len(key)]
        if encrypt:
            d = 0 if y==x else 1+(rank(x,y,swap)-k)*inv%28
            out.append((out[-1]+d)%29)
        else:
            d = (x-prev)%29
            out.append(y if not d else unrank((m*(d-1)+k)%28,y,swap))
        j += int(bool(d) or not skip)
    return out[::-1] if reverse else out
