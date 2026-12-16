"""One fixed plaintext symbol for a zero step, 28 keyed nonzero steps."""
from itertools import product
from .alphabet import validate_indices
from .ciphers import primes

RULES = tuple(product((21,27,28),(-1,1),('linear','prime'),(False,True),range(28)))


def transform(seq, rule, *, encrypt=False):
    marker, sign, mode, skip, offset = rule
    if tuple(rule) not in RULES:
        raise ValueError('Outside the declared step family')
    reduced = [x for x in range(29) if x != marker]
    stream = primes()
    prev = cursor = 0
    out = []
    for value in validate_indices(seq):
        zero = value == (marker if encrypt else prev)
        if not (zero and skip):
            shift = offset + sign*(cursor if mode=='linear' else next(stream)-1)
            cursor += 1
        if encrypt:
            delta = 0 if zero else 1 + (reduced.index(value)-shift)%28
            prev = (prev+delta)%29
            out.append(prev)
        else:
            delta = (value-prev)%29
            out.append(marker if zero else reduced[(delta-1+shift)%28])
            prev = value
    return out
