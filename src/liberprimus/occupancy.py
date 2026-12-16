"""First three pair-count probabilities for independent categorical draws."""
from math import factorial


def low_counts(weights,max_size):
    if not 0<=max_size<=64 or not weights or any(x<=0 for x in weights):
        raise ValueError('Invalid occupancy input')
    total = sum(weights)
    dp = [[0.,0.,0.] for _ in range(max_size+1)]
    dp[0][0] = 1.
    for w in weights:
        p = w/total
        for n in range(max_size,0,-1):
            for h in range(3):
                dp[n][h] += p*dp[n-1][h]
                if n>=2 and h:
                    dp[n][h] += p*p/2*dp[n-2][h-1]
    return [[v*factorial(n) for v in row] for n,row in enumerate(dp)]


def combine(left,right):
    return [sum(left[j]*right[i-j] for j in range(i+1)) for i in range(3)]
