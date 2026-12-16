"""One free additive shift per preceding plaintext rune, in GP order."""
from .alphabet import validate_indices


def transform(values,key,sign=1,*,difference=True,decrypt=True):
    seq = validate_indices(values)
    if len(validate_indices(key))!=29 or sign not in (-1,1):
        raise ValueError('Expected 29 shifts and a sign')
    p = c = 0
    out = []
    for x in seq:
        offset = c if difference else 0
        if decrypt:
            p,c = (sign*(x-offset)+key[p])%29,x
            out.append(p)
        else:
            p,c = x,(offset+sign*(x-key[p]))%29
            out.append(c)
    return out


def reconstruct(plain,cipher,sign=1,*,difference=True):
    """Infer visited entries. A conflict excludes the given alignment."""
    plain,cipher = validate_indices(plain),validate_indices(cipher)
    if len(plain)!=len(cipher) or sign not in (-1,1):
        raise ValueError('Alignment or sign invalid')
    key = [None]*29
    x = y = 0
    for p,c in zip(plain,cipher):
        value = (p-sign*(c-y if difference else c))%29
        if key[x] not in (None,value):
            return None
        key[x] = value
        x,y = p,c
    return key
