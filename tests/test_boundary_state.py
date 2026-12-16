import math
import unittest
from collections import Counter
from itertools import product
from liberprimus.equality import signature,collisions,interior
from liberprimus.occupancy import low_counts,combine
from liberprimus.state_reset import crypt,flags


class BoundaryTests(unittest.TestCase):
    def test_exact_low_counts(self):
        weights = [3,5,7]
        table = low_counts(weights,6)
        for n in range(7):
            num = [0]*3
            for sample in product(range(3),repeat=n):
                h = sum(k*(k-1)//2 for k in Counter(sample).values())
                if h<=2:
                    num[h] += math.prod(weights[i] for i in sample)
            for x,y in zip(table[n],num):
                self.assertAlmostEqual(x,y/15**n)
        self.assertEqual(combine([1,2,3],[2,1,1]),[2,5,9])
        self.assertRaises(ValueError,low_counts,[],1)

    def test_interior_boundaries(self):
        self.assertEqual(interior([1,2,3,4,5,6],[1,3,5,6]),[(1,(2,3)),(3,(4,5))])
        self.assertEqual(interior([1,2],[2]),[])
        self.assertEqual(interior([],[]),[])

    def test_affine_invariant(self):
        word = [28,28,2,13,0,9]
        for a,b in product(range(1,29),range(29)):
            w = [(a*x+b)%29 for x in word]
            self.assertEqual(signature(w,'affine'),signature(word,'affine'))
            self.assertEqual(collisions([w,word],'delta'),int(a==1))
        self.assertEqual(collisions([[3,3],[0,0],[1,1]],'affine'),3)
        self.assertNotEqual(signature([1,1],'affine'),signature([1,2],'affine'))

    def test_state_roundtrip_with_zero_at_cut(self):
        v = [0,1,1,1,28,28,0,2,2]
        cuts = [2,3,5,9]
        self.assertEqual(flags(v,cuts,True),[True,False,False,False,True,False,True,True,False])
        for reverse,a in product((False,True),range(1,29)):
            params = (cuts,reverse,17,a,7,[2,22,6,28,12])
            p = crypt(v,*params)
            self.assertEqual(crypt(p,*params,encrypt=True),v)
            if not reverse:
                self.assertEqual([p[j] for j in (0,2,3,5)],[17]*4)

    def test_key_and_difference_continue(self):
        self.assertEqual(crypt([4,8,11],[1,2,3],False,2,1,0,[1,2,3]),[6,10,11])
        self.assertRaises(ValueError,crypt,[1],[1],False,1,0,1,[1])
        self.assertRaises(ValueError,crypt,[1],[1],True,1,1,1,[0])
