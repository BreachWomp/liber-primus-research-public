"""Selective F skipping. No other character may interrupt the keystream."""
from collections import Counter
from .alphabet import validate_indices
from .equality import interior


def distances(seq,s,t):
    if not 0<=s<t<=len(seq):
        raise ValueError('Invalid offsets')
    return range(t-s-seq[s:t].count(0),t-s+1)


def paths(plain,cipher,stream):
    p,c = validate_indices(plain),validate_indices(cipher)
    if len(c)!=len(p) or len(stream)<len(c):
        raise ValueError('Unaligned inputs')
    states = {0:(1,())}
    for i,(x,y) in enumerate(zip(p,c)):
        out = {}
        for j,(count,witness) in states.items():
            dest = []
            if (x+stream[j])%29==y:
                dest.append((j+1,witness))
            if x==y==0:
                dest.append((j,witness+(i,)))
            for k,trace in dest:
                old,candidate = out.get(k,(0,trace))
                out[k] = (old+count,min(trace,candidate))
        states = out
    return states


def forced_pairs(plain,ends,period):
    """Pairs forced equal across every mask. Restrict to one F-free stretch."""
    if period<1:
        raise ValueError('Invalid period')
    prefix = [0]
    for x in plain:
        prefix.append(prefix[-1]+int(x==0))
    seen = {}
    for start,w in interior(plain,ends):
        if 2<=len(w)<=8 and 0 not in w:
            key = prefix[start],start%period,w
            for other in seen.get(key,()):
                yield other,start,len(w)
            seen.setdefault(key,[]).append(start)


def pair_counts(plain,ends,limit=64):
    by_word = {}
    distances_seen = Counter()
    prefix = [0]
    for x in plain:
        prefix.append(prefix[-1]+int(x==0))
    for start,w in interior(plain,ends):
        if 2<=len(w)<=8 and 0 not in w:
            key = prefix[start],w
            for other in by_word.get(key,()):
                distances_seen[start-other] += 1
            by_word.setdefault(key,[]).append(start)
    return [sum(count for gap,count in distances_seen.items() if gap%p==0)
            for p in range(1,limit+1)]
