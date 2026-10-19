import unittest

from controllers.catalog_service import (
    PROFILES,
    LIKE_THRESHOLD,
    CatalogService,
    Profile,
)
from models.movie import CATALOG, GENRE_DRAMA, Movie


class TestRatingRemoval(unittest.TestCase):
    """Removing a rating must free the stored cell, not just zero it."""

    def setUp(self):
        self.service = CatalogService()

    def test_remove_rating_frees_the_matrix_cell(self):
        self.service.rate(0, 5, 4.0)
        self.assertEqual(self.service.get_rating(0, 5), 4.0)
        occupied_before = self.service.matrix.size()

        self.service.remove_rating(0, 5)

        self.assertEqual(self.service.get_rating(0, 5), 0.0)
        self.assertEqual(self.service.matrix.size(), occupied_before - 1)

    def test_remove_rating_clears_the_profile_bit(self):
        self.service.rate(0, 5, 4.0)
        self.assertTrue(self.service.bitsets[0].contains(5))

        self.service.remove_rating(0, 5)

        self.assertFalse(self.service.bitsets[0].contains(5))

    def test_remove_rating_is_idempotent(self):
        self.service.rate(0, 5, 4.0)
        self.service.remove_rating(0, 5)
        occupied_once = self.service.matrix.size()

        self.service.remove_rating(0, 5)

        self.assertEqual(self.service.matrix.size(), occupied_once)

    def test_size_equals_the_number_of_cells_with_a_real_value(self):
        self.service.rate(0, 5, 4.0)
        self.service.rate(0, 6, 2.0)
        self.service.remove_rating(0, 5)

        counted = sum(
            1
            for user_index in range(len(self.service.profiles))
            for movie_index in range(len(self.service.movies))
            if self.service.get_rating(user_index, movie_index) != 0.0
        )

        self.assertEqual(self.service.matrix.size(), counted)


class TestIdentityMapping(unittest.TestCase):
    """Public methods take Movie.id / Profile.id; internal slots are positional.

    Ids are deliberately non-sequential and out of order here. Any code that
    treats an id as an index picks the wrong movie, which is silent corruption.
    """

    def setUp(self):
        self.profiles = [
            Profile(10, "Ana", "#E50914"),
            Profile(42, "Luis", "#2F6FEB"),
        ]
        self.movies = [
            Movie(100, "Alpha", GENRE_DRAMA, 2000, "La primera."),
            Movie(7, "Beta", GENRE_DRAMA, 2001, "La segunda."),
            Movie(999, "Gamma", GENRE_DRAMA, 2002, "La tercera."),
        ]
        self.service = CatalogService(
            profiles=self.profiles,
            movies=self.movies,
            initial_ratings=[],
        )

    def test_rating_lands_on_the_right_movie(self):
        self.service.rate(10, 999, 5.0)

        self.assertEqual(self.service.get_rating(10, 999), 5.0)
        self.assertEqual(self.service.get_rating(10, 100), 0.0)
        self.assertEqual(self.service.get_rating(10, 7), 0.0)

    def test_rated_movies_report_the_right_titles(self):
        self.service.rate(10, 999, 5.0)
        self.service.rate(10, 100, 4.0)

        rated = self.service.get_user_ratings(10)

        self.assertEqual([movie.title for movie, _ in rated], ["Alpha", "Gamma"])
        self.assertEqual([score for _, score in rated], [4.0, 5.0])

    def test_removal_targets_the_right_movie(self):
        self.service.rate(10, 7, 4.0)
        self.service.rate(10, 100, 5.0)

        self.service.remove_rating(10, 7)

        self.assertEqual(self.service.get_rating(10, 7), 0.0)
        self.assertEqual(self.service.get_rating(10, 100), 5.0)
        self.assertEqual(self.service.rated_count(10), 1)

    def test_unknown_user_raises_value_error(self):
        with self.assertRaises(ValueError):
            self.service.rate(12345, 100, 4.0)

    def test_unknown_movie_raises_value_error(self):
        with self.assertRaises(ValueError):
            self.service.rate(10, 12345, 4.0)

    def test_unknown_user_raises_on_reads_too(self):
        with self.assertRaises(ValueError):
            self.service.get_rating(12345, 100)
        with self.assertRaises(ValueError):
            self.service.get_user_ratings(12345)
        with self.assertRaises(ValueError):
            self.service.rated_count(12345)

    def test_recommendation_reasons_name_the_right_movie_and_profile(self):
        self.service.rate(10, 100, 5.0)
        self.service.rate(10, 7, 4.0)
        self.service.rate(42, 100, 5.0)
        self.service.rate(42, 7, 4.5)
        self.service.rate(42, 999, 5.0)

        recommendations, similars, _ = self.service.get_recommendations(10, k=5)

        self.assertEqual(similars, [("Luis", similars[0][1])])
        self.assertAlmostEqual(similars[0][1], 2.0 / 3.0, places=4)

        self.assertEqual(len(recommendations), 1)
        movie, score, reason = recommendations[0]
        self.assertEqual(movie.title, "Gamma")
        self.assertAlmostEqual(score, 5.0, places=4)
        self.assertIn("Luis", reason)

    def test_injected_catalog_does_not_alias_the_module_constants(self):
        service = CatalogService(initial_ratings=[])

        self.assertIsNot(service.profiles, PROFILES)
        self.assertIsNot(service.movies, CATALOG)
        self.assertNotIn(self.profiles[0], service.profiles)

    def test_duplicate_profile_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            CatalogService(
                profiles=[
                    Profile(10, "Ana", "#E50914"),
                    Profile(10, "Luis", "#2F6FEB"),
                ],
                movies=[Movie(100, "Alpha", GENRE_DRAMA, 2000, "La primera.")],
                initial_ratings=[],
            )

    def test_duplicate_movie_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            CatalogService(
                profiles=[Profile(10, "Ana", "#E50914")],
                movies=[
                    Movie(100, "Alpha", GENRE_DRAMA, 2000, "La primera."),
                    Movie(100, "Beta", GENRE_DRAMA, 2001, "La segunda."),
                ],
                initial_ratings=[],
            )

    def test_two_services_do_not_share_lists(self):
        first = CatalogService()
        second = CatalogService()

        self.assertIsNot(first.profiles, second.profiles)
        self.assertIsNot(first.movies, second.movies)

        first.rate(0, 14, 5.0)
        self.assertEqual(second.get_rating(0, 14), 0.0)


class TestRatingValidation(unittest.TestCase):
    """rate() must reject a rating outside the 1.0-5.0 scale without touching state."""

    def setUp(self):
        self.service = CatalogService(
            profiles=[Profile(10, "Ana", "#E50914")],
            movies=[
                Movie(100, "Alpha", GENRE_DRAMA, 2000, "La primera."),
                Movie(7, "Beta", GENRE_DRAMA, 2001, "La segunda."),
            ],
            initial_ratings=[],
        )

    def test_rating_above_the_scale_raises(self):
        with self.assertRaises(ValueError):
            self.service.rate(10, 100, 5.1)

    def test_rating_below_the_scale_raises(self):
        with self.assertRaises(ValueError):
            self.service.rate(10, 100, 0.9)

    def test_zero_rating_raises(self):
        with self.assertRaises(ValueError):
            self.service.rate(10, 100, 0.0)

    def test_negative_rating_raises(self):
        with self.assertRaises(ValueError):
            self.service.rate(10, 100, -3.0)

    def test_non_numeric_rating_raises(self):
        with self.assertRaises(ValueError):
            self.service.rate(10, 100, "cinco")

    def test_boundary_ratings_are_accepted(self):
        self.service.rate(10, 100, 1.0)
        self.service.rate(10, 7, 5.0)

        self.assertEqual(self.service.get_rating(10, 100), 1.0)
        self.assertEqual(self.service.get_rating(10, 7), 5.0)

    def test_fractional_ratings_are_accepted(self):
        self.service.rate(10, 100, 4.5)
        self.assertEqual(self.service.get_rating(10, 100), 4.5)

    def test_rejected_rating_leaves_state_untouched(self):
        self.service.rate(10, 100, 4.0)

        with self.assertRaises(ValueError):
            self.service.rate(10, 7, 99.0)

        self.assertEqual(self.service.rated_count(10), 1)
        self.assertEqual(self.service.get_rating(10, 7), 0.0)

    def test_seeded_ratings_survive_validation(self):
        seeded = CatalogService()
        self.assertEqual(seeded.rated_count(0), 4)
        self.assertAlmostEqual(seeded.get_rating(0, 0), 5.0, places=4)


class TestLikeThresholdExposure(unittest.TestCase):
    """The taste threshold is a named constant, overridable per call."""

    def setUp(self):
        self.service = CatalogService(
            profiles=[
                Profile(10, "Ana", "#E50914"),
                Profile(42, "Luis", "#2F6FEB"),
            ],
            movies=[
                Movie(100, "Alpha", GENRE_DRAMA, 2000, "La primera."),
                Movie(7, "Beta", GENRE_DRAMA, 2001, "La segunda."),
            ],
            initial_ratings=[
                (10, 100, 4.0),
                (42, 100, 4.0),
                (42, 7, 4.5),
            ],
        )

    def test_threshold_is_one_named_constant(self):
        from models.recommender import LIKE_THRESHOLD as model_threshold

        self.assertEqual(LIKE_THRESHOLD, 3.5)
        self.assertIs(model_threshold, LIKE_THRESHOLD)

    def test_default_threshold_produces_a_recommendation(self):
        recommendations, similars, candidates = self.service.get_recommendations(10, k=5)

        self.assertEqual([movie.title for movie, _, _ in recommendations], ["Beta"])
        self.assertAlmostEqual(recommendations[0][1], 4.5, places=4)
        self.assertEqual([name for name, _ in similars], ["Luis"])
        self.assertEqual(candidates, 1)

    def test_raising_the_threshold_per_call_drops_mid_rated_items(self):
        recommendations, similars, candidates = self.service.get_recommendations(
            10, k=5, like_threshold=4.5
        )

        self.assertEqual(recommendations, [])
        self.assertEqual(similars, [])
        self.assertEqual(candidates, 0)

    def test_threshold_reaches_the_similarity_calculation(self):
        default_similars = self.service.recommender.get_similar_users(
            self.service._row(10)
        )
        strict_similars = self.service.recommender.get_similar_users(
            self.service._row(10), like_threshold=4.5
        )

        self.assertEqual(len(default_similars), 1)
        self.assertEqual(strict_similars, [])


if __name__ == "__main__":
    unittest.main()
