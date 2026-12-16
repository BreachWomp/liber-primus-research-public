import unittest
from liberprimus.collisions import steps, blocks, envelope, binomial_lower
from liberprimus.transitions import MAPS, adjacency, count_rule, residual
from liberprimus.step_cipher import RULES, transform


class TransitionTests(unittest.TestCase):
    def test_graph_excludes_fixed_points(self):
        matrix = adjacency([0,0,1,1,28,1])
        self.assertEqual(len(MAPS),811)
        self.assertEqual(count_rule(matrix,28,0),2)
        self.assertEqual(residual(29,812,1),0)
        self.assertEqual(residual(28,812,28),0)
        with self.assertRaises(ValueError):
            count_rule(matrix,1,0)

    def test_partition_and_modular_steps(self):
        self.assertEqual(blocks([1,2,3,4,5,6]),[(1,2,3,4)])
        self.assertEqual(steps((28,0,0,28)),(1,0,28))
        with self.assertRaises(ValueError):
            steps((1,2,3))

    def test_envelope_on_balanced_steps(self):
        words = [(0,i,2*i%29,3*i%29) for i in range(29)]
        self.assertEqual(envelope(words),(1,29,(0,0,0)))
        self.assertAlmostEqual(binomial_lower(4,1,1,2),5/16)
        self.assertEqual(binomial_lower(5,0,0,3),1)
        self.assertEqual(binomial_lower(5,4,3,3),0)

    def test_all_step_recipes_include_zero_initial_and_long_runs(self):
        self.assertEqual(len(set(RULES)),672)
        for rule in RULES:
            seq = [0,0,28,28,28,1,0,0]+list(range(29))
            self.assertEqual(transform(transform(seq,rule),rule,encrypt=True),seq)
            p = [rule[0]]*3+list(range(29))
            self.assertEqual(transform(transform(p,rule,encrypt=True),rule),p)

    def test_step_literal_linear_and_prime(self):
        for mode,skip,expected in [('linear',False,[21,1,21,3]),
                                   ('linear',True,[21,0,21,1]),
                                   ('prime',False,[21,2,21,6]),
                                   ('prime',True,[21,1,21,2])]:
            self.assertEqual(transform([0,1,1,2],(21,1,mode,skip,0)),expected)
        with self.assertRaises(ValueError):
            transform([0,29],RULES[0])
