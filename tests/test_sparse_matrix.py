import unittest
from models.sparse_matrix import SparseMatrix


class TestSparseMatrix(unittest.TestCase):
    def setUp(self):
        self.matrix = SparseMatrix(n_rows=5, n_cols=5)

    def test_initial_state(self):
        self.assertEqual(self.matrix.size(), 0)
        self.assertEqual(self.matrix.n_rows, 5)
        self.assertEqual(self.matrix.n_cols, 5)
        self.assertEqual(self.matrix.get(0, 0), 0)

    def test_set_and_get(self):
        self.matrix.set(1, 2, 4.5)
        self.matrix.set(3, 4, 5.0)

        self.assertEqual(self.matrix.get(1, 2), 4.5)
        self.assertEqual(self.matrix.get(3, 4), 5.0)
        self.assertEqual(self.matrix.get(0, 0), 0)
        self.assertEqual(self.matrix.size(), 2)

    def test_overwrite_existing_cell(self):
        self.matrix.set(2, 2, 3.0)
        self.assertEqual(self.matrix.size(), 1)
        self.assertEqual(self.matrix.get(2, 2), 3.0)

        # Overwrite with different value
        self.matrix.set(2, 2, 4.0)
        self.assertEqual(self.matrix.size(), 1)
        self.assertEqual(self.matrix.get(2, 2), 4.0)

    def test_out_of_bounds_raises_index_error(self):
        with self.assertRaises(IndexError):
            self.matrix.set(-1, 0, 1.0)

        with self.assertRaises(IndexError):
            self.matrix.set(0, -1, 1.0)

        with self.assertRaises(IndexError):
            self.matrix.set(5, 0, 1.0)

        with self.assertRaises(IndexError):
            self.matrix.set(0, 5, 1.0)

    def test_custom_default_value(self):
        self.assertEqual(self.matrix.get(4, 4, default=-1.0), -1.0)

    def test_multiple_insertions_order(self):
        # Insert out of order
        self.matrix.set(0, 4, 1.0)
        self.matrix.set(0, 1, 2.0)
        self.matrix.set(0, 3, 3.0)

        self.assertEqual(self.matrix.get(0, 1), 2.0)
        self.assertEqual(self.matrix.get(0, 3), 3.0)
        self.assertEqual(self.matrix.get(0, 4), 1.0)
        self.assertEqual(self.matrix.size(), 3)


if __name__ == "__main__":
    unittest.main()
