"""Distribution of the number of draws beyond the first of each category."""
from math import comb


def excess_law(weights,size,limit):
    if not weights or not 0<=size<=64 or not 0<=limit<=size or min(weights)<=0:
        raise ValueError('Invalid categorical law')
    total = sum(weights)
    # Insert j occurrences into n-j already ordered draws, with j-1 excess hits.
    dp = [[0]*(limit+1) for _ in range(size+1)]
    dp[0][0] = 1
    for weight in weights:
        powers = [weight**j for j in range(limit+2)]
        for n in range(size,0,-1):
            for j in range(1,min(n,limit+1)+1):
                scale = comb(n,j)*powers[j]
                for h in range(min(limit-j+1,n-j)+1):
                    dp[n][h+j-1] += dp[n-j][h]*scale
    return [[x/total**n for x in row] for n,row in enumerate(dp)]
