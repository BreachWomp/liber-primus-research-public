"""Bitset union minimization. A bit represents one empirical word token."""
from collections import Counter


def events(word,hold):
    if hold and any(a==b==0 for a,b in zip(word,word[1:])):
        return None
    return tuple((b-a)%29 for a,b in zip(word,word[1:]) if not hold or a)


def optimize(bank,hold,limit=200000):
    length = len(bank[0])
    cols = [[0]*29 for _ in range(length-1)]
    pos = forced = 0
    for word,n in Counter(bank).items():
        if len(word)!=length:
            raise ValueError('Mixed lengths')
        pattern = events(word,hold)
        if pattern is None:
            forced += n
            continue
        bits = ((1<<n)-1)<<pos
        pos += n
        for j,x in enumerate(pattern):
            cols[j][x] |= bits
    initial = [min(range(29),key=lambda x:col[x].bit_count()) for col in cols]
    best = initial[:]
    mask = 0
    for j,x in enumerate(initial):
        mask |= cols[j][x]
    high = mask.bit_count()
    order = sorted((j for j,x in enumerate(initial) if cols[j][x]),
                   key=lambda j:-cols[j][initial[j]].bit_count())
    low = max((cols[j][initial[j]].bit_count() for j in order),default=0)
    count = 0
    path = initial[:]

    def visit(i,used):
        nonlocal high,best,count
        if count>=limit:
            return False
        count += 1
        if i==len(order):
            high = used.bit_count()
            best = path[:]
            return True
        j = order[i]
        options = sorted(((used|bits).bit_count(),x) for x,bits in enumerate(cols[j]))
        for size,x in options:
            if size>=high:
                break
            path[j] = x
            if not visit(i+1,used|cols[j][x]):
                return False
        return True

    exact = (high==low or (length<=10 and visit(0,0)))
    lower = high if exact else low if length<=10 else 0
    return dict(n=len(bank),forced=forced,lower=lower+forced,witness=best,
                upper=high+forced,exact=exact,nodes=count)
