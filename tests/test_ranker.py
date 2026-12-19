import unittest
from app.matching.ranker import score
from app.matching.geo import distance,point
from app.registry.freshness import freshness

class Ranker(unittest.TestCase):
    def test_distance(self):
        self.assertAlmostEqual(distance((0,0),(0,1)),111.195,2)
        self.assertEqual(distance((21,79),(21,79)),0)
        with self.assertRaises(ValueError): point(float("nan"),0)
    def test_formula(self):
        self.assertEqual(score("exact",0,1,1,1),100)
        self.assertEqual(score("conditional",0,1,1,1),79)
        self.assertGreater(score("exact",1,1,1,.5),score("exact",4,1,1,.5))
    def test_decay(self):
        self.assertLess(freshness(0,604800),freshness(550000,604800))
