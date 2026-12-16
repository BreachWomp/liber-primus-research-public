import unittest

from liberprimus.curvature import interior_outputs,running,steps


class CurvatureTests(unittest.TestCase):
    def test_roundtrip(self):
        for state in ((0,0,0),(28,15,4)):
            for sign in (-1,1):
                p = list(range(29))+[2,0,0,18]
                k = [(j*j+11)%29 for j in range(29)]
                c = running(p,k,sign,decrypt=False,state=state)
                self.assertEqual(p,running(c,k,sign,state=state))
                self.assertEqual(interior_outputs(c),steps(steps(c))[2:])
                self.assertEqual(interior_outputs(c),[(sign*(x-k[y]))%29 for y,x in zip(p[1:],p[2:])])

    def test_initials(self):
        self.assertEqual(steps([0,5,4],28),[1,5,28])
        self.assertEqual(running([6,8,7],[1]*29,state=(3,2,7)),[2,0,27])
        self.assertEqual(interior_outputs([4]),[])
        self.assertEqual(running([],[3]*29),[])

    def test_affine_invariance(self):
        s = [3,0,9,7,5,10,26,4,0]
        self.assertEqual(interior_outputs(s),interior_outputs([(x+7*i+8)%29 for i,x in enumerate(s)]))

    def test_bounds(self):
        for n in range(4,8):
            p = [1,2,3,4,5,6,7,8]*4
            c = running(p,list(range(29)),decrypt=False)
            q = interior_outputs(c)
            for i in range(1,len(p)-n+1):
                for j in range(1,i):
                    if p[i:i+n]==p[j:j+n]:
                        self.assertEqual(q[i-1:i+n-2],q[j-1:j+n-2])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            running([0],[0]*28)
        with self.assertRaises(ValueError):
            running([0],[0]*29,state=(0,0,29))
        with self.assertRaises(ValueError):
            interior_outputs([2,4,29])
