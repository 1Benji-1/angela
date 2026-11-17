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
from controllers.catalog_service import CatalogService, Profile
from views.theme import safe_update, FONT_MONO, COMPACT_BREAKPOINT

WIDE_PAGE_PADDING = 24
COMPACT_PAGE_PADDING = 12
CARD_WIDTH = 175
CARD_SPACING = 14
DIALOG_WIDTH = 420

# (tab id, rail label, bottom bar label, bottom bar icon)
TABS = [
    ("catalog", "🎬 Catálogo General", "Catálogo", ft.Icons.MOVIE),
    ("recommendations", "✨ Para ti", "Para ti", ft.Icons.AUTO_AWESOME),
    ("ratings", "⭐ Mis Calificaciones", "Mis notas", ft.Icons.STAR),
]


class CatalogView:
    """Netflix-style catalog divided into distinct sections: Catálogo, Para ti, and Mis Calificaciones, with theme toggle."""

    def __init__(
        self,
        service: CatalogService,
        current_profile: Profile,
        on_switch_profile=None,
        on_toggle_theme=None,
        dark_mode: bool = True,
    ):
        self.service = service
        self.current_profile = current_profile
        self.on_switch_profile = on_switch_profile
        self.on_toggle_theme = on_toggle_theme
        self.dark_mode = dark_mode

        self.active_tab = "catalog"  # 'catalog', 'recommendations', 'ratings'
        self.selected_genre_mask = 0  # 0 means All

        # Responsive layout state, driven by set_layout()
        self.compact = False
        self.page_padding = WIDE_PAGE_PADDING
        self.card_width = CARD_WIDTH

        # Containers for each section
        self.container_recommendations = DEx_Row(wrap=True, spacing=CARD_SPACING, run_spacing=CARD_SPACING)
        self.container_my_ratings = DEx_Row(wrap=True, spacing=CARD_SPACING, run_spacing=CARD_SPACING)
        self.container_catalog = DEx_Row(wrap=True, spacing=CARD_SPACING, run_spacing=CARD_SPACING)

        # Bottom navigation bar used on phone-width screens
        self.navigation_bar = ft.NavigationBar(
            selected_index=0,
            on_change=self._on_nav_change,
            destinations=[
                ft.NavigationBarDestination(icon=icon, label=label)
                for _, _, label, icon in TABS
            ],
        )

        # Section nav rail (vertical) and body
        self.nav_tabs_column = DEx_Column(
            spacing=6,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self.section_body = DEx_Container(expand=True)

        # Theme toggle button
        self.theme_btn = DEx_OutlinedButton(
            content="Modo Claro" if self.dark_mode else "Modo Oscuro",
            style=ft.ButtonStyle(
                color="#F3F4F6" if self.dark_mode else "#1F2328",
                side=ft.BorderSide(1, "#4B5563" if self.dark_mode else "#D0D7DE"),
            ),
            on_click=lambda e: self.on_toggle_theme() if self.on_toggle_theme else None,
        )

        # Dialog for movie detail & rating
        self.current_modal_movie: Movie | None = None
        self.lbl_modal_title = DEx_Text("", size=18, weight=ft.FontWeight.BOLD, color="#FFFFFF" if self.dark_mode else "#111827")
        self.lbl_modal_genres = DEx_Text("", size=12, color="#9CA3AF" if self.dark_mode else "#4B5563")
        self.lbl_modal_desc = DEx_Text("", size=13, color="#D1D5DB" if self.dark_mode else "#374151")
        self.lbl_modal_rating_val = DEx_Text("-", size=14, weight=ft.FontWeight.BOLD, font_family=FONT_MONO, color="#F59E0B")
        self.row_stars = DEx_Row(spacing=4)

        self.detail_dialog = ft.AlertDialog(
            title=self.lbl_modal_title,
            content=DEx_Container(
                width=DIALOG_WIDTH,
                content=DEx_Column(
                    spacing=12,
                    controls=[
                        self.lbl_modal_genres,
                        self.lbl_modal_desc,
                        ft.Divider(height=1, color="#374151" if self.dark_mode else "#E5E7EB"),
                        DEx_Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                DEx_Text("Tu Calificación:", size=13, weight=ft.FontWeight.W_600, color="#FFFFFF" if self.dark_mode else "#111827"),
                                self.lbl_modal_rating_val,
                            ],
                        ),
                        self.row_stars,
                    ],
                ),
            ),
            actions=[
                DEx_OutlinedButton(
                    content="Cerrar",
                    on_click=lambda e: self._close_modal(),
                ),
            ],
        )

    def set_theme(self, dark_mode: bool):
        self.dark_mode = dark_mode
        self.theme_btn.content = "Modo Claro" if self.dark_mode else "Modo Oscuro"
        self.theme_btn.style = ft.ButtonStyle(
            color="#F3F4F6" if self.dark_mode else "#1F2328",
            side=ft.BorderSide(1, "#4B5563" if self.dark_mode else "#D0D7DE"),
        )
        self.refresh()

    def set_layout(self, page_width: float | None):
        """Switches between the desktop rail and the phone layout.

        An unknown width keeps the desktop layout. On a phone the cards shrink
        so two of them fit side by side, and the detail dialog fits the screen.
        """
        self.compact = page_width is not None and page_width < COMPACT_BREAKPOINT
        if self.compact:
            self.page_padding = COMPACT_PAGE_PADDING
            usable = page_width - 2 * self.page_padding
            self.card_width = min(CARD_WIDTH, int((usable - CARD_SPACING) // 2))
            self.detail_dialog.content.width = min(DIALOG_WIDTH, usable - 48)
        else:
            self.page_padding = WIDE_PAGE_PADDING
            self.card_width = CARD_WIDTH
            self.detail_dialog.content.width = DIALOG_WIDTH

    def set_profile(self, profile: Profile):
        self.current_profile = profile
        self.refresh()

    def _open_movie_modal(self, movie: Movie):
        self.current_modal_movie = movie
        self.lbl_modal_title.value = f"{movie.title} ({movie.year})"
        self.lbl_modal_genres.value = " • ".join(movie.get_genre_labels())
        self.lbl_modal_desc.value = movie.description

        current_rating = self.service.get_rating(self.current_profile.id, movie.id)
        self._update_modal_stars(current_rating)

        self.detail_dialog.open = True
        safe_update(self.detail_dialog)

    def _close_modal(self):
        self.detail_dialog.open = False
        safe_update(self.detail_dialog)

    def _set_rating(self, rating: float):
        if self.current_modal_movie:
            self.service.rate(self.current_profile.id, self.current_modal_movie.id, rating)
            self._update_modal_stars(rating)
            self.refresh()

    def _update_modal_stars(self, rating: float):
        self.lbl_modal_rating_val.value = f"{rating:.1f} ★" if rating > 0 else "Sin calificar"
        stars = []
        for i in range(1, 6):
            is_active = i <= rating
            val = float(i)
            stars.append(
                DEx_FilledButton(
                    content=f"{i} ★",
                    bgcolor="#F59E0B" if is_active else ("#374151" if self.dark_mode else "#E5E7EB"),
                    color="#FFFFFF" if is_active or self.dark_mode else "#1F2328",
                    on_click=lambda e, r=val: self._set_rating(r),
                )
            )
        self.row_stars.controls = stars
        safe_update(self.lbl_modal_rating_val, self.row_stars)

    def _build_movie_card(self, movie: Movie, subtitle_text: str | None = None) -> DEx_Container:
        user_rating = self.service.get_rating(self.current_profile.id, movie.id)
        has_rated = user_rating > 0

        badges = [
            DEx_Container(
                bgcolor="#00000088",
                border_radius=4,
                padding=ft.padding.symmetric(horizontal=6, vertical=2),
                content=DEx_Text(str(movie.year), size=10, color="#E5E7EB", font_family=FONT_MONO),
            )
        ]

        if has_rated:
            badges.append(
                DEx_Container(
                    bgcolor="#F59E0B",
                    border_radius=4,
                    padding=ft.padding.symmetric(horizontal=6, vertical=2),
                    content=DEx_Text(f"{user_rating:.1f} ★", size=10, weight=ft.FontWeight.BOLD, color="#111827"),
                )
            )

        card_content = [
            DEx_Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=badges),
            DEx_Column(
                spacing=2,
                controls=[
                    DEx_Text(
                        movie.title,
                        size=14,
                        weight=ft.FontWeight.W_700,
                        color="#FFFFFF",
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    DEx_Text(
                        ", ".join(movie.get_genre_labels()[:2]),
                        size=11,
                        color="#E5E7EBCC",
                    ),
                ],
            ),
        ]

        if subtitle_text:
            card_content.append(
                DEx_Container(
                    bgcolor="#00000099",
                    padding=4,
                    border_radius=3,
                    content=DEx_Text(
                        subtitle_text,
                        size=10,
                        color="#60A5FA",
                        italic=True,
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                )
            )

        return DEx_Container(
            width=self.card_width,
            height=210,
            border_radius=8,
            padding=12,
            bgcolor=movie.get_primary_color(),
            border=ft.Border.all(1, "#374151" if self.dark_mode else "#D1D5DB"),
            ink=True,
            on_click=lambda e: self._open_movie_modal(movie),
            content=DEx_Column(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=card_content,
            ),
        )

    def _toggle_genre_filter(self, genre_bit: int):
        if self.selected_genre_mask == genre_bit:
            self.selected_genre_mask = 0  # Unselect
        else:
            self.selected_genre_mask = genre_bit
        self.refresh()

    def _switch_tab(self, tab_id: str):
        self.active_tab = tab_id
        self.navigation_bar.selected_index = [t[0] for t in TABS].index(tab_id)
        self._update_tab_buttons()
        self._render_active_section()
        safe_update(self.section_body, self.navigation_bar)

    def _on_nav_change(self, e):
        self._switch_tab(TABS[self.navigation_bar.selected_index][0])

    def _update_tab_buttons(self):
        # Rail labels stay short so they fit the 232px sidebar; the section
        # headers spell the full name out.
        buttons = []
        for tab_id, label, _, _ in TABS:
            is_active = self.active_tab == tab_id
            if is_active:
                buttons.append(
                    DEx_FilledButton(
                        content=label,
                        bgcolor="#E50914" if tab_id == "catalog" else "#2563EB",
                        color="#FFFFFF",
                        on_click=lambda e, t=tab_id: self._switch_tab(t),
                    )
                )
            else:
                buttons.append(
                    DEx_OutlinedButton(
                        content=label,
                        style=ft.ButtonStyle(
                            color="#9CA3AF" if self.dark_mode else "#4B5563",
                            side=ft.BorderSide(1, "#374151" if self.dark_mode else "#D1D5DB"),
                        ),
                        on_click=lambda e, t=tab_id: self._switch_tab(t),
                    )
                )
        self.nav_tabs_column.controls = buttons
        safe_update(self.nav_tabs_column)

    def _render_active_section(self):
        text_title_color = "#FFFFFF" if self.dark_mode else "#111827"
        text_muted_color = "#9CA3AF" if self.dark_mode else "#4B5563"
        inactive_genre_bg = "#1F2937" if self.dark_mode else "#E5E7EB"
        inactive_genre_text = "#FFFFFF" if self.dark_mode else "#1F2937"

        if self.active_tab == "catalog":
            genre_buttons = [
                DEx_FilledButton(
                    content="Todos",
                    bgcolor="#2563EB" if self.selected_genre_mask == 0 else inactive_genre_bg,
                    color="#FFFFFF" if self.selected_genre_mask == 0 else inactive_genre_text,
                    on_click=lambda e: self._toggle_genre_filter(0),
                )
            ]
            for bit, (name, _) in GENRE_MAP.items():
                is_active = self.selected_genre_mask == bit
                genre_buttons.append(
                    DEx_FilledButton(
                        content=name,
                        bgcolor="#2563EB" if is_active else inactive_genre_bg,
                        color="#FFFFFF" if is_active else inactive_genre_text,
                        on_click=lambda e, b=bit: self._toggle_genre_filter(b),
                    )
                )

            self.section_body.content = DEx_Column(
                spacing=16,
                controls=[
                    DEx_Column(
                        spacing=4,
                        controls=[
                            DEx_Text("Explorar Catálogo", size=20, weight=ft.FontWeight.BOLD, color=text_title_color),
                            DEx_Text("Filtra instantáneamente por categorías evaluadas mediante máscaras de bits (AND / OR).", size=12, color=text_muted_color),
                        ],
                    ),
                    DEx_Row(wrap=True, spacing=6, controls=genre_buttons),
                    self.container_catalog,
                ],
            )
        elif self.active_tab == "recommendations":
            self.section_body.content = DEx_Column(
                spacing=16,
                controls=[
                    DEx_Column(
                        spacing=4,
                        controls=[
                            DEx_Text("Recomendaciones para ti", size=20, weight=ft.FontWeight.BOLD, color=text_title_color),
                            DEx_Text("Calculadas mediante similitud de Jaccard comparando el mapa de bits de tu perfil con otros usuarios.", size=12, color=text_muted_color),
                        ],
                    ),
                    self.container_recommendations,
                ],
            )
        else:  # 'ratings'
            rated_count = self.service.rated_count(self.current_profile.id)
            self.section_body.content = DEx_Column(
                spacing=16,
                controls=[
                    DEx_Column(
                        spacing=4,
                        controls=[
                            DEx_Text("Mis Calificaciones", size=20, weight=ft.FontWeight.BOLD, color=text_title_color),
                            DEx_Text(f"Has calificado {rated_count} películas. Cada calificación ocupa una celda en tu fila de la matriz dispersa.", size=12, color=text_muted_color),
                        ],
                    ),
                    self.container_my_ratings,
                ],
            )

        safe_update(self.section_body)

    def refresh(self):
        text_muted_color = "#9CA3AF" if self.dark_mode else "#4B5563"

        # 1. Update Recommendations
        recs, _, _ = self.service.get_recommendations(self.current_profile.id, k=8)
        if recs:
            rec_cards = [self._build_movie_card(m, subtitle_text=reason) for m, _, reason in recs]
        else:
            rec_cards = [
                DEx_Text(
                    "Califica más películas para recibir recomendaciones personalizadas basadas en Jaccard.",
                    size=12,
                    color=text_muted_color,
                )
            ]
        self.container_recommendations.controls = rec_cards

        # 2. Update My Ratings
        my_ratings = self.service.get_user_ratings(self.current_profile.id)
        if my_ratings:
            rated_cards = [self._build_movie_card(m) for m, _ in my_ratings]
        else:
            rated_cards = [
                DEx_Text(
                    "Todavía no has calificado ninguna película. ¡Toca una tarjeta en el Catálogo para calificar!",
                    size=12,
                    color=text_muted_color,
                )
            ]
        self.container_my_ratings.controls = rated_cards

        # 3. Update General Catalog (Filtered by bitmask)
        filtered_movies = []
        for m in self.service.movies:
            if self.selected_genre_mask == 0 or m.has_genre(self.selected_genre_mask):
                filtered_movies.append(m)

        self.container_catalog.controls = [self._build_movie_card(m) for m in filtered_movies]

        self._render_active_section()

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
        """Read-only readout of the sparse matrix footprint, at the foot of the rail."""
        text_muted_color = "#9CA3AF" if self.dark_mode else "#4B5563"
        text_color = "#FFFFFF" if self.dark_mode else "#111827"
        border_color = "#374151" if self.dark_mode else "#E5E7EB"

        facts, caption = self._matrix_metrics()

        return DEx_Container(
            padding=ft.padding.symmetric(horizontal=10, vertical=10),
            border_radius=8,
            border=ft.Border.all(1, border_color),
            content=DEx_Column(
                spacing=6,
                controls=[
                    DEx_Text(
                        "MATRIZ DISPERSA",
                        size=10,
                        weight=ft.FontWeight.BOLD,
                        color=text_muted_color,
                        font_family=FONT_MONO,
                    ),
                    *[
                        DEx_Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                DEx_Text(label, size=10, color=text_muted_color),
                                DEx_Text(
                                    value,
                                    size=10,
                                    weight=ft.FontWeight.BOLD,
                                    color=text_color,
                                    font_family=FONT_MONO,
                                ),
                            ],
                        )
                        for label, value in facts
                    ],
                    DEx_Text(caption, size=9, color=text_muted_color),
                ],
            ),
        )

    def _build_sidebar(self) -> DEx_Container:
        """Left navigation rail: brand, the three sections, theme and profile.

        The rail is a plain top-aligned stack. Pinning the theme toggle and the
        profile switcher to the bottom was tried with a trailing expand spacer,
        but the page scrolls (``page.scroll = AUTO``), so the row has no bounded
        height for that spacer to distribute and it collapses to nothing.
        """
        text_muted_color = "#9CA3AF" if self.dark_mode else "#4B5563"

        return DEx_Container(
            width=232,
            padding=ft.padding.only(right=28),
            content=DEx_Column(
                spacing=28,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    DEx_Column(
                        spacing=2,
                        controls=[
                            DEx_Text(
                                "STREAM",
                                size=24,
                                weight=ft.FontWeight.W_900,
                                color="#E50914",
                                font_family=FONT_MONO,
                            ),
                            DEx_Text("Plataforma de Películas", size=11, color=text_muted_color),
                        ],
                    ),
                    self.nav_tabs_column,
                    # Dark / Light theme toggle button
                    self.theme_btn,
                    # Profile switcher badge
                    self._build_profile_badge(),
                    # Sparse matrix footprint, at the foot of the rail
                    self._build_metrics_block(),
                ],
            ),
        )

    def _build_profile_badge(self) -> DEx_Container:
        """Pill with the active profile; tapping it opens the profile picker."""
        text_muted_color = "#9CA3AF" if self.dark_mode else "#4B5563"
        return DEx_Container(
            padding=ft.padding.symmetric(horizontal=10, vertical=8),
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
                    DEx_Text(
                        self.current_profile.name,
                        size=13,
                        weight=ft.FontWeight.W_600,
                        color="#FFFFFF" if self.dark_mode else "#111827",
                    ),
                    DEx_Text("⇄", size=12, color=text_muted_color),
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
                        DEx_Text(
                            "STREAM",
                            size=22,
                            weight=ft.FontWeight.W_900,
                            color="#E50914",
                            font_family=FONT_MONO,
                        ),
                        self._build_profile_badge(),
                    ],
                ),
                DEx_Row(alignment=ft.MainAxisAlignment.END, controls=[self.theme_btn]),
                self.section_body,
                self._build_metrics_block(),
            ],
        )

    def build(self) -> ft.Control:
        divider_color = "#374151" if self.dark_mode else "#E5E7EB"

        self._update_tab_buttons()
        self.refresh()

        if self.compact:
            return self._build_compact()

        return DEx_Row(
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                self._build_sidebar(),
                DEx_Container(
                    expand=True,
                    padding=ft.padding.only(left=28),
                    border=ft.Border(left=ft.BorderSide(1, divider_color)),
                    content=self.section_body,
                ),
            ],
        )
