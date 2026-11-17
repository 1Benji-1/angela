import flet as ft
from dex_framework import (
    DEx_Column,
    DEx_Row,
    DEx_Container,
    DEx_Text,
    DEx_OutlinedButton,
)
from controllers.catalog_service import Profile, PROFILES
from views.theme import FONT_MONO, COMPACT_BREAKPOINT


class ProfileView:
    """Netflix-style profile picker screen ('¿Quién está viendo?')."""

    def __init__(
        self,
        on_select_profile,
        on_toggle_theme=None,
        dark_mode: bool = True,
        profiles=None,
    ):
        self.on_select_profile = on_select_profile
        self.on_toggle_theme = on_toggle_theme
        self.dark_mode = dark_mode
        # The service owns the profiles; the module constant is only a fallback.
        self.profiles = list(PROFILES if profiles is None else profiles)

        self.compact = False

    def set_theme(self, dark_mode: bool):
        self.dark_mode = dark_mode

    def set_layout(self, page_width: float | None):
        """Uses a smaller title on phone-width screens; unknown width stays wide."""
        self.compact = page_width is not None and page_width < COMPACT_BREAKPOINT

    def _build_profile_card(self, profile: Profile) -> DEx_Container:
        name_color = "#E5E5E5" if self.dark_mode else "#1F2328"
        return DEx_Container(
            width=130,
            height=160,
            border_radius=8,
            padding=10,
            ink=True,
            on_click=lambda e: self.on_select_profile(profile),
            content=DEx_Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
                controls=[
                    # Avatar box
                    DEx_Container(
                        width=90,
                        height=90,
                        border_radius=6,
                        bgcolor=profile.color,
                        alignment=ft.Alignment.CENTER,
                        content=DEx_Text(
                            profile.name[0],
                            size=40,
                            weight=ft.FontWeight.BOLD,
                            color="#FFFFFF",
                            font_family=FONT_MONO,
                        ),
                    ),
                    # Name label
                    DEx_Text(
                        profile.name,
                        size=15,
                        weight=ft.FontWeight.W_500,
                        color=name_color,
                    ),
                ],
            ),
        )

    def build(self) -> ft.Control:
        profile_cards = [self._build_profile_card(p) for p in self.profiles]
        title_color = "#FFFFFF" if self.dark_mode else "#111827"

        theme_btn = DEx_OutlinedButton(
            content="Modo Claro" if self.dark_mode else "Modo Oscuro",
            style=ft.ButtonStyle(
                color="#F3F4F6" if self.dark_mode else "#1F2328",
                side=ft.BorderSide(1, "#4B5563" if self.dark_mode else "#D0D7DE"),
            ),
            on_click=lambda e: self.on_toggle_theme() if self.on_toggle_theme else None,
        )

        return DEx_Column(
            expand=True,
            controls=[
                # Top bar with theme toggle
                DEx_Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=[theme_btn],
                ),
                # Main profile picker
                DEx_Container(
                    expand=True,
                    alignment=ft.Alignment.CENTER,
                    content=DEx_Column(
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=36,
                        controls=[
                            DEx_Text(
                                "¿Quién está viendo?",
                                size=26 if self.compact else 34,
                                weight=ft.FontWeight.W_700,
                                color=title_color,
                            ),
                            DEx_Row(
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=20,
                                wrap=True,
                                controls=profile_cards,
                            ),
                        ],
                    ),
                ),
            ],
        )
