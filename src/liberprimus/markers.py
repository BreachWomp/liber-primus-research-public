"""Word positions and exact conditional marker scores, without search dependencies."""
from collections import Counter, defaultdict
from math import comb, log
from .alphabet import validate_indices
from .boundaries import segments


def positions(seq, ends):
    return [(len(w),j) for w in segments(seq,ends) for j in range(len(w))]


def repeat_sites(seq):
    validate_indices(seq)
    return [i for i in range(1,len(seq)) if seq[i-1]==seq[i]]


def probabilities(words):
    global_counts = Counter()
    cells = defaultdict(Counter)
    for word in words:
        seq = validate_indices(word)
        global_counts.update(seq)
        for j,x in enumerate(seq):
            cells[len(seq),j][x] += 1
    base = [(global_counts[x]+.5)/(global_counts.total()+14.5) for x in range(29)]
    result = {None:base}
    for key,c in cells.items():
        result[key] = [(c[x]+20*base[x])/(c.total()+20) for x in range(29)]
    return result


def log_normalizer(odds,k):
    """Log mean product of odds over uniformly selected k-subsets."""
    if not 0 <= k <= len(odds):
        raise ValueError('Impossible subset size')
    dp = [1.] + [0.]*k
    for i,w in enumerate(odds,1):
        for j in range(min(i,k),0,-1):
            dp[j] += w*dp[j-1]
    return log(dp[k])-log(comb(len(odds),k))
