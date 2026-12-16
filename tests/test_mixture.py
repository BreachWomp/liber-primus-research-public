import sys
import unittest
from itertools import product
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from liberprimus.switch import transform,memberships
from liberprimus.hold import hold_transform


class SwitchTests(unittest.TestCase):
    def test_roundtrip(self):
        for flags in memberships(list(range(14))):
            for sign in (-1,1):
                p = list(range(29))+[0,0,14,2]
                c = transform(p,flags,sign,[28,3],decrypt=False)
                self.assertEqual(transform(c,flags,sign,[28,3]),p)

    def test_uses_previous_plaintext(self):
        flags = memberships([])[0]
        self.assertEqual(transform([0,5,6],flags,-1,[27,3]),[27,27,2])

    def test_rejects_bad_inputs(self):
        with self.assertRaises(ValueError):
            transform([1],[0]*29,0,[0,1])
        with self.assertRaises(ValueError):
            transform([1],[1]*29,1,[1,29])
        with self.assertRaises(ValueError):
            transform([1],[0]*28,1,[1,2])

    def test_mixture_ceiling(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('Optional NumPy research scorer')
        from liberprimus.mixture import encrypt_steps,maximum,values
        bank = np.array(list(product([0,1,7,28],repeat=3)))
        weights = np.arange(58,dtype=float).reshape(2,29)**2/1000
        for hold in (False,True):
            bound,shift = maximum(bank,hold,weights)
            actual = max(values(encrypt_steps(bank,k,hold),weights).mean()
                         for k in product(range(29),repeat=2))
            self.assertAlmostEqual(bound,actual)
            self.assertAlmostEqual(values(encrypt_steps(bank,shift,hold),weights).mean(),actual)

    def test_steps_hold_zeros(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('Optional NumPy research scorer')
        from liberprimus.mixture import encrypt_steps
        for p in ([0,0,1,2],[4,0,1,0],[4,5,0,0]):
            c,_ = hold_transform(p,[2,6,9,16],decrypt=False)
            got = encrypt_steps(np.array([p]),np.array([4,3,7]),True)
            self.assertEqual(got[0].tolist(),(np.diff(c)%29).tolist())
