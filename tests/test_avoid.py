from pathlib import Path
import sys
import unittest
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from liberprimus.avoid import exchange,transform
from liberprimus.avoid_words import optimize,events
from liberprimus.hold import hold_transform


class AvoidTests(unittest.TestCase):
    def test_involution(self):
        for x,a,b in product(range(5),repeat=3):
            self.assertEqual(exchange(exchange(x,a,b),a,b),x)

    def test_repeated_markers(self):
        for m in range(29):
            p = [1,m,m,2,3,m]
            k = [4,5,0,9,10,6]
            c = transform(p,k,m,decrypt=False)
            self.assertEqual(transform(c,k,m),p)
            self.assertEqual([x==y for x,y in zip(c,c[1:])],[x==m for x in p[1:]])

    def test_require_key(self):
        with self.assertRaises(ValueError):
            transform([1,2],[9],4)
        with self.assertRaises(ValueError):
            transform([1],[0],29)

    def test_event_clock(self):
        self.assertIsNone(events([1,0,0],True))
        self.assertEqual(events([0,5,0,3,7],True),(24,4))
        self.assertEqual(events([0,5,0,3,7],False),(5,24,3,4))

    def test_token_bounds(self):
        bank = [(a,b,(a+3*b)%29) for a,b in product(range(29),repeat=2)]
        for hold in (False,True):
            r = optimize(bank,hold)
            self.assertTrue(r['exact'])
            self.assertEqual(r['lower'],r['upper'])
            capped = optimize(bank,hold,limit=0)
            self.assertLessEqual(capped['lower'],r['lower'])
            self.assertGreaterEqual(capped['upper'],r['lower'])
            self.assertGreaterEqual(r['lower'],r['forced'])
            self.assertEqual(r['forced'],sum(events(w,hold) is None for w in bank))

    def test_event_prediction(self):
        for w in product((0,2,3,28),repeat=4):
            for t in ((2,28,5),(0,0,0),(1,3,26)):
                k = [0]
                for d in t:
                    k.append((k[-1]-d)%29)
                c,j = hold_transform(w,k,decrypt=False)
                mask = events(w,True)
                self.assertEqual(any(a==b for a,b in zip(c,c[1:])),
                                 mask is None or any(a==b for a,b in zip(t,mask)))
