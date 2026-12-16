import itertools
import math
import unittest
from liberprimus import pair_feedback, multiplicative_pair
from liberprimus.key_lists import ranked_keys


class PairTests(unittest.TestCase):
    def test_both_ranks_exhaust_the_complement(self):
        for swap in (False,True):
            for y in range(29):
                symbols = [pair_feedback.unrank(i,y,swap) for i in range(28)]
                self.assertEqual(sorted(symbols),[j for j in range(29) if j!=y])
                self.assertEqual([pair_feedback.rank(x,y,swap) for x in symbols],list(range(28)))
                with self.assertRaises(ValueError):
                    pair_feedback.rank(y,y,swap)

    def test_mandatory_pair_relation_and_roundtrip(self):
        cipher = [8,8,7,5,4,4,4,22,17,1,1,0,9,28]
        for rev,skip in itertools.product((False,True),repeat=2):
            for a,b in ((1,0),(1,7),(28,5),(8,19),(11,23)):
                for swap in (False,True):
                    for m in pair_feedback.UNITS:
                        args = (rev,skip,swap,m,[0,15,27],a,b)
                        p = pair_feedback.crypt(cipher,*args)
                        self.assertEqual(cipher,pair_feedback.crypt(p,*args,encrypt=True))
                        self.check_edges(cipher,p,rev,a,b)
                args = (rev,skip,a,b,[1,28,12])
                p = multiplicative_pair.crypt(cipher,*args)
                self.assertEqual(cipher,multiplicative_pair.crypt(p,*args,encrypt=True))
                self.check_edges(cipher,p,rev,a,b)

    def check_edges(self,c,p,rev,a,b):
        if rev:
            c,p = c[::-1],p[::-1]
        self.assertEqual(c[0],p[0])
        for i in range(1,len(c)):
            self.assertEqual(c[i]==c[i-1],p[i]==(a*p[i-1]+b)%29)

    def test_invalid_key_or_missing_boundary(self):
        with self.assertRaises(ValueError):
            pair_feedback.crypt([],False,False,True,1,[1],1,2)
        with self.assertRaises(ValueError):
            multiplicative_pair.crypt([1],False,False,1,0,[0])

    def test_product_list_matches_exhaustive_with_ties(self):
        scores = [[1.,1.,-2.],[-5.,-1.,-2.],[0.,3.,1.]]
        order = [sorted(range(len(s)),key=lambda i:-s[i]) for s in scores]
        rows = []
        for v in itertools.product(range(3),repeat=3):
            key = [order[j][x]+1 for j,x in enumerate(v)]
            rows.append((-math.fsum(scores[j][x-1] for j,x in enumerate(key)),v,key))
        self.assertEqual(list(ranked_keys(scores,50)),[(key,-cost) for cost,_,key in sorted(rows)])
        self.assertEqual(len(list(ranked_keys(scores,4))),4)
