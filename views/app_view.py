import flet as ft
from dex_framework import DEx_Container
from controllers.catalog_service import CatalogService, Profile
from views.profile_view import ProfileView
from views.catalog_view import CatalogView


class AppView:
    """Master application view managing profile picker, movie catalog, and ThemeMode toggling."""

    def __init__(self, page: ft.Page):
        self.page = page
        self.service = CatalogService()
        self.dark_mode = True  # Dark theme by default
        self.active_profile: Profile | None = None
        self.current_screen = "profile_select"  # 'profile_select' or 'catalog'

        self.profile_view = ProfileView(
            on_select_profile=self._select_profile,
            on_toggle_theme=self._toggle_theme,
            dark_mode=self.dark_mode,
            profiles=self.service.profiles,
        )
        self.catalog_view: CatalogView | None = None

        # Root container
        self.root_container = DEx_Container(expand=True)

        self.page_width = getattr(page, "width", None)

        self._configure_page()
        self.page.on_resize = self._on_resize

    def _configure_page(self):
        self.page.title = "Plataforma de Recomendación de Películas"
        self.page.theme_mode = ft.ThemeMode.DARK if self.dark_mode else ft.ThemeMode.LIGHT
        self.page.bgcolor = "#111827" if self.dark_mode else "#F9FAFB"
        self.page.padding = 24
        self.page.scroll = ft.ScrollMode.AUTO

    def _on_resize(self, e):
        """Re-renders so the layout follows the new width (rail vs bottom bar)."""
        self.page_width = getattr(e, "width", None) or self.page.width
        self._render_current_screen()
        self.page.update()

    def _select_profile(self, profile: Profile):
        self.active_profile = profile
        self.current_screen = "catalog"
        if not self.catalog_view:
            self.catalog_view = CatalogView(
                service=self.service,
                current_profile=profile,
                on_switch_profile=self._open_profile_picker,
                on_toggle_theme=self._toggle_theme,
                dark_mode=self.dark_mode,
                run_task=self.page.run_task,
            )
            # Add modal dialog to page overlays
            self.page.overlay.append(self.catalog_view.detail_dialog)
        else:
            self.catalog_view.set_profile(profile)

        self._render_current_screen()
        self.page.update()

    def _open_profile_picker(self):
        self.current_screen = "profile_select"
        self._render_current_screen()
        self.page.update()

    def _toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self.page.theme_mode = ft.ThemeMode.DARK if self.dark_mode else ft.ThemeMode.LIGHT
        self.page.bgcolor = "#111827" if self.dark_mode else "#F9FAFB"

        self.profile_view.set_theme(self.dark_mode)
        if self.catalog_view:
            self.catalog_view.set_theme(self.dark_mode)

        self._render_current_screen()
        self.page.update()

    def _render_current_screen(self):
        if self.current_screen == "profile_select":
            self.profile_view.set_layout(self.page_width)
            self.root_container.content = self.profile_view.build()
            self.page.navigation_bar = None
            self.page.padding = 12 if self.profile_view.compact else 24
        else:
            self.catalog_view.set_layout(self.page_width)
            self.root_container.content = self.catalog_view.build()
            # The bottom bar replaces the rail only on phone-width screens.
            self.page.navigation_bar = (
                self.catalog_view.navigation_bar if self.catalog_view.compact else None
            )
            self.page.padding = self.catalog_view.page_padding

    def build(self) -> ft.Control:
        self._render_current_screen()
        return self.root_container
