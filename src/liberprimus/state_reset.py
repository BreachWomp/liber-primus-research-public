"""Only the plaintext predictor restarts. Ciphertext and key continue across words."""
from .alphabet import validate_indices
from .boundaries import segments


def flags(seq,ends,reverse):
    words = segments(seq,ends)
    if reverse:
        words.reverse()
    return [j==0 for word in words for j in range(len(word))]


def crypt(values,ends,reverse,h,a,b,key,*,encrypt=False):
    v = validate_indices(values)
    validate_indices([h,a,b])
    if not a or not 1<=len(key)<=8 or 0 in validate_indices(key):
        raise ValueError('Expected nonzero multipliers')
    initial = flags(v,ends,reverse)
    if reverse:
        v.reverse()
    out = []
    p = c = 0
    for i,x in enumerate(v):
        base = h if initial[i] else a*p+b
        k = key[i%len(key)]
        if encrypt:
            p = x
            c = (c+(p-base)*pow(k,-1,29))%29
            out.append(c)
        else:
            p = (base+k*(x-c))%29
            c = x
            out.append(p)
    return out[::-1] if reverse else out
