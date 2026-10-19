import unittest
from models.bitset import BitSet


class TestBitSet(unittest.TestCase):
    def setUp(self):
        self.bitset = BitSet()

    def test_initial_state(self):
        self.assertEqual(self.bitset.count(), 0)
        self.assertFalse(self.bitset.contains(0))
        self.assertEqual(list(self.bitset), [])

    def test_add_and_contains(self):
        self.bitset.add(2)
        self.bitset.add(5)
        self.assertTrue(self.bitset.contains(2))
        self.assertTrue(self.bitset.contains(5))
        self.assertFalse(self.bitset.contains(3))
        self.assertEqual(self.bitset.count(), 2)

    def test_remove(self):
        self.bitset.add(4)
        self.assertTrue(self.bitset.contains(4))
        self.bitset.remove(4)
        self.assertFalse(self.bitset.contains(4))
        self.assertEqual(self.bitset.count(), 0)

    def test_iteration_order(self):
        self.bitset.add(10)
        self.bitset.add(2)
        self.bitset.add(7)
        self.assertEqual(list(self.bitset), [2, 7, 10])

    def test_set_operations(self):
        b1 = BitSet()
        b1.add(1)
        b1.add(2)
        b1.add(3)

        b2 = BitSet()
        b2.add(2)
        b2.add(3)
        b2.add(4)

        # Intersection (AND): {2, 3}
        inter = b1.intersection(b2)
        self.assertEqual(list(inter), [2, 3])

        # Union (OR): {1, 2, 3, 4}
        union = b1.union(b2)
        self.assertEqual(list(union), [1, 2, 3, 4])

        # Difference (AND NOT): {1}
        diff = b1.difference(b2)
        self.assertEqual(list(diff), [1])

        # Symmetric difference (XOR): {1, 4}
        sym_diff = b1.symmetric_difference(b2)
        self.assertEqual(list(sym_diff), [1, 4])

    def test_jaccard_similarity(self):
        b1 = BitSet()
        b1.add(0)
        b1.add(1)

        b2 = BitSet()
        b2.add(1)
        b2.add(2)

        # Inter: {1} (size 1), Union: {0, 1, 2} (size 3) => 1/3 ~ 0.3333
        self.assertAlmostEqual(b1.jaccard(b2), 1.0 / 3.0, places=4)

        # Identical
        self.assertEqual(b1.jaccard(b1), 1.0)

        # Disjoint
        b3 = BitSet()
        b3.add(5)
        self.assertEqual(b1.jaccard(b3), 0.0)

        # Both empty
        empty1 = BitSet()
        empty2 = BitSet()
        self.assertEqual(empty1.jaccard(empty2), 0.0)


if __name__ == "__main__":
    unittest.main()
