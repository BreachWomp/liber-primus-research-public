"""Reversible collision avoidance by a transposition of two output labels."""
from .alphabet import validate_indices


def exchange(value,a,b):
    if value==a:
        return b
    if value==b:
        return a
    return value


def transform(values,key,marker,*,decrypt=True):
    seq = validate_indices(values)
    shifts = validate_indices(key)
    if len(seq)!=len(shifts):
        raise ValueError('One shift per rune is required')
    if marker is not None:
        validate_indices([marker])
    out = []
    prev = None
    for x,k in zip(seq,shifts):
        y = x if decrypt else (x+k)%29
        if prev is not None and marker is not None:
            y = exchange(y,prev,(marker+k)%29)
        out.append((y-k)%29 if decrypt else y)
        prev = x if decrypt else y
    return out
