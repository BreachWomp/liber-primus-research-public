"""Blockwise collision envelope for plaintext-independent additive streams."""
from collections import Counter
from itertools import product
from math import comb
from .alphabet import validate_indices


def steps(word):
    if len(word) != 4:
        raise ValueError('Expected four runes')
    a, b, c, d = validate_indices(word)
    return (b-a)%29, (c-b)%29, (d-c)%29


def envelope(blocks):
    singles = [Counter() for _ in range(3)]
    pairs = [Counter() for _ in range(3)]
    joint = Counter()
    for block in blocks:
        x, y, z = steps(block)
        joint[x,y,z] += 1
        for k, (v,w) in enumerate(((x,y),(y,z),(z,x))):
            singles[k][v] += 1
            pairs[k][v,w] += 1
    if not joint:
        raise ValueError('Empty training distribution')
    def hits(x,y,z):
        return (singles[0][x]+singles[1][y]+singles[2][z]
                -pairs[0][x,y]-pairs[1][y,z]-pairs[2][z,x]+joint[x,y,z])
    minimum, target = min((hits(*t), t) for t in product(range(29), repeat=3))
    return minimum, joint.total(), target


def binomial_lower(n, k, numerator, denominator):
    """Integer arithmetic up to a single final division."""
    if not 0 <= k <= n or not 0 <= numerator <= denominator or denominator <= 0:
        raise ValueError('Invalid binomial parameters')
    return sum(comb(n,j)*numerator**j*(denominator-numerator)**(n-j)
               for j in range(k+1)) / denominator**n


def blocks(values):
    seq = validate_indices(values)
    return [tuple(seq[i:i+4]) for i in range(0,len(seq)-3,4)]
