import math
import unittest
from itertools import combinations
from liberprimus.markers import probabilities, positions, repeat_sites, log_normalizer
from liberprimus.word_position import slot, apply
from liberprimus.reverse_marker import UNITS, crypt


class MarkerTests(unittest.TestCase):
    def test_positions_and_overlapping_repeats(self):
        seq = [3,3,3,5,4,4]
        self.assertEqual(repeat_sites(seq),[1,2,5])
        self.assertEqual(positions(seq,[1,3,6]),[(1,0),(2,0),(2,1),(3,0),(3,1),(3,2)])

    def test_elementary_symmetric_mean(self):
        vals = [0.1,0.2,0.7,1.1,7.]
        for k in range(len(vals)+1):
            means = [math.prod(t) for t in combinations(vals,k)]
            self.assertAlmostEqual(log_normalizer(vals,k),math.log(sum(means)/len(means)))
        with self.assertRaises(ValueError):
            log_normalizer(vals,6)

    def test_smoothing(self):
        table = probabilities([(1,2),(2,1),(2,2)])
        for p in table.values():
            self.assertAlmostEqual(sum(p),1)
            self.assertTrue(all(0<x<1 for x in p))

    def test_word_position_roundtrip(self):
        seq = [28,0,1,7,9,13,15,2]
        cuts = [2,3,8]
        for kind in ('start','end','cell'):
            keys = {slot(c,kind):i for i,c in enumerate(positions(seq,cuts))}
            for mode in ('C','D'):
                for a in range(1,29):
                    c = apply(seq,cuts,mode,kind,a,keys,encrypt=True)
                    self.assertEqual(apply(c,cuts,mode,kind,a,keys),seq)
        self.assertEqual(slot((7,4),'end'),(2,))

    def test_reverse_preserves_anchor_and_all_markers(self):
        c = [28,28,5,3,3,3,4,4,1,0,0]
        self.assertEqual(len(UNITS),12)
        for mode in range(4):
            for a in UNITS:
                key = [7,15,0,27,6]
                p = crypt(c,mode,a,key)
                self.assertEqual([i for i,x in enumerate(p) if x==28],[0,3,4,6,9])
                self.assertEqual(crypt(p,mode,a,key,anchor=c[-1]),c)
        with self.assertRaises(ValueError):
            crypt(c,0,2,[0])
