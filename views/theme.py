import flet as ft
from dex_framework import DEx_Container, DEx_Text, DEx_Column

# Palette definitions
BG_LIGHT = "#F7F7F8"
BG_DARK = "#0D1117"
CARD_BG_LIGHT = "#FFFFFF"
CARD_BG_DARK = "#161B22"

TEXT_PRIMARY_LIGHT = "#1F2328"
TEXT_PRIMARY_DARK = "#E6EDF3"
TEXT_MUTED_LIGHT = "#656D76"
TEXT_MUTED_DARK = "#8B949E"

BORDER_LIGHT = "#D0D7DE"
BORDER_DARK = "#30363D"

ACCENT_COLOR = "#2F6FEB"
BIT_OFF_LIGHT = "#E6E8EB"
BIT_OFF_DARK = "#21262D"

STATE_SUCCESS = "#1A7F37"
STATE_ERROR = "#CF222E"

FONT_MONO = "monospace"


def safe_update(*controls: ft.Control | None) -> None:
    """Updates controls safely without failing if they are not yet mounted."""
    for c in controls:
        if c is not None:
            try:
                c.update()
            except RuntimeError:
                pass


def create_technical_card(
    title: str,
    subtitle: str | None,
    content: ft.Control,
    col: dict[str, int] | None = None,
    dark_mode: bool = False,
) -> DEx_Container:
    """Creates a sober technical card with thin borders and ample whitespace."""
    if col is None:
        col = {"xs": 12, "md": 6}

    card_bg = CARD_BG_DARK if dark_mode else CARD_BG_LIGHT
    border_color = BORDER_DARK if dark_mode else BORDER_LIGHT
    text_color = TEXT_PRIMARY_DARK if dark_mode else TEXT_PRIMARY_LIGHT
    muted_color = TEXT_MUTED_DARK if dark_mode else TEXT_MUTED_LIGHT

    header_controls = [
        DEx_Text(
            value=title,
            size=14,
            weight=ft.FontWeight.W_600,
            color=text_color,
        )
    ]

    if subtitle:
        header_controls.append(
            DEx_Text(
                value=subtitle,
                size=12,
                color=muted_color,
            )
        )

    return DEx_Container(
        col=col,
        bgcolor=card_bg,
        border=ft.Border.all(1, border_color),
        border_radius=6,
        padding=20,
        content=DEx_Column(
            spacing=16,
            controls=[
                DEx_Column(spacing=2, controls=header_controls),
                content,
            ],
        ),
    )


def create_status_badge(
    message: str,
    is_error: bool = False,
    dark_mode: bool = False,
) -> DEx_Container:
    """Renders a minimal status indicator with technical text formatting."""
    color = STATE_ERROR if is_error else STATE_SUCCESS
    bg_color = "#3A1A1A" if dark_mode and is_error else (
        "#1B2F23" if dark_mode else ("#FFEBE9" if is_error else "#E6F6EB")
    )

    return DEx_Container(
        padding=ft.padding.symmetric(horizontal=10, vertical=6),
        border_radius=4,
        border=ft.Border.all(1, color),
        bgcolor=bg_color,
        content=DEx_Text(
            value=message,
            size=12,
            weight=ft.FontWeight.W_500,
            color=color,
            font_family=FONT_MONO,
        ),
    )
