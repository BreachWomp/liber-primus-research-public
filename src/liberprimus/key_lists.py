"""Best-first enumeration of high-scoring Cartesian products of key entries."""
import heapq
from math import fsum


def ranked_keys(scores,limit):
    if not 1<=len(scores)<=8 or not 1<=limit<=4096 or any(not 1<=len(s)<=28 for s in scores):
        raise ValueError('Key enumeration outside declared bounds')
    rows = [sorted(enumerate(s,1),key=lambda p:(-p[1],p[0])) for s in scores]
    def cost(ranks):
        return -fsum(rows[j][k][1] for j,k in enumerate(ranks))
    start = (0,)*len(rows)
    queue = [(cost(start),start)]
    for _ in range(limit):
        if not queue:
            break
        val,ranks = heapq.heappop(queue)
        yield [rows[j][k][0] for j,k in enumerate(ranks)],-val
        # The unique parent decrements the leftmost positive rank.
        for j,k in enumerate(ranks):
            if k+1<len(rows[j]):
                nxt = ranks[:j]+(k+1,)+ranks[j+1:]
                heapq.heappush(queue,(cost(nxt),nxt))
            if k:
                break
