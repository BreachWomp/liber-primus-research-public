import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from liberprimus.f_cursor import distances, paths, forced_pairs, pair_counts


class CursorTests(unittest.TestCase):
    def test_equal_shifts_ambiguous(self):
        self.assertEqual(paths([0,0],[0,0],[0,0]),{0:(1,(0,1)),1:(2,(0,)),2:(1,())})

    def test_active_cipher_f(self):
        self.assertEqual(paths([27,3],[0,7],[2,4]),{2:(1,())})
        self.assertFalse(paths([27,3],[0,5],[2,4]))

    def test_half_open_distance(self):
        self.assertEqual(list(distances([0,1,2,0,0],1,4)),[2,3])
        with self.assertRaises(ValueError):
            distances([0],1,1)

    def test_barrier(self):
        e = [1,3,4,6,7]
        self.assertEqual(pair_counts([0,1,2,3,1,2,0],e,4),[1,0,1,0])
        self.assertEqual(pair_counts([0,1,2,0,1,2,0],e,4),[0]*4)
        self.assertEqual(list(forced_pairs([0,1,2,3,1,2,0],e,3)),[(1,4,2)])

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            paths([0],[0],[])
        with self.assertRaises(ValueError):
            list(forced_pairs([1],[1],0))
