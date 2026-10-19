"""Independent regression probes for odd/tasks/core-hardening.md (S1-S7).

Written by the verifier, not the implementer. Each test names the spec item it
covers. Nothing here is a restatement of the implementation's own tests: the
matrix probes validate the orthogonal structure itself after every mutation.
"""
import random
import unittest

from controllers.catalog_service import CatalogService, Profile
from models.bitset import BitSet
from models.movie import Movie
from models.recommender import LIKE_THRESHOLD, Recommender
from models.sparse_matrix import SparseMatrix


def assert_structure(testcase, matrix):
    """S2: the orthogonal lists must stay mutually consistent and ordered."""
    vals = {}
    row_nodes, col_nodes = [], []

    seen = []
    header = matrix._rows
    while header:
        seen.append(header.index)
        testcase.assertIsNotNone(header.first, f"empty row header {header.index} was not pruned")
        cols = []
        node = header.first
        while node:
            testcase.assertEqual(node.row, header.index)
            cols.append(node.col)
            row_nodes.append(node)
            node = node.right
        testcase.assertEqual(cols, sorted(cols), "row list not ordered")
        testcase.assertEqual(len(cols), len(set(cols)), "duplicate column in a row list")
        header = header.next
    testcase.assertEqual(seen, sorted(seen))
    testcase.assertEqual(len(seen), len(set(seen)))

    seen = []
    header = matrix._cols
    while header:
        seen.append(header.index)
        testcase.assertIsNotNone(header.first, f"empty col header {header.index} was not pruned")
        rows = []
        node = header.first
        while node:
            testcase.assertEqual(node.col, header.index)
            rows.append(node.row)
            col_nodes.append(node)
            node = node.down
        testcase.assertEqual(rows, sorted(rows), "column list not ordered")
        testcase.assertEqual(len(rows), len(set(rows)), "duplicate row in a column list")
        header = header.next
    testcase.assertEqual(seen, sorted(seen))

    # S2: both lists must reference the very same node objects, once each.
    testcase.assertEqual(sorted(map(id, row_nodes)), sorted(map(id, col_nodes)))
    testcase.assertEqual(len(row_nodes), matrix.size())
    for node in row_nodes:
        testcase.assertNotIn((node.row, node.col), vals)
        vals[(node.row, node.col)] = node.value
    for r in range(matrix.n_rows):
        for c in range(matrix.n_cols):
            testcase.assertEqual(matrix.get(r, c), vals.get((r, c), 0))


class TestSparseMatrixRemoveStructure(unittest.TestCase):
    """S2 — unlink from the middle of either list, drop a middle header."""

    def test_unlink_from_the_middle_of_a_column_list(self):
        matrix = SparseMatrix(n_rows=5, n_cols=1)
        for row in range(5):
            matrix.set(row, 0, float(row + 1))
        self.assertTrue(matrix.remove(2, 0))
        self.assertEqual(matrix.size(), 4)
        assert_structure(self, matrix)
        self.assertEqual(matrix.get(2, 0), 0)
        self.assertEqual([matrix.get(r, 0) for r in (0, 1, 3, 4)], [1.0, 2.0, 4.0, 5.0])
        matrix.set(2, 0, 9.0)
        assert_structure(self, matrix)

    def test_unlink_from_the_middle_of_a_row_list(self):
        matrix = SparseMatrix(n_rows=1, n_cols=5)
        for col in range(5):
            matrix.set(0, col, float(col + 1))
        self.assertTrue(matrix.remove(0, 2))
        self.assertEqual(matrix.size(), 4)
        assert_structure(self, matrix)
        self.assertEqual([matrix.get(0, c) for c in (0, 1, 3, 4)], [1.0, 2.0, 4.0, 5.0])

    def test_dropping_a_header_that_is_neither_head_nor_tail(self):
        matrix = SparseMatrix(n_rows=5, n_cols=5)
        for row in (0, 2, 4):
            matrix.set(row, 0, 1.0)
        matrix.remove(2, 0)
        headers = []
        header = matrix._rows
        while header:
            headers.append(header.index)
            header = header.next
        self.assertEqual(headers, [0, 4])
        assert_structure(self, matrix)

    def test_last_cell_of_a_row_leaves_the_column_header_occupied(self):
        matrix = SparseMatrix(n_rows=2, n_cols=1)
        matrix.set(0, 0, 1.0)
        matrix.set(1, 0, 2.0)
        matrix.remove(0, 0)
        self.assertIsNone(matrix._find_header(matrix._rows, 0, False)[0])
        self.assertIsNotNone(matrix._find_header(matrix._cols, 0, False)[0])
        assert_structure(self, matrix)

    def test_last_cell_of_a_column_leaves_the_row_header_occupied(self):
        matrix = SparseMatrix(n_rows=1, n_cols=2)
        matrix.set(0, 0, 1.0)
        matrix.set(0, 1, 2.0)
        matrix.remove(0, 0)
        self.assertIsNotNone(matrix._find_header(matrix._rows, 0, False)[0])
        self.assertIsNone(matrix._find_header(matrix._cols, 0, False)[0])
        assert_structure(self, matrix)

    def test_removing_every_cell_of_a_row_then_reinserting(self):
        matrix = SparseMatrix(n_rows=3, n_cols=3)
        for col in range(3):
            matrix.set(1, col, float(col + 1))
        for col in range(3):
            self.assertTrue(matrix.remove(1, col))
        self.assertEqual(matrix.size(), 0)
        assert_structure(self, matrix)
        matrix.set(1, 1, 9.0)
        self.assertEqual(matrix.get(1, 1), 9.0)
        self.assertEqual(matrix.size(), 1)
        assert_structure(self, matrix)

    def test_interleaved_remove_and_set_fuzz(self):
        matrix = SparseMatrix(n_rows=4, n_cols=4)
        model = {}
        rnd = random.Random(1234)
        for _ in range(300):
            row, col = rnd.randrange(4), rnd.randrange(4)
            if rnd.random() < 0.55:
                value = round(rnd.uniform(1, 5), 2)
                matrix.set(row, col, value)
                model[(row, col)] = value
            else:
                self.assertEqual(matrix.remove(row, col), (row, col) in model)
                model.pop((row, col), None)
            assert_structure(self, matrix)
            self.assertEqual(matrix.size(), len(model))

    def test_remove_contract_boundaries(self):
        matrix = SparseMatrix(n_rows=2, n_cols=2)
        size = matrix.size()
        self.assertIs(matrix.remove(0, 0), False)
        self.assertEqual(matrix.size(), size)
        for row, col in ((-1, 0), (0, -1), (2, 0), (0, 2)):
            with self.assertRaises(IndexError):
                matrix.remove(row, col)

    def test_set_zero_stores_nothing(self):
        """S1 verbatim trigger: `set(r, c, 0.0)` must not leave a node behind.

        A sparse matrix does not store zeros, so writing the default value is a
        removal. Storing it anyway made size() and every occupancy-derived
        metric count a cell that carries no value.
        """
        matrix = SparseMatrix(n_rows=2, n_cols=2)

        matrix.set(0, 0, 0.0)

        self.assertEqual(matrix.size(), 0)
        self.assertEqual(matrix.get(0, 0), 0.0)

    def test_set_zero_clears_an_existing_cell(self):
        matrix = SparseMatrix(n_rows=2, n_cols=2)
        matrix.set(0, 0, 4.0)

        matrix.set(0, 0, 0.0)

        self.assertEqual(matrix.size(), 0)
        self.assertEqual(matrix.get(0, 0), 0.0)

    def test_set_and_remove_keep_the_no_empty_header_invariant(self):
        matrix = SparseMatrix(n_rows=3, n_cols=3)
        matrix.set(0, 0, 1.0)
        matrix.set(1, 0, 1.0)
        matrix.set(1, 1, 1.0)
        matrix.remove(1, 0)
        matrix.remove(1, 1)
        matrix.remove(0, 0)
        self.assertEqual(matrix.size(), 0)
        self.assertIsNone(matrix._rows)
        self.assertIsNone(matrix._cols)
        assert_structure(self, matrix)


class TestServiceInvariants(unittest.TestCase):
    """S1 — size() must equal the number of cells whose value differs from 0."""

    def assert_invariant(self, service):
        counted = 0
        for row in range(len(service.profiles)):
            bits = set()
            for col in range(len(service.movies)):
                if service.matrix.get(row, col, default=0.0) != 0.0:
                    counted += 1
                    bits.add(col)
            self.assertEqual(set(service.bitsets[row]), bits)
        self.assertEqual(service.matrix.size(), counted)

    def test_random_rate_and_remove_rating_sequence(self):
        service = CatalogService()
        rnd = random.Random(99)
        for _ in range(400):
            profile = rnd.choice(service.profiles)
            movie = rnd.choice(service.movies)
            if rnd.random() < 0.6:
                service.rate(profile.id, movie.id, round(rnd.uniform(1.0, 5.0), 2))
            else:
                service.remove_rating(profile.id, movie.id)
            self.assert_invariant(service)

    def test_remove_rating_frees_the_cell_and_is_idempotent(self):
        service = CatalogService()
        before = service.matrix.size()
        service.remove_rating(0, 0)
        after_one = service.matrix.size()
        service.remove_rating(0, 0)
        self.assertEqual(after_one, before - 1)
        self.assertEqual(service.matrix.size(), after_one)
        self.assert_invariant(service)


class TestIdentityMapping(unittest.TestCase):
    """S6 — ids that are neither sequential nor ordered round-trip everywhere."""

    def setUp(self):
        # row 0 = id 42 'Luis', row 1 = id 10 'Ana'
        # col 0 = id 999 'Gamma', col 1 = id 100 'Alpha', col 2 = id 7 'Beta'
        self.service = CatalogService(
            profiles=[Profile(42, "Luis", "#0f0"), Profile(10, "Ana", "#f00")],
            movies=[
                Movie(999, "Gamma", 1, 2002, "g"),
                Movie(100, "Alpha", 1, 2000, "a"),
                Movie(7, "Beta", 1, 2001, "b"),
            ],
            initial_ratings=[],
        )
        self.service.rate(10, 7, 5.0)
        self.service.rate(42, 7, 5.0)
        self.service.rate(42, 999, 5.0)

    def test_every_method_round_trips_the_ids(self):
        service = self.service
        self.assertEqual(service.get_rating(10, 7), 5.0)
        self.assertEqual(service.get_rating(10, 999), 0.0)
        self.assertEqual(service.get_rating(10, 100), 0.0)
        self.assertEqual(service.rated_count(10), 1)
        self.assertEqual(service.rated_count(42), 2)
        self.assertEqual([m.title for m, _ in service.get_user_ratings(10)], ["Beta"])
        self.assertEqual([m.title for m, _ in service.get_user_ratings(42)], ["Gamma", "Beta"])

    def test_recommendation_names_the_right_movie_and_profile(self):
        recommendations, similars, candidates = self.service.get_recommendations(10, k=5)
        self.assertEqual(candidates, 1)
        self.assertEqual([(m.id, m.title) for m, _, _ in recommendations], [(999, "Gamma")])
        self.assertAlmostEqual(recommendations[0][1], 5.0, places=6)
        self.assertEqual([name for name, _ in similars], ["Luis"])
        self.assertIn("Luis", recommendations[0][2])

    def test_removal_targets_the_right_movie(self):
        self.service.remove_rating(10, 7)
        self.assertEqual(self.service.get_rating(10, 7), 0.0)
        self.assertEqual(self.service.rated_count(10), 0)


class TestRatingValidation(unittest.TestCase):
    """S5 — rejection must leave every piece of state untouched."""

    def setUp(self):
        self.service = CatalogService(
            profiles=[Profile(10, "Ana", "#000")],
            movies=[Movie(100, "Alpha", 1, 2000, "d"), Movie(7, "Beta", 1, 2001, "d")],
            initial_ratings=[],
        )

    def snapshot(self):
        return (
            self.service.matrix.size(),
            tuple(sorted((p.id, m.id, self.service.get_rating(p.id, m.id))
                         for p in self.service.profiles for m in self.service.movies)),
            tuple(sorted((k, tuple(v)) for k, v in self.service.bitsets.items())),
        )

    def test_out_of_range_and_non_numeric_are_rejected_without_side_effects(self):
        for rating in (0.9, 5.1, 0.0, -3.0, 99.0, "cinco", None, [1.0], float("nan"), float("inf")):
            before = self.snapshot()
            with self.assertRaises(ValueError, msg=f"rating {rating!r} was accepted"):
                self.service.rate(10, 100, rating)
            self.assertEqual(self.snapshot(), before, f"rating {rating!r} mutated state")

    def test_a_rejected_call_cannot_leave_a_cell_behind(self):
        self.service.rate(10, 100, 4.0)
        occupied = self.service.matrix.size()
        with self.assertRaises(ValueError):
            self.service.rate(10, 7, 99.0)
        self.assertEqual(self.service.matrix.size(), occupied)
        self.assertEqual(self.service.rated_count(10), 1)

    def test_messages_name_the_offending_argument(self):
        cases = (((10, 100, 9.0), "rating"), ((999, 100, 4.0), "user_id"),
                 ((10, 999, 4.0), "movie_id"), ((10, 100, "x"), "rating"))
        for args, word in cases:
            with self.assertRaises(ValueError) as ctx:
                self.service.rate(*args)
            self.assertIn(word, str(ctx.exception))

    def test_boundaries_and_fractions_are_accepted(self):
        self.service.rate(10, 100, 1.0)
        self.service.rate(10, 7, 5.0)
        self.service.rate(10, 100, 4.5)
        self.assertEqual(self.service.get_rating(10, 100), 4.5)
        self.assertEqual(self.service.get_rating(10, 7), 5.0)


class TestTastePolicy(unittest.TestCase):
    """S4 — one taste policy for similarity and candidates."""

    def build(self, n_users, n_items, ratings):
        matrix = SparseMatrix(n_users, n_items)
        bitsets = {u: BitSet() for u in range(n_users)}
        for user, item, value in ratings:
            matrix.set(user, item, value)
            bitsets[user].add(item)
        return Recommender(matrix, bitsets)

    def test_five_versus_one_is_no_shared_taste(self):
        recommender = self.build(2, 3, [(0, 0, 5.0), (1, 0, 1.0)])
        self.assertEqual(recommender.liked_items(0).jaccard(recommender.liked_items(1)), 0.0)
        self.assertEqual(recommender.get_similar_users(0), [])

    def test_the_threshold_boundary_is_inclusive(self):
        for value, liked in ((3.5, True), (3.4999, False), (4.0, True)):
            with self.subTest(value=value):
                recommender = self.build(1, 1, [(0, 0, value)])
                self.assertEqual(bool(recommender.liked_items(0).count()), liked)

    def test_a_below_threshold_rating_never_becomes_a_candidate(self):
        recommender = self.build(2, 3, [(0, 0, 5.0), (1, 0, 5.0), (1, 2, 1.0)])
        recommendations, _, candidates = recommender.recommend(0, k=5)
        self.assertEqual(recommendations, [])
        self.assertEqual(candidates, 0)

    def test_a_low_rating_is_still_a_recorded_rating(self):
        service = CatalogService(
            profiles=[Profile(1, "Ana", "#a"), Profile(2, "Luis", "#b")],
            movies=[Movie(50, "Alpha", 1, 2000, ""), Movie(60, "Beta", 1, 2001, "")],
            initial_ratings=[],
        )
        service.rate(1, 50, 1.0)
        self.assertEqual([(m.title, s) for m, s in service.get_user_ratings(1)], [("Alpha", 1.0)])
        self.assertEqual(service.rated_count(1), 1)
        self.assertEqual(service.recommender.liked_items(service._row(1)).count(), 0)
        service.rate(2, 50, 5.0)
        self.assertEqual(service.get_recommendations(1)[1], [])


class TestWeightedMean(unittest.TestCase):
    """S3 — the predicted score is sum(rating * similarity) / sum(similarity)."""

    def build(self, n_users, n_items, ratings):
        matrix = SparseMatrix(n_users, n_items)
        bitsets = {u: BitSet() for u in range(n_users)}
        for user, item, value in ratings:
            matrix.set(user, item, value)
            bitsets[user].add(item)
        return Recommender(matrix, bitsets)

    def test_two_neighbours_with_different_similarities_and_ratings(self):
        # target likes {0, 1}; neighbour 1 likes {0, 2, 3} (sim 1/4) and rates item 2 at 4.0;
        # neighbour 2 likes {0, 2} (sim 1/3) and rates item 2 at 5.0.
        recommender = self.build(3, 4, [
            (0, 0, 5.0), (0, 1, 5.0),
            (1, 0, 5.0), (1, 2, 4.0), (1, 3, 4.5),
            (2, 0, 5.0), (2, 2, 5.0),
        ])
        self.assertEqual(dict(recommender.get_similar_users(0)), {1: 0.25, 2: 1 / 3})
        scores = {item: score for item, score, _ in recommender.recommend(0, k=5)[0]}
        self.assertAlmostEqual(scores[2], (4.0 * 0.25 + 5.0 * (1 / 3)) / (0.25 + 1 / 3), places=9)
        self.assertAlmostEqual(scores[2], 32 / 7, places=9)
        self.assertAlmostEqual(scores[3], 4.5, places=9)  # single contributor

    def test_three_neighbours_with_distinct_similarities(self):
        recommender = self.build(4, 10, [
            (0, 0, 5.0),
            (1, 0, 5.0), (1, 9, 5.0),
            (2, 0, 5.0), (2, 1, 5.0), (2, 9, 4.0),
            (3, 0, 5.0), (3, 1, 5.0), (3, 2, 5.0), (3, 9, 3.6),
        ])
        self.assertEqual(dict(recommender.get_similar_users(0)), {1: 0.5, 2: 1 / 3, 3: 0.25})
        scores = {item: score for item, score, _ in recommender.recommend(0, k=5)[0]}
        expected = (5.0 * 0.5 + 4.0 * (1 / 3) + 3.6 * 0.25) / (0.5 + 1 / 3 + 0.25)
        self.assertAlmostEqual(scores[9], expected, places=9)

    def test_two_loving_neighbours_do_not_dilute_the_score(self):
        recommender = self.build(3, 3, [
            (0, 0, 5.0),
            (1, 0, 5.0), (1, 2, 5.0),
            (2, 0, 5.0), (2, 2, 5.0),
        ])
        recommendations, _, _ = recommender.recommend(0, k=5)
        self.assertEqual(len(recommendations), 1)
        self.assertAlmostEqual(recommendations[0][1], 5.0, places=6)

    def test_an_additional_same_rating_neighbour_never_lowers_the_score(self):
        def score(neighbour_count):
            ratings = [(0, 0, 5.0), (0, 1, 5.0)]
            for neighbour in range(1, 1 + neighbour_count):
                ratings += [(neighbour, 0, 5.0), (neighbour, 1, 5.0), (neighbour, 2, 5.0)]
            recommender = self.build(1 + neighbour_count, 3, ratings)
            return {item: s for item, s, _ in recommender.recommend(0, k=5)[0]}[2]

        self.assertAlmostEqual(score(1), 5.0, places=6)
        self.assertAlmostEqual(score(2), 5.0, places=6)
        self.assertGreaterEqual(score(4), score(1) - 1e-12)

    def test_more_similar_lukewarm_neighbour_is_characterised(self):
        """S3 sub-clause "a more similar neighbour must never lower the score" — pinned.

        The weighted mean lowers the score whenever the added neighbour's rating is
        below the current score, even if it is above the like threshold and more
        similar. Recorded so the acceptance wording can be reconciled: this is the
        direct arithmetic consequence of the formula S3 itself mandates.
        """
        def score(extra):
            ratings = [(0, 0, 5.0), (0, 1, 5.0), (0, 2, 5.0), (0, 3, 5.0),
                       (1, 0, 5.0), (1, 1, 5.0), (1, 9, 5.0)] + extra
            recommender = self.build(2 + (1 if extra else 0), 10, ratings)
            sims = dict(recommender.get_similar_users(0))
            return sims, {item: s for item, s, _ in recommender.recommend(0, k=5)[0]}[9]

        sims_before, before = score([])
        sims_after, after = score([(2, 0, 5.0), (2, 1, 5.0), (2, 2, 5.0), (2, 3, 5.0), (2, 9, 3.8)])
        self.assertAlmostEqual(sims_before[1], 0.4, places=9)
        self.assertAlmostEqual(sims_after[2], 0.8, places=9)
        self.assertGreater(sims_after[2], sims_before[1])
        self.assertAlmostEqual(before, 5.0, places=6)
        expected = (5.0 * 0.4 + 3.8 * 0.8) / (0.4 + 0.8)
        self.assertAlmostEqual(after, expected, places=9)
        self.assertLess(after, before)


class TestLikeThresholdExposure(unittest.TestCase):
    """S7 — one shared named constant, and it must reach the similarity maths."""

    def test_the_constant_is_the_same_object_in_both_modules(self):
        import controllers.catalog_service as service_module
        import models.recommender as model_module

        self.assertEqual(LIKE_THRESHOLD, 3.5)
        self.assertIs(model_module.LIKE_THRESHOLD, service_module.LIKE_THRESHOLD)

    def test_threshold_changes_the_similarity_value_not_just_the_candidates(self):
        service = CatalogService(
            profiles=[Profile(0, "Ana", "#a"), Profile(1, "Luis", "#b")],
            movies=[Movie(0, "I0", 1, 2000, ""), Movie(1, "I1", 1, 2001, ""),
                    Movie(2, "I2", 1, 2002, "")],
            initial_ratings=[(0, 0, 5.0), (0, 1, 4.0),
                             (1, 0, 5.0), (1, 1, 4.0), (1, 2, 5.0)],
        )
        _, default_sims, default_candidates = service.get_recommendations(0, k=5)
        _, strict_sims, strict_candidates = service.get_recommendations(0, k=5, like_threshold=4.5)
        self.assertAlmostEqual(default_sims[0][1], 2 / 3, places=9)
        self.assertAlmostEqual(strict_sims[0][1], 0.5, places=9)
        self.assertNotEqual(default_sims[0][1], strict_sims[0][1])
        self.assertEqual(default_candidates, strict_candidates)

    def test_the_default_is_the_named_constant(self):
        service = CatalogService()
        self.assertEqual(
            service.get_recommendations(0, k=5),
            service.get_recommendations(0, k=5, like_threshold=LIKE_THRESHOLD),
        )


if __name__ == "__main__":
    unittest.main()
