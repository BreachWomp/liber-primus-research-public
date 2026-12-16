import itertools
import unittest

from liberprimus.word_orbits import index_words, matches, profiles


class WordOrbitTests(unittest.TestCase):
    def test_constant_and_nonconstant_contrasts_against_literal_search(self):
        words = [(0, 0, 0, 0), (1, 5, 9, 13), (0, 1, 0, 4), (7, 8, 7, 11)]
        index = index_words(words)
        for cipher in ((9, 9, 9, 9), (0, 1, 0, 4), (28, 27, 26, 25), (2, 4, 3, 5)):
            expected = set()
            for a, b, k in itertools.product(range(1, 29), range(29), range(29)):
                decoded = tuple((a*x+b*j+k)%29 for j, x in enumerate(cipher))
                if decoded in words:
                    expected.add((a, b, k, decoded))
            self.assertEqual(set(matches(cipher, index)), expected)

    def test_rotated_scores_against_direct_sliding_and_duplicate_word_choices(self):
        c = [5, 3, 1, 7, 4, 8, 0, 2, 6, 9]
        words = [(3, 1, 7, 4), (4, 2, 8, 5), (9, 5, 3, 1), (4, 25, 2, 4)]
        index = index_words(words)
        result = profiles(c, [1, 5, 9, 10], index)
        maxima = []
        for offset in range(len(c)):
            x = c[offset:]+c[:offset]
            d = [(v-u)%29 for v, u in zip(x, [0]+x[:-1])]
            scores = {}
            for mode, seq in enumerate((x, d)):
                for pos in (1, 5):
                    rules = {(a,b) for a,b,_,_ in matches(seq[pos:pos+4],index)}
                    for a,b in rules:
                        key = (mode,a,b)
                        scores[key] = scores.get(key,0)+4
            maxima.append(max(scores.values(),default=0))
        self.assertEqual(result['maxima'], maxima)
        self.assertEqual(result['eligible_runes'], 8)

    def test_first_segment_is_unscored_even_if_a_known_word(self):
        result = profiles([1, 2, 3, 4, 7], [4, 5], index_words([(1, 2, 3, 4)]))
        self.assertEqual(result['maxima'], [0]*5)
        self.assertEqual(result['tie_count'], 1624)
        self.assertEqual(result['matches'], [])
