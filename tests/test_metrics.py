import unittest

from models.metrics import Metrics


class TestMetricsMath(unittest.TestCase):
    """Hand-computed values, so the panel on screen is never taken on trust.

    Every expected number below is worked out by hand in the comment above it.
    """

    def test_sparsity_counts_the_occupied_share(self):
        # 20 of 5 * 15 = 75 cells -> 26.666...%
        self.assertAlmostEqual(Metrics.calculate_sparsity(20, 5, 15), 26.6666666, places=5)

    def test_sparsity_of_a_matrix_with_no_cells_is_zero(self):
        # Guards the division: an empty catalog must not raise.
        self.assertEqual(Metrics.calculate_sparsity(0, 0, 0), 0.0)

    def test_dense_bytes(self):
        # 5 rows * 15 cols * 8 bytes per double = 600
        self.assertEqual(Metrics.memory_dense_bytes(5, 15), 600)

    def test_sparse_bytes_counts_headers_and_nodes(self):
        # headers (5 + 15) * 24 = 480 ; nodes 20 * 32 = 640 ; total 1120
        self.assertEqual(Metrics.memory_sparse_bytes(20, 5, 15), 1120)

    def test_savings_report_a_loss_when_the_matrix_is_not_sparse_enough(self):
        # 600 dense vs 1120 sparse -> -86.666...%. Clamping this to zero would
        # hide the fact that the sparse representation costs more here.
        self.assertAlmostEqual(
            Metrics.memory_savings_percentage(600, 1120), -86.6666666, places=5
        )

    def test_savings_are_positive_for_a_genuinely_sparse_matrix(self):
        # 1000 rows x 20 cols with 40 occupied:
        #   dense  = 1000 * 20 * 8            = 160000
        #   sparse = 1020 * 24 + 40 * 32      = 24480 + 1280 = 25760
        #   saved  = (160000 - 25760) / 160000 * 100 = 83.9%
        dense = Metrics.memory_dense_bytes(1000, 20)
        sparse = Metrics.memory_sparse_bytes(40, 1000, 20)

        self.assertEqual(dense, 160000)
        self.assertEqual(sparse, 25760)
        self.assertAlmostEqual(
            Metrics.memory_savings_percentage(dense, sparse), 83.9, places=5
        )

    def test_savings_of_a_zero_byte_dense_array_do_not_divide_by_zero(self):
        self.assertEqual(Metrics.memory_savings_percentage(0, 0), 0.0)

    def test_metrics_does_not_duplicate_the_bitset_jaccard(self):
        # BitSet.jaccard is the real implementation; a second name for the same
        # computation only makes a reader wonder which one to trust.
        self.assertFalse(hasattr(Metrics, "jaccard_similarity"))


if __name__ == "__main__":
    unittest.main()
