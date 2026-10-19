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


    def test_setting_the_default_value_stores_nothing(self):
        # A sparse matrix does not store zeros, so writing 0 stores no node.
        self.matrix.set(1, 1, 0.0)
        self.assertEqual(self.matrix.size(), 0)
        self.assertEqual(self.matrix.get(1, 1), 0)

    def test_setting_the_default_value_removes_an_existing_cell(self):
        self.matrix.set(1, 1, 4.0)
        self.assertEqual(self.matrix.size(), 1)

        self.matrix.set(1, 1, 0.0)

        self.assertEqual(self.matrix.size(), 0)
        self.assertEqual(self.matrix.get(1, 1), 0)

    def test_remove_existing_cell(self):
        self.matrix.set(1, 2, 4.5)
        self.assertTrue(self.matrix.remove(1, 2))
        self.assertEqual(self.matrix.size(), 0)
        self.assertEqual(self.matrix.get(1, 2), 0)

    def test_remove_absent_cell_is_noop(self):
        self.assertFalse(self.matrix.remove(0, 0))
        self.assertEqual(self.matrix.size(), 0)
        self.matrix.set(1, 1, 2.0)
        self.assertFalse(self.matrix.remove(1, 2))
        self.assertEqual(self.matrix.size(), 1)
        self.assertEqual(self.matrix.get(1, 1), 2.0)

    def test_remove_only_affects_the_target_cell(self):
        self.matrix.set(0, 1, 1.0)
        self.matrix.set(0, 2, 2.0)
        self.matrix.set(1, 1, 3.0)

        self.assertTrue(self.matrix.remove(0, 1))
        self.assertEqual(self.matrix.size(), 2)
        self.assertEqual(self.matrix.get(0, 1), 0)
        self.assertEqual(self.matrix.get(0, 2), 2.0)
        self.assertEqual(self.matrix.get(1, 1), 3.0)

    def test_remove_out_of_bounds_raises_index_error(self):
        for row, col in [(-1, 0), (0, -1), (5, 0), (0, 5)]:
            with self.assertRaises(IndexError):
                self.matrix.remove(row, col)

    def test_set_after_remove_reinserts_cleanly(self):
        self.matrix.set(2, 3, 1.0)
        self.matrix.remove(2, 3)
        self.matrix.set(2, 3, 9.0)
        self.assertEqual(self.matrix.size(), 1)
        self.assertEqual(self.matrix.get(2, 3), 9.0)

    def test_removing_a_column_head_keeps_the_column_usable(self):
        # Unlinking must repair both the row list and the column list, including
        # the case where the removed node was the head of its column.
        self.matrix.set(0, 1, 1.0)
        self.matrix.set(1, 1, 2.0)
        self.matrix.set(2, 1, 3.0)

        self.assertTrue(self.matrix.remove(0, 1))
        self.assertEqual(self.matrix.size(), 2)
        self.assertEqual(self.matrix.get(0, 1), 0)
        self.assertEqual(self.matrix.get(1, 1), 2.0)
        self.assertEqual(self.matrix.get(2, 1), 3.0)

        # Re-inserting ahead of the new head must still work.
        self.matrix.set(0, 1, 7.0)
        self.assertEqual(self.matrix.size(), 3)
        self.assertEqual(self.matrix.get(0, 1), 7.0)
        self.assertEqual(self.matrix.get(1, 1), 2.0)
        self.assertEqual(self.matrix.get(2, 1), 3.0)

    def test_removing_a_row_head_keeps_the_row_usable(self):
        self.matrix.set(1, 0, 1.0)
        self.matrix.set(1, 2, 2.0)

        self.assertTrue(self.matrix.remove(1, 0))
        self.assertEqual(self.matrix.get(1, 0), 0)
        self.assertEqual(self.matrix.get(1, 2), 2.0)

        self.matrix.set(1, 0, 5.0)
        self.assertEqual(self.matrix.size(), 2)
        self.assertEqual(self.matrix.get(1, 0), 5.0)
        self.assertEqual(self.matrix.get(1, 2), 2.0)


if __name__ == "__main__":
    unittest.main()
