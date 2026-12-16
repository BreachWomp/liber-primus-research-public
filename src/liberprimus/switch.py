"""One of two shifts is selected by the last plaintext rune."""
from .alphabet import PRIMES,validate_indices


def memberships(common):
    tests = [set(range(1,29,2)),{2,3,5,7,11,13,17,19,23},set(range(15,29)),
             {i for i,p in enumerate(PRIMES) if p%4==1},
             {1,3,10,12,18,22,24,25,26,27,28},{0},set(validate_indices(common))]
    return [[int(i in group) for i in range(29)] for group in tests]


def transform(seq,flags,sign,shifts,*,decrypt=True):
    if sign not in (-1,1) or len(flags)!=29 or set(flags)-{0,1}:
        raise ValueError('Invalid binary rule')
    if len(validate_indices(shifts))!=2:
        raise ValueError('Two shifts required')
    plain = cipher = 0
    out = []
    for x in validate_indices(seq):
        k = shifts[flags[plain]]
        if decrypt:
            plain = (sign*(x-cipher)+k)%29
            cipher = x
            out.append(plain)
        else:
            plain = x
            cipher = (cipher+sign*(plain-k))%29
            out.append(cipher)
    return out
