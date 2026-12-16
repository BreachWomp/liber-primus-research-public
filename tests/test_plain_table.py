import unittest

from liberprimus.plain_table import reconstruct, transform
from liberprimus.distinct import excess_law


class PlainTableTests(unittest.TestCase):
    def test_roundtrip(self):
        key = [(j*j+3)%29 for j in range(29)]
        p = list(range(29))+[2,0,9,28]
        for sign in (-1,1):
            for diff in (True,False):
                c = transform(p,key,sign,difference=diff,decrypt=False)
                self.assertEqual(p,transform(c,key,sign,difference=diff))
                self.assertEqual(key,reconstruct(p,c,sign,difference=diff))

    def test_zero_and_unseen(self):
        self.assertEqual([0,5]+[None]*27,reconstruct([1,8],[1,4]))
        self.assertIsNone(reconstruct([0,0],[0,1]))
        self.assertEqual(reconstruct([],[]),[None]*29)

    def test_necessary_signature(self):
        p = [9,0,4,8,2,7,0,4,8,2]
        for diff in (True,False):
            c = transform(p,list(range(29)),-1,difference=diff,decrypt=False)
            x = [(y-z)%29 for y,z in zip(c,[0]+c)] if diff else c
            self.assertNotEqual(x[1],x[6])
            self.assertEqual(x[2:5],x[7:10])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            transform([],list(range(28)))
        with self.assertRaises(ValueError):
            reconstruct([1],[])
        with self.assertRaises(ValueError):
            transform([29],[0]*29)

    def test_excess(self):
        law = excess_law([1,3],3,3)
        self.assertEqual(law[3],[0,36/64,28/64,0])
        self.assertEqual(law[2][:1],excess_law([1,3],2,0)[2])
        with self.assertRaises(ValueError):
            excess_law([1,0],2,2)


if __name__=='__main__':
    unittest.main()
