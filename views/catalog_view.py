import asyncio

import flet as ft
from dex_framework import (
    DEx_Column,
    DEx_Row,
    DEx_Container,
    DEx_Text,
    DEx_FilledButton,
    DEx_OutlinedButton,
)
from models.movie import Movie, GENRE_MAP
from models.metrics import Metrics
from models.hash_table import HashTable
from controllers.catalog_service import CatalogService, Profile
from controllers.navigator import Navigator
from views.theme import safe_update, FONT_MONO, COMPACT_BREAKPOINT

WIDE_PAGE_PADDING = 24
COMPACT_PAGE_PADDING = 12
CARD_WIDTH = 175
CARD_SPACING = 14
DIALOG_WIDTH = 420
ARROW_WIDTH = 40

WIDE_CAROUSEL_SIZE = 4
COMPACT_CAROUSEL_SIZE = 2
BANNER_SIZE = 5
BANNER_SECONDS = 5

# A simulated movie lasts PLAYER_STEPS ticks of PLAYER_TICK_SECONDS each.
PLAYER_STEPS = 20
PLAYER_TICK_SECONDS = 0.25
SIMULATED_MINUTES = 120

# (tab id, rail label, bottom bar label, bottom bar icon)
TABS = [
    ("home", "🏠 Inicio", "Inicio", ft.Icons.HOME),
    ("catalog", "🎬 Catálogo", "Catálogo", ft.Icons.MOVIE),
    ("my_list", "📋 Mi lista", "Mi lista", ft.Icons.BOOKMARK),
    ("ratings", "⭐ Mis notas", "Mis notas", ft.Icons.STAR),
]
TAB_IDS = [tab[0] for tab in TABS]
PLAYER_SCREEN = "player"


class CatalogView:
    """Netflix-style screens where every section is solved by one structure.

    - Inicio: banner (circular list), carousel (circular doubly linked list),
      Top 10 (vector), Vistos recientemente (hash table + doubly linked list).
    - Catálogo: title search (hash table) and genre filter (set).
    - Mi lista: saved movies (singly linked list) and the play queue (queue).
    - Mis notas: ratings (sparse matrix) and undo (stack).
    - Atrás: screen history (stack).
    """

    def __init__(
        self,
        service: CatalogService,
        current_profile: Profile,
        on_switch_profile=None,
        on_toggle_theme=None,
        dark_mode: bool = True,
        run_task=None,
    ):
        self.service = service
        self.on_switch_profile = on_switch_profile
        self.on_toggle_theme = on_toggle_theme
        self.dark_mode = dark_mode
        # page.run_task in the app; None in tests, so no timers run there.
        self.run_task = run_task

        self.navigator = Navigator(TAB_IDS[0])
        self.active_tab = TAB_IDS[0]
        self.selected_genre_mask = 0  # 0 means all genres
        self.search_query = ""

        # Responsive layout state, driven by set_layout()
        self.compact = False
        self.page_padding = WIDE_PAGE_PADDING
        self.card_width = CARD_WIDTH
        self.carousel_size = WIDE_CAROUSEL_SIZE
        self.carousel_card_width = CARD_WIDTH

        # Player state
        self.player_step = 0
        self._player_token = 0
        self._last_finished: Movie | None = None
        self._banner_running = False
        self.progress_bar = ft.ProgressBar(value=0, color="#E50914", bgcolor="#374151")
        self.lbl_player_time = DEx_Text("", size=12, font_family=FONT_MONO, color="#9CA3AF")

        self.container_catalog = DEx_Row(wrap=True, spacing=CARD_SPACING, run_spacing=CARD_SPACING)
        self.search_field = ft.TextField(
            hint_text="Buscar por título…",
            prefix_icon=ft.Icons.SEARCH,
            dense=True,
            on_change=lambda e: self._on_search_change(e.control.value),
        )

        self.nav_tabs_column = DEx_Column(spacing=6, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.section_body = DEx_Container(expand=True)
        self.back_btn = ft.OutlinedButton(content="← Atrás", visible=False, on_click=lambda e: self._go_back())
        self.navigation_bar = ft.NavigationBar(
            selected_index=0,
            on_change=self._on_nav_change,
            destinations=[ft.NavigationBarDestination(icon=icon, label=label) for _, _, label, icon in TABS],
        )
        self.theme_btn = DEx_OutlinedButton(
            content="Modo Claro" if self.dark_mode else "Modo Oscuro",
            style=self._outlined_style(),
            on_click=lambda e: self.on_toggle_theme() if self.on_toggle_theme else None,
        )

        self._build_detail_dialog()
        self._load_profile(current_profile)

    # ------------------------------------------------------------------
    # Profile, theme and layout
    # ------------------------------------------------------------------

    def _load_profile(self, profile: Profile):
        self.current_profile = profile
        self.session = self.service.session(profile.id)
        self._reload_rankings()

    def _reload_rankings(self):
        """Rebuilds the banner and carousel; ratings change both."""
        self.banner = self.service.featured_banner(BANNER_SIZE)
        recommendations = self.service.get_recommendations(self.current_profile.id, k=8)[0]
        self._reasons = HashTable()
        for movie, _, reason in recommendations:
            self._reasons.put(movie.id, reason)
        self.carousel = self.service.recommendation_carousel(self.current_profile.id)

    def set_theme(self, dark_mode: bool):
        self.dark_mode = dark_mode
        self.theme_btn.content = "Modo Claro" if self.dark_mode else "Modo Oscuro"
        self.theme_btn.style = self._outlined_style()
        self.refresh()

    def set_profile(self, profile: Profile):
        self._stop_player()
        self._load_profile(profile)
        self.navigator.reset(TAB_IDS[0])
        self.active_tab = TAB_IDS[0]
        self.refresh()

    def set_layout(self, page_width: float | None):
        """Switches between the desktop rail and the phone layout.

        An unknown width keeps the desktop layout. On a phone the cards shrink
        so two fit side by side, the carousel shows two cards, and the detail
        dialog fits the screen.
        """
        self.compact = page_width is not None and page_width < COMPACT_BREAKPOINT
        if self.compact:
            self.page_padding = COMPACT_PAGE_PADDING
            usable = page_width - 2 * self.page_padding
            self.card_width = min(CARD_WIDTH, int((usable - CARD_SPACING) // 2))
            self.carousel_size = COMPACT_CAROUSEL_SIZE
            self.carousel_card_width = min(
                CARD_WIDTH,
                int((usable - 2 * ARROW_WIDTH - CARD_SPACING * COMPACT_CAROUSEL_SIZE) // COMPACT_CAROUSEL_SIZE),
            )
            self.detail_dialog.content.width = min(DIALOG_WIDTH, usable - 48)
        else:
            self.page_padding = WIDE_PAGE_PADDING
            self.card_width = CARD_WIDTH
            self.carousel_size = WIDE_CAROUSEL_SIZE
            self.carousel_card_width = CARD_WIDTH
            self.detail_dialog.content.width = DIALOG_WIDTH

    # ------------------------------------------------------------------
    # Colors
    # ------------------------------------------------------------------

    def _title_color(self):
        return "#FFFFFF" if self.dark_mode else "#111827"

    def _muted_color(self):
        return "#9CA3AF" if self.dark_mode else "#4B5563"

    def _border_color(self):
        return "#374151" if self.dark_mode else "#E5E7EB"

    def _outlined_style(self):
        return ft.ButtonStyle(
            color="#F3F4F6" if self.dark_mode else "#1F2328",
            side=ft.BorderSide(1, "#4B5563" if self.dark_mode else "#D0D7DE"),
        )

    # ------------------------------------------------------------------
    # Movie detail dialog: rating, play, queue, Mi lista
    # ------------------------------------------------------------------

    def _build_detail_dialog(self):
        self.current_modal_movie: Movie | None = None
        self.lbl_modal_title = DEx_Text("", size=18, weight=ft.FontWeight.BOLD, color=self._title_color())
        self.lbl_modal_prompt = DEx_Text("", size=13, weight=ft.FontWeight.W_600, color="#60A5FA", visible=False)
        self.lbl_modal_genres = DEx_Text("", size=12, color=self._muted_color())
        self.lbl_modal_desc = DEx_Text("", size=13, color="#D1D5DB" if self.dark_mode else "#374151")
        self.lbl_modal_rating_val = DEx_Text("-", size=14, weight=ft.FontWeight.BOLD, font_family=FONT_MONO, color="#F59E0B")
        self.lbl_modal_status = DEx_Text("", size=12, color="#34D399")
        self.row_stars = DEx_Row(spacing=4, wrap=True)
        self.btn_my_list = DEx_OutlinedButton(content="+ Mi lista", on_click=lambda e: self._toggle_my_list())

        self.detail_dialog = ft.AlertDialog(
            title=self.lbl_modal_title,
            content=DEx_Container(
                width=DIALOG_WIDTH,
                content=DEx_Column(
                    spacing=12,
                    tight=True,
                    controls=[
                        self.lbl_modal_prompt,
                        self.lbl_modal_genres,
                        self.lbl_modal_desc,
                        DEx_Row(
                            wrap=True,
                            spacing=8,
                            run_spacing=8,
                            controls=[
                                DEx_FilledButton(
                                    content="▶ Reproducir ahora",
                                    bgcolor="#E50914",
                                    color="#FFFFFF",
                                    on_click=lambda e: self._play_now(),
                                ),
                                DEx_OutlinedButton(content="+ Agregar a la cola", on_click=lambda e: self._add_to_queue()),
                                self.btn_my_list,
                            ],
                        ),
                        self.lbl_modal_status,
                        ft.Divider(height=1, color=self._border_color()),
                        DEx_Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                DEx_Text("Tu calificación:", size=13, weight=ft.FontWeight.W_600, color=self._title_color()),
                                self.lbl_modal_rating_val,
                            ],
                        ),
                        self.row_stars,
                    ],
                ),
            ),
            actions=[DEx_OutlinedButton(content="Cerrar", on_click=lambda e: self._close_modal())],
        )

    def _open_movie_modal(self, movie: Movie, prompt: str | None = None):
        self.current_modal_movie = movie
        self.lbl_modal_title.value = f"{movie.title} ({movie.year})"
        self.lbl_modal_prompt.value = prompt or ""
        self.lbl_modal_prompt.visible = prompt is not None
        self.lbl_modal_genres.value = " • ".join(movie.get_genre_labels())
        self.lbl_modal_desc.value = movie.description
        self.lbl_modal_status.value = ""
        self._update_my_list_button()
        self._update_modal_stars(self.service.get_rating(self.current_profile.id, movie.id))
        self.detail_dialog.open = True
        safe_update(self.detail_dialog)

    def _close_modal(self):
        self.detail_dialog.open = False
        safe_update(self.detail_dialog)

    def _set_status(self, text: str):
        self.lbl_modal_status.value = text
        safe_update(self.lbl_modal_status)

    def _set_rating(self, rating: float):
        if self.current_modal_movie:
            self.session.rate(self.current_modal_movie.id, rating)
            self._update_modal_stars(rating)
            self._reload_rankings()
            self.refresh()

    def _undo_rating(self):
        if self.session.undo_last_rating():
            if self.current_modal_movie:
                self._update_modal_stars(self.service.get_rating(self.current_profile.id, self.current_modal_movie.id))
            self._reload_rankings()
            self.refresh()

    def _update_modal_stars(self, rating: float):
        self.lbl_modal_rating_val.value = f"{rating:.1f} ★" if rating > 0 else "Sin calificar"
        stars = []
        for i in range(1, 6):
            is_active = i <= rating
            stars.append(
                DEx_FilledButton(
                    content=f"{i} ★",
                    bgcolor="#F59E0B" if is_active else ("#374151" if self.dark_mode else "#E5E7EB"),
                    color="#FFFFFF" if is_active or self.dark_mode else "#1F2328",
                    on_click=lambda e, r=float(i): self._set_rating(r),
                )
            )
        self.row_stars.controls = stars
        safe_update(self.lbl_modal_rating_val, self.row_stars)

    def _update_my_list_button(self):
        saved = self.current_modal_movie is not None and self.session.in_my_list(self.current_modal_movie.id)
        self.btn_my_list.content = "✓ En Mi lista" if saved else "+ Mi lista"
        safe_update(self.btn_my_list)

    def _toggle_my_list(self):
        if not self.current_modal_movie:
            return
        added = self.session.toggle_my_list(self.current_modal_movie.id)
        self._update_my_list_button()
        self._set_status("Guardada en Mi lista" if added else "Quitada de Mi lista")
        self._render_active_section()

    def _add_to_queue(self):
        if not self.current_modal_movie:
            return
        if self.session.enqueue(self.current_modal_movie.id):
            self._set_status(f"Agregada a la cola (posición {len(self.session.queue())})")
        else:
            self._set_status("Ya está en la cola")
        self._render_active_section()

    def _play_now(self):
        if not self.current_modal_movie:
            return
        if self.session.now_playing is not None:
            self.session.finish_playback()
        self.session.play_now(self.current_modal_movie.id)
        self._close_modal()
        self._open_player()

    # ------------------------------------------------------------------
    # Simulated player (queue + LRU)
    # ------------------------------------------------------------------

    def _open_player(self):
        self.player_step = 0
        self.progress_bar.value = 0
        self._update_player_time()
        self._player_token += 1
        self.navigator.navigate(PLAYER_SCREEN)
        self._sync_navigation()
        self._render_active_section()
        if self.run_task:
            self.run_task(self._player_loop, self._player_token)

    def _stop_player(self):
        self._player_token += 1

    async def _player_loop(self, token: int):
        while token == self._player_token and self.session.now_playing is not None:
            await asyncio.sleep(PLAYER_TICK_SECONDS)
            if token != self._player_token:
                return
            self._tick_player()

    def _tick_player(self):
        if self.session.now_playing is None:
            return
        self.player_step += 1
        self.progress_bar.value = min(1.0, self.player_step / PLAYER_STEPS)
        self._update_player_time()
        if self.player_step >= PLAYER_STEPS:
            self._finish_movie()
        else:
            safe_update(self.progress_bar, self.lbl_player_time)

    def _update_player_time(self):
        elapsed = int(SIMULATED_MINUTES * (self.progress_bar.value or 0))
        self.lbl_player_time.value = (
            f"{elapsed // 60}:{elapsed % 60:02d} / {SIMULATED_MINUTES // 60}:{SIMULATED_MINUTES % 60:02d}"
        )

    def _finish_movie(self):
        movie = self.session.finish_playback()
        self._last_finished = movie
        self._render_active_section()
        if movie:
            self._open_movie_modal(movie, prompt="Terminaste de verla. ¿Qué te pareció?")

    def _play_next(self):
        """Ends the current movie (it counts as watched) and dequeues the next one."""
        if self.session.now_playing is not None:
            self._last_finished = self.session.finish_playback()
        movie = self.session.play_next()
        if movie is None:
            self._stop_player()
            if self.navigator.current == PLAYER_SCREEN:
                self._render_active_section()
            return
        self._open_player()

    # ------------------------------------------------------------------
    # Banner and carousel
    # ------------------------------------------------------------------

    def _advance_banner(self):
        if len(self.banner):
            self.banner.advance()
            if self.active_tab == "home" and self.navigator.current != PLAYER_SCREEN:
                self._render_active_section()

    async def _banner_loop(self):
        while True:
            await asyncio.sleep(BANNER_SECONDS)
            self._advance_banner()

    def _carousel_next(self):
        if len(self.carousel):
            self.carousel.next()
            self._render_active_section()

    def _carousel_prev(self):
        if len(self.carousel):
            self.carousel.previous()
            self._render_active_section()

    # ------------------------------------------------------------------
    # Navigation (stack)
    # ------------------------------------------------------------------

    def _switch_tab(self, tab_id: str):
        if self.navigator.current == PLAYER_SCREEN:
            self._stop_player()
        self.active_tab = tab_id
        self.navigator.navigate(tab_id)
        self._sync_navigation()
        self._render_active_section()

    def _on_nav_change(self, e):
        self._switch_tab(TAB_IDS[self.navigation_bar.selected_index])

    def _go_back(self):
        if self.navigator.current == PLAYER_SCREEN:
            self._stop_player()
        previous = self.navigator.back()
        if previous is None:
            return
        if previous in TAB_IDS:
            self.active_tab = previous
        self._sync_navigation()
        self._render_active_section()

    def _sync_navigation(self):
        self.navigation_bar.selected_index = TAB_IDS.index(self.active_tab)
        self.back_btn.visible = self.navigator.can_go_back()
        self._update_tab_buttons()
        safe_update(self.navigation_bar, self.back_btn)

    def _update_tab_buttons(self):
        buttons = []
        for tab_id, label, _, _ in TABS:
            if self.active_tab == tab_id:
                buttons.append(
                    DEx_FilledButton(
                        content=label,
                        bgcolor="#E50914",
                        color="#FFFFFF",
                        on_click=lambda e, t=tab_id: self._switch_tab(t),
                    )
                )
            else:
                buttons.append(
                    DEx_OutlinedButton(
                        content=label,
                        style=ft.ButtonStyle(
                            color=self._muted_color(),
                            side=ft.BorderSide(1, self._border_color()),
                        ),
                        on_click=lambda e, t=tab_id: self._switch_tab(t),
                    )
                )
        self.nav_tabs_column.controls = buttons
        safe_update(self.nav_tabs_column)

    # ------------------------------------------------------------------
    # Catalog: search (hash table) + genre filter (set)
    # ------------------------------------------------------------------

    def _on_search_change(self, query: str):
        self.search_query = query or ""
        self._refresh_catalog_grid()
        if self.active_tab == "catalog":
            safe_update(self.container_catalog)

    def _toggle_genre_filter(self, genre_bit: int):
        self.selected_genre_mask = 0 if self.selected_genre_mask == genre_bit else genre_bit
        self._refresh_catalog_grid()
        self._render_active_section()

    def _catalog_movies(self) -> list[Movie]:
        movies = self.service.search(self.search_query) if self.search_query.strip() else self.service.movies
        if self.selected_genre_mask:
            movies = [m for m in movies if m.has_genre(self.selected_genre_mask)]
        return movies

    def _refresh_catalog_grid(self):
        movies = self._catalog_movies()
        if movies:
            self.container_catalog.controls = [self._build_movie_card(m) for m in movies]
        else:
            self.container_catalog.controls = [
                DEx_Text(f"Sin resultados para «{self.search_query.strip()}».", size=12, color=self._muted_color())
            ]

    # ------------------------------------------------------------------
    # Building blocks
    # ------------------------------------------------------------------

    def _structure_caption(self, structure: str, detail: str) -> DEx_Container:
        """Small tag naming the data structure behind a section."""
        return DEx_Container(
            padding=ft.Padding.symmetric(horizontal=8, vertical=4),
            border_radius=4,
            border=ft.Border.all(1, self._border_color()),
            content=DEx_Text(f"{structure} · {detail}", size=10, color=self._muted_color(), font_family=FONT_MONO),
        )

    def _section_header(self, title: str, *captions: DEx_Container) -> DEx_Column:
        return DEx_Column(
            spacing=6,
            controls=[
                DEx_Text(title, size=18, weight=ft.FontWeight.BOLD, color=self._title_color()),
                DEx_Row(wrap=True, spacing=6, run_spacing=6, controls=list(captions)),
            ],
        )

    def _muted(self, text: str) -> DEx_Text:
        return DEx_Text(text, size=12, color=self._muted_color())

    def _build_movie_card(self, movie: Movie, subtitle_text: str | None = None, width: float | None = None) -> DEx_Container:
        user_rating = self.service.get_rating(self.current_profile.id, movie.id)
        badges = [
            DEx_Container(
                bgcolor="#00000088",
                border_radius=4,
                padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                content=DEx_Text(str(movie.year), size=10, color="#E5E7EB", font_family=FONT_MONO),
            )
        ]
        if user_rating > 0:
            badges.append(
                DEx_Container(
                    bgcolor="#F59E0B",
                    border_radius=4,
                    padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                    content=DEx_Text(f"{user_rating:.1f} ★", size=10, weight=ft.FontWeight.BOLD, color="#111827"),
                )
            )

        card_content = [
            DEx_Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=badges),
            DEx_Column(
                spacing=2,
                controls=[
                    DEx_Text(movie.title, size=14, weight=ft.FontWeight.W_700, color="#FFFFFF", max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                    DEx_Text(", ".join(movie.get_genre_labels()[:2]), size=11, color="#E5E7EBCC"),
                ],
            ),
        ]
        if subtitle_text:
            card_content.append(
                DEx_Container(
                    bgcolor="#00000099",
                    padding=4,
                    border_radius=3,
                    content=DEx_Text(subtitle_text, size=10, color="#60A5FA", italic=True, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                )
            )

        return DEx_Container(
            width=width or self.card_width,
            height=210,
            border_radius=8,
            # The genre color shows until the poster loads, and stays if it never does.
            bgcolor=movie.get_primary_color(),
            image=self._poster_image(movie),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            border=ft.Border.all(1, "#374151" if self.dark_mode else "#D1D5DB"),
            ink=True,
            on_click=lambda e: self._open_movie_modal(movie),
            content=self._shade(
                DEx_Column(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=card_content),
                padding=12,
            ),
        )

    @staticmethod
    def _poster_image(movie: Movie, alignment=ft.Alignment.CENTER) -> ft.DecorationImage | None:
        if not movie.poster_url:
            return None
        return ft.DecorationImage(src=movie.poster_url, fit=ft.BoxFit.COVER, alignment=alignment)

    @staticmethod
    def _shade(content: ft.Control, padding: int, begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER) -> DEx_Container:
        """Dark gradient over a poster so the text on top stays readable."""
        return DEx_Container(
            expand=True,
            padding=padding,
            gradient=ft.LinearGradient(begin=begin, end=end, colors=["#66000000", "#11000000", "#E6000000"]),
            content=content,
        )

    def _scroll_row(self, controls: list) -> ft.Row:
        return ft.Row(controls=controls, spacing=CARD_SPACING, scroll=ft.ScrollMode.AUTO)

    # ------------------------------------------------------------------
    # Sections
    # ------------------------------------------------------------------

    def _build_banner(self) -> ft.Control:
        if not len(self.banner):
            return self._muted("Todavía no hay películas calificadas para destacar.")
        movie = self.banner.current()
        text_block = DEx_Column(
                expand=True,
                spacing=10,
                controls=[
                    DEx_Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            DEx_Text("DESTACADO", size=11, weight=ft.FontWeight.BOLD, color="#FFFFFFCC", font_family=FONT_MONO),
                            ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT, icon_color="#FFFFFF", tooltip="Siguiente destacado", on_click=lambda e: self._advance_banner()),
                        ],
                    ),
                    DEx_Text(movie.title, size=22 if self.compact else 30, weight=ft.FontWeight.W_900, color="#FFFFFF"),
                    DEx_Text(f"{movie.year} • {' • '.join(movie.get_genre_labels())}", size=12, color="#FFFFFFCC"),
                    DEx_Text(movie.description, size=13, color="#FFFFFFE6", max_lines=3, overflow=ft.TextOverflow.ELLIPSIS),
                    DEx_Row(
                        wrap=True,
                        spacing=8,
                        controls=[
                            DEx_FilledButton(content="▶ Reproducir", bgcolor="#FFFFFF", color="#111827", on_click=lambda e, m=movie: self._play_movie(m)),
                            DEx_OutlinedButton(
                                content="ℹ Más info",
                                style=ft.ButtonStyle(color="#FFFFFF", side=ft.BorderSide(1, "#FFFFFFAA")),
                                on_click=lambda e, m=movie: self._open_movie_modal(m),
                            ),
                        ],
                    ),
                ],
            )
        row = [text_block]
        if movie.poster_url:
            # Shown whole at its 2:3 proportions; stretched across the banner a
            # portrait poster would only show its top strip.
            poster_width = 96 if self.compact else 150
            row.append(
                ft.Image(
                    src=movie.poster_url,
                    width=poster_width,
                    height=poster_width * 3 // 2,
                    fit=ft.BoxFit.COVER,
                    border_radius=8,
                )
            )
        return DEx_Container(
            border_radius=12,
            padding=20,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.CENTER_LEFT,
                end=ft.Alignment.CENTER_RIGHT,
                colors=[movie.get_primary_color(), "#111827"],
            ),
            content=DEx_Row(spacing=16, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=row),
        )

    def _play_movie(self, movie: Movie):
        self.current_modal_movie = movie
        self._play_now()

    def _build_carousel(self) -> ft.Control:
        if not len(self.carousel):
            return self._muted("Califica más películas para recibir recomendaciones.")
        cards = [
            self._build_movie_card(m, subtitle_text=self._reasons.get(m.id), width=self.carousel_card_width)
            for m in self.carousel.window(self.carousel_size)
        ]
        return DEx_Row(
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.IconButton(icon=ft.Icons.CHEVRON_LEFT, width=ARROW_WIDTH, tooltip="Anterior", on_click=lambda e: self._carousel_prev()),
                DEx_Row(spacing=CARD_SPACING, controls=cards),
                ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT, width=ARROW_WIDTH, tooltip="Siguiente", on_click=lambda e: self._carousel_next()),
            ],
        )

    def _build_home(self) -> list:
        top_cards = [
            self._build_movie_card(movie, subtitle_text=f"#{rank} · {avg:.2f} ★ ({votes} {'voto' if votes == 1 else 'votos'})")
            for rank, (movie, avg, votes) in enumerate(self.service.top_rated(10), start=1)
        ]
        recent = self.session.recently_watched()
        recent_block = (
            self._scroll_row([self._build_movie_card(m) for m in recent])
            if recent
            else self._muted("Todavía no viste nada. Reproduce una película para verla aquí.")
        )
        return [
            self._build_banner(),
            self._structure_caption("Lista circular", "el banner avanza en O(1) y vuelve al inicio solo"),
            self._section_header(
                "Recomendado para ti",
                self._structure_caption("Lista circular doble", "← → en O(1), sin fin"),
                self._structure_caption("Conjunto", "similitud de Jaccard entre perfiles"),
            ),
            self._build_carousel(),
            self._section_header("Top 10", self._structure_caption("Vector", "merge sort por promedio, acceso por posición O(1)")),
            self._scroll_row(top_cards),
            self._section_header(
                "Vistos recientemente",
                self._structure_caption("Hash + lista doble (LRU)", "mover al frente O(1), descarta el más antiguo"),
            ),
            recent_block,
        ]

    def _build_catalog(self) -> list:
        inactive_bg = "#1F2937" if self.dark_mode else "#E5E7EB"
        inactive_text = "#FFFFFF" if self.dark_mode else "#1F2937"
        genre_buttons = [
            DEx_FilledButton(
                content="Todos",
                bgcolor="#2563EB" if self.selected_genre_mask == 0 else inactive_bg,
                color="#FFFFFF" if self.selected_genre_mask == 0 else inactive_text,
                on_click=lambda e: self._toggle_genre_filter(0),
            )
        ]
        for bit, (name, _) in GENRE_MAP.items():
            active = self.selected_genre_mask == bit
            genre_buttons.append(
                DEx_FilledButton(
                    content=name,
                    bgcolor="#2563EB" if active else inactive_bg,
                    color="#FFFFFF" if active else inactive_text,
                    on_click=lambda e, b=bit: self._toggle_genre_filter(b),
                )
            )
        return [
            self._section_header(
                "Explorar catálogo",
                self._structure_caption("Tabla hash", "cada prefijo del título se busca en O(1)"),
                self._structure_caption("Conjunto", "géneros como bits, filtrados con AND"),
            ),
            self.search_field,
            DEx_Row(wrap=True, spacing=6, run_spacing=6, controls=genre_buttons),
            self.container_catalog,
        ]

    def _build_my_list(self) -> list:
        saved = self.session.my_list()
        saved_block = (
            DEx_Row(wrap=True, spacing=CARD_SPACING, run_spacing=CARD_SPACING, controls=[self._build_movie_card(m) for m in saved])
            if saved
            else self._muted("Tu lista está vacía. Abre una película y toca «+ Mi lista».")
        )
        return [
            self._section_header("Mi lista", self._structure_caption("Lista simple", "agregar y quitar sin desplazar elementos")),
            saved_block,
            self._section_header("Cola de reproducción", self._structure_caption("Cola", "FIFO: sale primero la que entró primero")),
            self._build_queue_list(),
            DEx_FilledButton(
                content="▶ Reproducir la cola",
                bgcolor="#E50914",
                color="#FFFFFF",
                disabled=not self.session.queue(),
                on_click=lambda e: self._play_next(),
            ),
        ]

    def _build_queue_list(self) -> ft.Control:
        queued = self.session.queue()
        if not queued:
            return self._muted("La cola está vacía. Abre una película y toca «+ Agregar a la cola».")
        return DEx_Column(
            spacing=6,
            controls=[
                DEx_Row(
                    spacing=10,
                    controls=[
                        DEx_Text(f"{position}.", size=13, font_family=FONT_MONO, color=self._muted_color()),
                        DEx_Text(movie.title, size=13, weight=ft.FontWeight.W_600, color=self._title_color()),
                    ],
                )
                for position, movie in enumerate(queued, start=1)
            ],
        )

    def _build_ratings(self) -> list:
        rated = self.service.get_user_ratings(self.current_profile.id)
        cards = (
            DEx_Row(wrap=True, spacing=CARD_SPACING, run_spacing=CARD_SPACING, controls=[self._build_movie_card(m) for m, _ in rated])
            if rated
            else self._muted("Todavía no calificaste ninguna película. Toca una tarjeta para calificarla.")
        )
        return [
            self._section_header(
                "Mis calificaciones",
                self._structure_caption("Matriz dispersa", f"{len(rated)} celdas ocupadas en tu fila"),
                self._structure_caption("Pila", "deshacer revierte la última calificación primero"),
            ),
            DEx_OutlinedButton(
                content="↶ Deshacer última calificación",
                disabled=not self.session.can_undo(),
                on_click=lambda e: self._undo_rating(),
            ),
            cards,
        ]

    def _build_player(self) -> list:
        movie = self.session.now_playing
        upcoming = self.session.queue()
        if movie is not None:
            screen = DEx_Container(
                height=200 if self.compact else 280,
                border_radius=12,
                bgcolor=movie.get_primary_color(),
                image=self._poster_image(movie, alignment=ft.Alignment.TOP_CENTER),
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                content=self._shade(
                    padding=16,
                    content=DEx_Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        alignment=ft.MainAxisAlignment.END,
                        controls=[
                            DEx_Text("REPRODUCIENDO", size=11, weight=ft.FontWeight.BOLD, color="#FFFFFFCC", font_family=FONT_MONO),
                            DEx_Text(movie.title, size=22, weight=ft.FontWeight.W_900, color="#FFFFFF", text_align=ft.TextAlign.CENTER),
                        ],
                    ),
                ),
            )
            status = [self.progress_bar, self.lbl_player_time]
        else:
            title = self._last_finished.title if self._last_finished else "la película"
            screen = DEx_Container(
                height=120,
                border_radius=12,
                bgcolor="#1F2937",
                alignment=ft.Alignment.CENTER,
                content=DEx_Text(f"Terminaste de ver {title}", size=16, color="#FFFFFF"),
            )
            status = []

        return [
            screen,
            *status,
            DEx_Row(
                wrap=True,
                spacing=8,
                controls=[
                    DEx_FilledButton(
                        content="⏭ Siguiente en la cola",
                        bgcolor="#E50914",
                        color="#FFFFFF",
                        disabled=not upcoming,
                        on_click=lambda e: self._play_next(),
                    ),
                ],
            ),
            self._section_header("A continuación", self._structure_caption("Cola", "dequeue en O(1) desde el frente")),
            self._build_queue_list(),
        ]

    def _render_active_section(self):
        if self.navigator.current == PLAYER_SCREEN:
            controls = self._build_player()
        elif self.active_tab == "home":
            controls = self._build_home()
        elif self.active_tab == "catalog":
            controls = self._build_catalog()
        elif self.active_tab == "my_list":
            controls = self._build_my_list()
        else:
            controls = self._build_ratings()

        self.section_body.content = DEx_Column(spacing=16, controls=[self.back_btn, *controls])
        safe_update(self.section_body)

    def refresh(self):
        self._refresh_catalog_grid()
        self._render_active_section()

    # ------------------------------------------------------------------
    # Rail, metrics and layouts
    # ------------------------------------------------------------------

    def _matrix_metrics(self) -> tuple[list[tuple[str, str]], str]:
        """Occupancy and dense-vs-sparse memory for the live matrix.

        Dense is what the same data would cost in a plain 2D array. The saving
        is sign-aware, so when the sparse layout costs more than the dense one
        the caption says so instead of the number being clamped to zero.
        """
        matrix = self.service.matrix
        rows, cols = matrix.n_rows, matrix.n_cols
        occupied = matrix.size()

        dense = Metrics.memory_dense_bytes(rows, cols)
        sparse = Metrics.memory_sparse_bytes(occupied, rows, cols)
        saving = Metrics.memory_savings_percentage(dense, sparse)

        facts = [
            ("Ocupación", f"{Metrics.calculate_sparsity(occupied, rows, cols):.1f} %"),
            ("Densa", f"{dense} B"),
            ("Dispersa", f"{sparse} B"),
            ("Ahorro", f"{saving:+.1f} %"),
        ]
        caption = (
            "El nodo pesa más que el arreglo denso a esta ocupación."
            if saving <= 0
            else "El nodo pesa menos que el arreglo denso."
        )
        return facts, caption

    def _build_metrics_block(self) -> DEx_Container:
        """Read-only readout of the sparse matrix footprint."""
        facts, caption = self._matrix_metrics()
        return DEx_Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=10),
            border_radius=8,
            border=ft.Border.all(1, self._border_color()),
            content=DEx_Column(
                spacing=6,
                controls=[
                    DEx_Text("MATRIZ DISPERSA", size=10, weight=ft.FontWeight.BOLD, color=self._muted_color(), font_family=FONT_MONO),
                    *[
                        DEx_Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                DEx_Text(label, size=10, color=self._muted_color()),
                                DEx_Text(value, size=10, weight=ft.FontWeight.BOLD, color=self._title_color(), font_family=FONT_MONO),
                            ],
                        )
                        for label, value in facts
                    ],
                    DEx_Text(caption, size=9, color=self._muted_color()),
                ],
            ),
        )

    def _build_profile_badge(self) -> DEx_Container:
        """Pill with the active profile; tapping it opens the profile picker."""
        return DEx_Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=8),
            border_radius=20,
            bgcolor="#1F2937" if self.dark_mode else "#E5E7EB",
            ink=True,
            on_click=lambda e: self.on_switch_profile() if self.on_switch_profile else None,
            content=DEx_Row(
                spacing=8,
                tight=True,
                controls=[
                    DEx_Container(
                        width=22,
                        height=22,
                        border_radius=11,
                        bgcolor=self.current_profile.color,
                        alignment=ft.Alignment.CENTER,
                        content=DEx_Text(self.current_profile.name[0], size=11, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                    ),
                    DEx_Text(self.current_profile.name, size=13, weight=ft.FontWeight.W_600, color=self._title_color()),
                    DEx_Text("⇄", size=12, color=self._muted_color()),
                ],
            ),
        )

    def _build_sidebar(self) -> DEx_Container:
        """Left navigation rail: brand, the four sections, theme, profile, metrics.

        The rail is a plain top-aligned stack. Pinning the theme toggle and the
        profile switcher to the bottom was tried with a trailing expand spacer,
        but the page scrolls (``page.scroll = AUTO``), so the row has no bounded
        height for that spacer to distribute and it collapses to nothing.
        """
        return DEx_Container(
            width=232,
            padding=ft.Padding.only(right=28),
            content=DEx_Column(
                spacing=28,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    DEx_Column(
                        spacing=2,
                        controls=[
                            DEx_Text("STREAM", size=24, weight=ft.FontWeight.W_900, color="#E50914", font_family=FONT_MONO),
                            DEx_Text("Plataforma de Películas", size=11, color=self._muted_color()),
                        ],
                    ),
                    self.nav_tabs_column,
                    self.theme_btn,
                    self._build_profile_badge(),
                    self._build_metrics_block(),
                    DEx_Text("Pósters: TMDB (themoviedb.org)", size=9, color=self._muted_color()),
                ],
            ),
        )

    def _build_compact(self) -> ft.Control:
        """Phone layout: a top bar, the section body, and the metrics last.

        Section navigation lives in ``navigation_bar``, which the app view
        pins to the bottom of the page.
        """
        return DEx_Column(
            spacing=16,
            controls=[
                DEx_Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        DEx_Text("STREAM", size=22, weight=ft.FontWeight.W_900, color="#E50914", font_family=FONT_MONO),
                        self._build_profile_badge(),
                    ],
                ),
                DEx_Row(alignment=ft.MainAxisAlignment.END, controls=[self.theme_btn]),
                self.section_body,
                self._build_metrics_block(),
            ],
        )

    def build(self) -> ft.Control:
        self._sync_navigation()
        self.refresh()
        if self.run_task and not self._banner_running:
            self._banner_running = True
            self.run_task(self._banner_loop)

        if self.compact:
            return self._build_compact()

        return DEx_Row(
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                self._build_sidebar(),
                DEx_Container(
                    expand=True,
                    padding=ft.Padding.only(left=28),
                    border=ft.Border(left=ft.BorderSide(1, self._border_color())),
                    content=self.section_body,
                ),
            ],
        )
