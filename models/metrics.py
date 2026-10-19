class Metrics:
    """Mathematical and algorithmic metrics for sparse matrices, bitsets, and memory consumption."""

    @staticmethod
    def calculate_sparsity(occupied: int, n_rows: int, n_cols: int) -> float:
        """Calculates the percentage of occupied cells in a matrix."""
        total = n_rows * n_cols
        if total == 0:
            return 0.0
        return (occupied / total) * 100.0

    @staticmethod
    def memory_dense_bytes(n_rows: int, n_cols: int, element_bytes: int = 8) -> int:
        """Estimates RAM required for a dense contiguous 2D array."""
        return n_rows * n_cols * element_bytes

    @staticmethod
    def memory_sparse_bytes(
        occupied: int,
        n_rows: int,
        n_cols: int,
        node_bytes: int = 32,
        header_bytes: int = 24,
    ) -> int:
        """Estimates RAM required for an orthogonal sparse matrix (headers + nodes)."""
        headers_cost = (n_rows + n_cols) * header_bytes
        nodes_cost = occupied * node_bytes
        return headers_cost + nodes_cost

    @staticmethod
    def memory_savings_percentage(dense_bytes: int, sparse_bytes: int) -> float:
        """Calculates memory saved by using a sparse representation over a dense matrix."""
        if dense_bytes == 0:
            return 0.0
        savings = (dense_bytes - sparse_bytes) / dense_bytes * 100.0
        return max(0.0, savings)

    @staticmethod
    def jaccard_similarity(bitset_a, bitset_b) -> float:
        """Calculates Jaccard coefficient between two BitSets: |A ∩ B| / |A ∪ B|."""
        return bitset_a.jaccard(bitset_b)
