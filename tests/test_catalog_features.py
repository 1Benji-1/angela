import unittest

from controllers.catalog_service import CatalogService
from controllers.navigator import Navigator
from models.circular_list import CircularList
from models.circular_doubly_linked_list import CircularDoublyLinkedList
from models.sparse_matrix import SparseMatrix
from models.vector import Vector


def ids(movies):
    return [m.id for m in movies]


class TestSparseMatrixColumn(unittest.TestCase):

    def test_column_walks_the_down_links_in_row_order(self):
        matrix = SparseMatrix(4, 3)
        matrix.set(2, 1, 3.0)
        matrix.set(0, 1, 5.0)
        matrix.set(1, 0, 4.0)

        self.assertEqual(list(matrix.column(1)), [(0, 5.0), (2, 3.0)])
        self.assertEqual(list(matrix.column(2)), [])

    def test_column_out_of_range_raises(self):
        with self.assertRaises(IndexError):
            list(SparseMatrix(2, 2).column(5))


class TestSearch(unittest.TestCase):
    """Prefix index in a hash table; several words intersect as sets."""

    def setUp(self):
        self.service = CatalogService()

    def test_prefix_of_a_word_finds_the_movie(self):
        self.assertEqual(ids(self.service.search("incep")), [0])

    def test_search_ignores_case_and_accents(self):
        self.assertEqual(ids(self.service.search("MATRÍX")), [3])

    def test_any_word_of_the_title_matches(self):
        self.assertEqual(ids(self.service.search("verse")), [12])

    def test_several_words_must_all_match(self):
        self.assertEqual(ids(self.service.search("the")), [1, 3, 6, 12])
        self.assertEqual(ids(self.service.search("the gra")), [6])

    def test_results_follow_catalog_order(self):
        self.assertEqual(ids(self.service.search("s")), [7, 8, 12])

    def test_no_match_and_blank_query_return_nothing(self):
        self.assertEqual(self.service.search("zzz"), [])
        self.assertEqual(self.service.search("   "), [])

    def test_movie_by_id(self):
        self.assertEqual(self.service.movie_by_id(10).title, "Parasite")
        self.assertIsNone(self.service.movie_by_id(999))


class TestTopRated(unittest.TestCase):
    """Averages per column of the matrix, sorted in a Vector."""

    def setUp(self):
        self.service = CatalogService()

    def test_top_is_a_vector_sorted_by_average_then_votes(self):
        top = self.service.top_rated(5)

        self.assertIsInstance(top, Vector)
        # 5.0 x1: Pulp Fiction, Whiplash, Get Out; 4.75 x2: Inception, Spirited Away
        self.assertEqual([m.id for m, _, _ in top], [4, 11, 13, 0, 7])
        self.assertEqual([(avg, votes) for _, avg, votes in top][3], (4.75, 2))

    def test_unrated_movies_are_left_out(self):
        top = self.service.top_rated(50)

        self.assertEqual(len(top), 14)
        self.assertNotIn(8, [m.id for m, _, _ in top])  # Superbad has no votes

    def test_a_new_rating_changes_the_ranking(self):
        self.service.rate(2, 8, 5.0)  # Carlos gives Superbad 5 stars

        self.assertIn(8, [m.id for m, _, _ in self.service.top_rated(4)])


class TestBannerAndCarousel(unittest.TestCase):

    def setUp(self):
        self.service = CatalogService()

    def test_banner_is_a_circular_list_of_the_top_movies(self):
        banner = self.service.featured_banner(3)

        self.assertIsInstance(banner, CircularList)
        self.assertEqual(ids(banner), [4, 11, 13])
        banner.advance()
        banner.advance()
        self.assertEqual(banner.advance().id, 4, "the banner wraps around")

    def test_carousel_holds_the_recommendations(self):
        carousel = self.service.recommendation_carousel(0)
        recommended = [m.id for m, _, _ in self.service.get_recommendations(0, k=8)[0]]

        self.assertIsInstance(carousel, CircularDoublyLinkedList)
        self.assertEqual(ids(carousel), recommended)
        self.assertGreater(len(carousel), 0)


class TestProfileSession(unittest.TestCase):

    def setUp(self):
        self.service = CatalogService()
        self.session = self.service.session(0)

    def test_each_profile_has_its_own_session(self):
        self.assertIs(self.service.session(0), self.session)
        self.assertIsNot(self.service.session(1), self.session)

    def test_unknown_profile_has_no_session(self):
        with self.assertRaises(ValueError):
            self.service.session(999)

    # Mi lista (singly linked list)
    def test_toggle_my_list_adds_then_removes(self):
        self.assertTrue(self.session.toggle_my_list(5))
        self.assertTrue(self.session.toggle_my_list(2))
        self.assertEqual(ids(self.session.my_list()), [5, 2])
        self.assertTrue(self.session.in_my_list(5))

        self.assertFalse(self.session.toggle_my_list(5))
        self.assertEqual(ids(self.session.my_list()), [2])

    # Cola de reproducción (queue)
    def test_queue_plays_in_arrival_order(self):
        self.assertTrue(self.session.enqueue(3))
        self.assertTrue(self.session.enqueue(7))
        self.assertEqual(ids(self.session.queue()), [3, 7])

        self.assertEqual(self.session.play_next().id, 3)
        self.assertEqual(self.session.now_playing.id, 3)
        self.assertEqual(ids(self.session.queue()), [7])

    def test_a_movie_already_queued_is_not_added_twice(self):
        self.session.enqueue(3)

        self.assertFalse(self.session.enqueue(3))
        self.assertEqual(len(self.session.queue()), 1)

    def test_play_next_on_empty_queue_returns_none(self):
        self.assertIsNone(self.session.play_next())
        self.assertIsNone(self.session.now_playing)

    def test_play_now_bypasses_the_queue(self):
        self.session.enqueue(3)

        self.assertEqual(self.session.play_now(9).id, 9)
        self.assertEqual(ids(self.session.queue()), [3])

    # Vistos recientemente (LRU)
    def test_finishing_a_movie_records_it_as_recently_watched(self):
        self.session.play_now(4)
        finished = self.session.finish_playback()

        self.assertEqual(finished.id, 4)
        self.assertIsNone(self.session.now_playing)
        self.assertEqual(ids(self.session.recently_watched()), [4])

    def test_recently_watched_moves_rewatched_to_front_and_caps_size(self):
        for movie_id in range(12):
            self.session.play_now(movie_id)
            self.session.finish_playback()
        self.session.play_now(5)
        self.session.finish_playback()

        recent = ids(self.session.recently_watched())
        self.assertEqual(recent[0], 5)
        self.assertEqual(len(recent), 10)
        self.assertEqual(recent.count(5), 1)
        self.assertNotIn(0, recent)
        self.assertNotIn(1, recent)

    def test_finish_without_playing_returns_none(self):
        self.assertIsNone(self.session.finish_playback())

    # Deshacer calificación (stack)
    def test_undo_a_new_rating_removes_it(self):
        self.session.rate(8, 4.0)
        self.assertEqual(self.service.get_rating(0, 8), 4.0)

        self.assertTrue(self.session.undo_last_rating())
        self.assertEqual(self.service.get_rating(0, 8), 0.0)

    def test_undo_restores_the_previous_rating_in_reverse_order(self):
        self.session.rate(0, 3.0)   # Inception was 5.0
        self.session.rate(0, 1.0)

        self.session.undo_last_rating()
        self.assertEqual(self.service.get_rating(0, 0), 3.0)
        self.session.undo_last_rating()
        self.assertEqual(self.service.get_rating(0, 0), 5.0)

    def test_undo_with_nothing_to_undo_returns_false(self):
        self.assertFalse(self.session.can_undo())
        self.assertFalse(self.session.undo_last_rating())


class TestNavigator(unittest.TestCase):
    """Back button on a stack of screens."""

    def test_back_returns_to_the_previous_screen(self):
        nav = Navigator("home")
        nav.navigate("search")
        nav.navigate("player")

        self.assertEqual(nav.back(), "search")
        self.assertEqual(nav.back(), "home")
        self.assertEqual(nav.current, "home")

    def test_back_at_the_root_stays_put(self):
        nav = Navigator("home")

        self.assertFalse(nav.can_go_back())
        self.assertIsNone(nav.back())
        self.assertEqual(nav.current, "home")

    def test_navigating_to_the_current_screen_does_not_stack_it(self):
        nav = Navigator("home")
        nav.navigate("home")

        self.assertFalse(nav.can_go_back())

    def test_reset_clears_the_history(self):
        nav = Navigator("home")
        nav.navigate("search")
        nav.reset("profiles")

        self.assertEqual(nav.current, "profiles")
        self.assertFalse(nav.can_go_back())


if __name__ == "__main__":
    unittest.main()


class TestUnknownIdsStillRaiseValueError(unittest.TestCase):
    """The id maps moved from dict to HashTable; bad ids keep their old error."""

    def test_ids_of_unsupported_types_are_unknown_not_type_errors(self):
        service = CatalogService()
        for bad in (None, 1.5, "x"):
            with self.assertRaises(ValueError):
                service.get_rating(bad, 0)
            with self.assertRaises(ValueError):
                service.get_rating(0, bad)
        self.assertIsNone(service.movie_by_id(None))
