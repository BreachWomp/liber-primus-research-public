"""Encryption with an additive stream advanced only by non-F plaintext."""
from .alphabet import validate_indices


def hold_transform(values, key, *, decrypt=True, repeat=False, start=0):
    """Return output and absolute next cursor. Repeated and final Fs are retained."""
    seq = validate_indices(values)
    shifts = validate_indices(key)
    if not shifts or type(start) is not int or start < 0:
        raise ValueError('A nonempty key and nonnegative integer cursor are required')
    cursor = start
    out = []
    for x in seq:
        if not repeat and cursor >= len(shifts):
            raise ValueError('Insufficient key stream')
        k = shifts[cursor % len(shifts)]
        plain = (x-k) % 29 if decrypt else x
        out.append(plain if decrypt else (plain+k) % 29)
        cursor += int(plain != 0)
    return out, cursor


def required_shifts(plain, cipher):
    """Shortest used key prefix for one alignment, or None on incompatible holds."""
    p,c = validate_indices(plain),validate_indices(cipher)
    if len(p)!=len(c):
        raise ValueError('Unaligned sequences')
    keys = []
    for i,(x,y) in enumerate(zip(p,c)):
        k = (y-x)%29
        if i and p[i-1]==0:
            if k!=keys[-1]:
                return None
        else:
            keys.append(k)
    return keys
