"""Directed adjacency tests over Gematria Primus. No edges across pages."""
from .alphabet import validate_indices

MAPS = tuple((a, b) for a in range(1, 29) for b in range(29) if (a, b) != (1, 0))


def adjacency(values):
    seq = validate_indices(values)
    matrix = [[0] * 29 for _ in range(29)]
    for x, y in zip(seq, seq[1:]):
        matrix[x][y] += 1
    return matrix


def residual(hits, unequal, a):
    """812 times the count minus its relabeling expectation."""
    return 812 * hits - unequal * (29 if a == 1 else 28)


def count_rule(matrix, a, b):
    if (a, b) not in MAPS:
        raise ValueError('Expected a nonidentity affine permutation')
    return sum(row[(a*x+b) % 29] for x, row in enumerate(matrix) if (a*x+b) % 29 != x)
