"""E134. Construct distinct mechanisms with the same ciphertext distribution."""
from fractions import Fraction
from avoid_swap import DEPS as PRIOR,registered,load,sources,exchange

PLAN = 'experiments/avoid_identity_plan.json'
SITES = 'results/E132-avoid-spacing-a29efc82fbf0.json'
REPAIR = 'results/E133-avoid-repair-c250dba801fa.json'
DEPS = PRIOR+[PLAN,SITES,REPAIR,'experiments/avoid_identity.py']


def prove(rate):
    # Plaintext weights with denominator 29*28*rate.denominator.
    a,b = rate.numerator,rate.denominator
    same,other = 28*(b-a),28*b+a
    assert same+28*other==29*28*b
    checks = 0
    for m in range(29):
        for last in range(29):
            total = [0]*29
            skew = [0]*29
            rank = [0]*29
            pset = [x for x in range(29) if x!=m]
            cset = [x for x in range(29) if x!=last]
            for p in range(29):
                w = same if p==m else other
                biased = same if p==m else (28*other if p==pset[0] else 0)
                for k in range(29):
                    c = exchange((p+k)%29,last,(m+k)%29)
                    assert (exchange(c,last,(m+k)%29)-k)%29==p
                    total[c] += w
                    skew[c] += biased
                    checks += 1
                for k in range(28):
                    c = last if p==m else cset[(pset.index(p)+k)%28]
                    assert (m if c==last else pset[(cset.index(c)-k)%28])==p
                    rank[c] += biased
                    checks += 1
            assert skew!=total
            for y in range(29):
                # IID proposal: direct non-repeat has weight 28b, rerouting contributes a.
                target = same if y==last else other
                assert total[y]==29*target and rank[y]==28*target
    return dict(r=[a,b],repeat_weight=same,nonrepeat_weight=other,
                denominator=29*28*b,checks=checks)


def run():
    t = load(SITES)['dispersion']
    assert load(REPAIR)['observed'][0]==t['hits']
    return dict(gate_passed=True,proofs=[prove(Fraction(81,100)),prove(1-Fraction(29*t['hits'],t['total']))],
                numeric=sources()[50],new_decryptions=[])


if __name__=='__main__':
    registered('E134-avoid-identity',load(PLAN),DEPS,run)
