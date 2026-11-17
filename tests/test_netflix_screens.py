import unittest

import flet as ft

from controllers.catalog_service import CatalogService
from views.catalog_view import CatalogView, PLAYER_STEPS


def texts(control):
    """Every text value in a control tree."""
    found = []
    if isinstance(control, ft.Text):
        found.append(control.value)
    for child in getattr(control, "controls", None) or []:
        found.extend(texts(child))
    inner = getattr(control, "content", None)
    if isinstance(inner, ft.Control):
        found.extend(texts(inner))
    return found


class ScreenTestCase(unittest.TestCase):

    def setUp(self):
        self.service = CatalogService()
        self.profile = self.service.profiles[0]
        self.view = CatalogView(service=self.service, current_profile=self.profile)
        self.view.build()
        self.session = self.service.session(self.profile.id)

    def body_texts(self):
        return texts(self.view.section_body)


class TestHome(ScreenTestCase):

    def test_home_is_the_first_screen(self):
        self.assertEqual(self.view.active_tab, "home")

    def test_banner_shows_the_top_movie_and_rotates(self):
        self.assertIn("Pulp Fiction", self.body_texts())

        self.view._advance_banner()

        self.assertEqual(self.view.banner.current().title, "Whiplash")
        self.assertIn("Whiplash", self.body_texts())

    def test_carousel_window_moves_both_ways(self):
        first = [m.id for m in self.view.carousel.window(self.view.carousel_size)]

        self.view._carousel_next()
        moved = [m.id for m in self.view.carousel.window(self.view.carousel_size)]
        self.assertEqual(moved[0], first[1])

        self.view._carousel_prev()
        self.assertEqual([m.id for m in self.view.carousel.window(self.view.carousel_size)], first)

    def test_carousel_shows_fewer_cards_on_a_phone(self):
        wide = self.view.carousel_size
        self.view.set_layout(360)

        self.assertLess(self.view.carousel_size, wide)

    def test_home_lists_the_top_10_and_recently_watched(self):
        self.session.play_now(8)
        self.session.finish_playback()
        self.view.refresh()

        labels = self.body_texts()
        self.assertIn("Top 10", labels)
        self.assertIn("Vistos recientemente", labels)
        self.assertIn("Superbad", labels)


class TestCatalogSearch(ScreenTestCase):

    def setUp(self):
        super().setUp()
        self.view._switch_tab("catalog")

    def test_search_narrows_the_grid(self):
        self.view._on_search_change("incep")

        self.assertEqual(len(self.view.container_catalog.controls), 1)

    def test_clearing_the_search_shows_the_whole_catalog(self):
        self.view._on_search_change("incep")
        self.view._on_search_change("")

        self.assertEqual(len(self.view.container_catalog.controls), len(self.service.movies))

    def test_search_and_genre_filter_combine(self):
        from models.movie import GENRE_ANIMATION

        self.view._on_search_change("s")          # Spirited Away, Superbad, Spider-Man
        self.view._toggle_genre_filter(GENRE_ANIMATION)

        self.assertEqual(len(self.view.container_catalog.controls), 2)

    def test_no_results_says_so(self):
        self.view._on_search_change("zzz")

        self.assertTrue(any("Sin resultados" in (t or "") for t in self.body_texts()))


class TestDetailActions(ScreenTestCase):

    def test_play_now_opens_the_player(self):
        self.view._open_movie_modal(self.service.movie_by_id(3))
        self.view._play_now()

        self.assertEqual(self.view.navigator.current, "player")
        self.assertEqual(self.session.now_playing.id, 3)

    def test_add_to_queue(self):
        self.view._open_movie_modal(self.service.movie_by_id(3))
        self.view._add_to_queue()

        self.assertEqual([m.id for m in self.session.queue()], [3])

    def test_toggle_my_list_from_the_detail(self):
        self.view._open_movie_modal(self.service.movie_by_id(3))
        self.view._toggle_my_list()
        self.assertTrue(self.session.in_my_list(3))

        self.view._toggle_my_list()
        self.assertFalse(self.session.in_my_list(3))

    def test_rating_from_the_detail_can_be_undone(self):
        self.view._open_movie_modal(self.service.movie_by_id(8))
        self.view._set_rating(4.0)
        self.assertEqual(self.service.get_rating(self.profile.id, 8), 4.0)

        self.view._undo_rating()
        self.assertEqual(self.service.get_rating(self.profile.id, 8), 0.0)


class TestPlayer(ScreenTestCase):

    def _play_to_the_end(self):
        for _ in range(PLAYER_STEPS):
            self.view._tick_player()

    def test_progress_advances_with_each_tick(self):
        self.session.enqueue(3)
        self.view._play_next()
        self.view._tick_player()

        self.assertGreater(self.view.progress_bar.value, 0)
        self.assertEqual(self.view.navigator.current, "player")

    def test_finishing_records_the_movie_and_asks_for_a_rating(self):
        self.session.enqueue(9)
        self.view._play_next()
        self._play_to_the_end()

        self.assertIsNone(self.session.now_playing)
        self.assertEqual(self.session.recently_watched()[0].id, 9)
        self.assertTrue(self.view.detail_dialog.open, "rating prompt")
        self.assertEqual(self.view.current_modal_movie.id, 9)

    def test_next_plays_the_queue_in_order(self):
        for movie_id in (3, 7):
            self.session.enqueue(movie_id)

        self.view._play_next()
        self.assertEqual(self.session.now_playing.id, 3)
        self.view._play_next()
        self.assertEqual(self.session.now_playing.id, 7)
        self.assertEqual(self.session.recently_watched()[0].id, 3, "skipping counts as watched")

    def test_play_next_with_empty_queue_stays_put(self):
        self.view._play_next()

        self.assertNotEqual(self.view.navigator.current, "player")

    def test_player_lists_what_comes_next(self):
        for movie_id in (3, 7, 9):
            self.session.enqueue(movie_id)
        self.view._play_next()

        labels = self.body_texts()
        self.assertIn("The Matrix", labels)
        self.assertIn("Spirited Away", labels)
        self.assertIn("Alien", labels)


class TestBackNavigation(ScreenTestCase):

    def test_back_returns_to_the_previous_tab(self):
        self.view._switch_tab("catalog")
        self.view._switch_tab("my_list")

        self.view._go_back()
        self.assertEqual(self.view.active_tab, "catalog")
        self.view._go_back()
        self.assertEqual(self.view.active_tab, "home")

    def test_back_from_the_player_returns_to_the_tab(self):
        self.view._switch_tab("catalog")
        self.view._open_movie_modal(self.service.movie_by_id(3))
        self.view._play_now()

        self.view._go_back()

        self.assertEqual(self.view.navigator.current, "catalog")
        self.assertEqual(self.view.active_tab, "catalog")

    def test_back_button_only_when_there_is_history(self):
        self.assertFalse(self.view.back_btn.visible)

        self.view._switch_tab("catalog")
        self.assertTrue(self.view.back_btn.visible)


class TestMyListScreen(ScreenTestCase):

    def test_my_list_and_queue_are_shown(self):
        self.session.toggle_my_list(5)
        self.session.enqueue(9)
        self.view._switch_tab("my_list")

        labels = self.body_texts()
        self.assertIn("Forrest Gump", labels)
        self.assertIn("Alien", labels)
        self.assertIn("Cola de reproducción", labels)


class TestEachSectionNamesItsStructure(ScreenTestCase):
    """The point of the app: every section says which structure solves it."""

    def test_sections_caption_their_structure(self):
        expected = {
            "home": ["Lista circular", "Lista circular doble", "Vector", "Hash + lista doble"],
            "catalog": ["Tabla hash", "Conjunto"],
            "my_list": ["Lista simple", "Cola"],
            "ratings": ["Matriz dispersa", "Pila"],
        }
        for tab, structures in expected.items():
            self.view._switch_tab(tab)
            joined = " ".join(t or "" for t in self.body_texts())
            for name in structures:
                self.assertIn(name, joined, f"{tab} should mention {name}")


if __name__ == "__main__":
    unittest.main()
