import math
from itertools import product
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from liberprimus.hold import hold_transform,required_shifts


class HoldTests(unittest.TestCase):
    def test_terminal_hold(self):
        self.assertEqual(hold_transform([0,0,0],[12],decrypt=False),([12,12,12],0))
        self.assertEqual(required_shifts([0,0,0],[12,12,12]),[12])
        self.assertEqual(hold_transform([12,12,2],[12]),([0,0,19],1))

    def test_crib(self):
        self.assertEqual(required_shifts([3,0,2,18],[23,21,23,21]),[20,21,3])
        self.assertIsNone(required_shifts([3,0,2,18],[23,21,24,21]))

    def test_split(self):
        p = [2,0,0,1,6,0]
        c,k = hold_transform(p,[10,20],decrypt=False,repeat=True,start=1)
        a,j = hold_transform(c[:2],[10,20],repeat=True,start=1)
        b,m = hold_transform(c[2:],[10,20],repeat=True,start=j)
        self.assertEqual((a+b,m),(p,k))

    def test_reject(self):
        for v,k in [([29],[0]),([0],[]),([3,0],[1])]:
            with self.assertRaises(ValueError):
                hold_transform(v,k)
        with self.assertRaises(ValueError):
            required_shifts([0],[])

    def test_compare_literal_paths(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('Optional NumPy research scorer')
        from liberprimus.hold_score import ratios
        key = [20,21,3]
        c = [21,3,7,23,21,23,21,20,20,9]
        prob = np.arange(1,291,dtype=float).reshape(10,29)
        prob /= prob.sum(axis=1,keepdims=True)
        for period in (3,4,5):
            total = 0.
            for phase in range(period):
                for steps in product([0,1],repeat=6):
                    a = phase
                    weight = 1.
                    for j,i in enumerate((0,1,2,7,8,9)):
                        if j==3:
                            if a:
                                weight = 0.
                            a = 3%period
                        if a<3:
                            x = (c[i]-key[a])%29
                            weight *= 29*prob[i,x] if (x!=0)==steps[j] else 0
                        else:
                            weight *= (1-prob[i,0]) if steps[j] else prob[i,0]
                        a = (a+steps[j])%period
                    total += weight
            got = ratios(np.array([c]),prob,3,key,[3,4,5])[0,period-3]
            self.assertAlmostEqual(math.exp(got),total)
