"""Running shifts applied to first differences of GP indices."""
from .alphabet import validate_indices


def steps(seq,initial=0):
    prior, *values = validate_indices([initial,*seq])
    return [(v-u)%29 for v,u in zip(values,[prior]+values)]


def running(seq,key,sign=1,*,decrypt=True,state=(0,0,0)):
    """State is (last ciphertext, last step, last plaintext)."""
    c,d,p = validate_indices(state)
    if len(validate_indices(key))!=29 or sign not in (-1,1):
        raise ValueError('Need 29 shifts and a sign')
    out = []
    for value in validate_indices(seq):
        if decrypt:
            c,d,p = value,(value-c)%29,(sign*(value-c-d)+key[p])%29
            out.append(p)
        else:
            d = (d+sign*(value-key[p]))%29
            c,p = (c+d)%29,value
            out.append(c)
    return out


def interior_outputs(seq,a=2,b=-1):
    """Output at i >= 2. Initial state is intentionally left unspecified."""
    s = validate_indices(seq)
    return [(z-a*y-b*x)%29 for x,y,z in zip(s,s[1:],s[2:])]
