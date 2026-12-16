"""Affine invariants of within-word differences on the 29-rune alphabet."""
from collections import defaultdict
from .alphabet import validate_indices
from .boundaries import segments


def shape(values):
    """Return canonical shape, first difference and first nonzero contrast."""
    d = [(y-x) % 29 for x, y in zip(values, values[1:])]
    if not d:
        raise ValueError("A word needs at least two runes")
    contrast = next(((x-d[0]) % 29 for x in d if x != d[0]), 0)
    scale = pow(contrast, -1, 29) if contrast else 1
    return tuple((x-d[0])*scale % 29 for x in d), d[0], contrast


def index_words(words):
    index = defaultdict(list)
    for word in sorted(set(map(tuple, words))):
        if 4 <= len(word) <= 14:
            signature, first, contrast = shape(validate_indices(word))
            index[signature].append((first, contrast, word))
    return dict(index)


def matches(values, index):
    signature, start, contrast = shape(values)
    inverse = pow(contrast, -1, 29) if contrast else None
    for target, scale, word in index.get(signature, ()):
        slopes = (scale*inverse % 29,) if contrast else range(1, 29)
        for a in slopes:
            b = (target-a*start) % 29
            yield a, b, (word[0]-a*values[0]) % 29, word


def profiles(cipher, ends, index, check=lambda: None):
    """Score all circular shifts. Omit segment zero to isolate the IV.

    Every scored start is >=1 in the rotated page. Its predecessor exists
    even in difference mode, so a circular difference array suffices.
    """
    c = validate_indices(cipher)
    if not 1 <= len(c) <= 1024:
        raise ValueError("Input outside page bound")
    segments(c, ends)
    n = len(c)
    positions = defaultdict(list)
    for start, end in zip(ends, ends[1:]):
        if 4 <= end-start <= 14:
            positions[end-start].append(start)
    d = [(x-c[i-1]) % 29 for i, x in enumerate(c)]
    totals = [defaultdict(int) for _ in c]
    for mode, stream in enumerate((c, d)):
        doubled = stream*2
        for length, starts in positions.items():
            check()
            for origin in range(n):
                rules = {(mode, a, b) for a, b, _, _ in
                         matches(doubled[origin:origin+length], index)}
                for rule in rules:
                    for start in starts:
                        totals[(origin-start) % n][rule] += length
    maxima = [max(row.values(), default=0) for row in totals]
    at_zero = sorted(key for key, score in totals[0].items() if score == maxima[0])
    if not at_zero:
        at_zero = [(m, a, b) for m in (0, 1) for a in range(1, 29) for b in range(29)]
    mode, a, b = at_zero[0]
    x = d if mode else c
    hits = []
    for length, starts in positions.items():
        for start in starts:
            for u, v, k, word in matches(x[start:start+length], index):
                if (a, b) == (u, v):
                    hits.append(dict(start=start, word=list(word), k=k))
    return dict(maxima=maxima, score=maxima[0], eligible_runes=sum(
        length*len(starts) for length, starts in positions.items()),
        winner=list(at_zero[0]), tie_count=len(at_zero), matches=hits,
        equal_or_better=sum(s >= maxima[0] for s in maxima))
