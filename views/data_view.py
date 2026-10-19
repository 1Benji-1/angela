import flet as ft
from dex_framework import (
    DEx_Column,
    DEx_Row,
    DEx_ResponsiveRow,
    DEx_Container,
    DEx_Text,
    DEx_TextField,
    DEx_FilledButton,
    DEx_OutlinedButton,
)
from views.theme import (
    ACCENT_COLOR,
    BORDER_LIGHT,
    BORDER_DARK,
    TEXT_MUTED_LIGHT,
    TEXT_MUTED_DARK,
    TEXT_PRIMARY_LIGHT,
    TEXT_PRIMARY_DARK,
    STATE_ERROR,
    FONT_MONO,
    create_technical_card,
    create_status_badge,
    safe_update,
)


class DataView:
    """View 1: Data preparation, synthetic generation, CSV import, and summary metrics."""

    def __init__(self, on_generate=None, on_load_csv=None, on_reset=None):
        self.on_generate = on_generate
        self.on_load_csv = on_load_csv
        self.on_reset = on_reset

        # Inputs for synthetic generation
        self.txt_users = DEx_TextField(
            label="Número de usuarios",
            value="50",
            keyboard_type=ft.KeyboardType.NUMBER,
            dense=True,
        )
        self.txt_items = DEx_TextField(
            label="Número de ítems",
            value="50",
            keyboard_type=ft.KeyboardType.NUMBER,
            dense=True,
        )
        self.txt_ratings_per_user = DEx_TextField(
            label="Calificaciones por usuario",
            value="10",
            keyboard_type=ft.KeyboardType.NUMBER,
            dense=True,
        )

        # CSV input
        self.txt_csv_path = DEx_TextField(
            label="Ruta de archivo CSV",
            hint_text="ej: dataset.csv",
            dense=True,
            expand=True,
        )

        # Summary metric displays
        self.lbl_metric_users = DEx_Text("0", size=20, weight=ft.FontWeight.W_700, font_family=FONT_MONO)
        self.lbl_metric_items = DEx_Text("0", size=20, weight=ft.FontWeight.W_700, font_family=FONT_MONO)
        self.lbl_metric_ratings = DEx_Text("0", size=20, weight=ft.FontWeight.W_700, font_family=FONT_MONO)
        self.lbl_metric_density = DEx_Text("0.00%", size=20, weight=ft.FontWeight.W_700, font_family=FONT_MONO)

        # Status feedback container
        self.status_container = DEx_Container(
            content=create_status_badge("Sistema listo para inicializar datos.", is_error=False)
        )

    def set_status(self, message: str, is_error: bool = False, dark_mode: bool = False) -> None:
        self.status_container.content = create_status_badge(message, is_error, dark_mode)
        safe_update(self.status_container)

    def update_metrics(self, users: int, items: int, ratings: int, density: float) -> None:
        self.lbl_metric_users.value = str(users)
        self.lbl_metric_items.value = str(items)
        self.lbl_metric_ratings.value = str(ratings)
        self.lbl_metric_density.value = f"{density:.2f}%"
        safe_update(
            self.lbl_metric_users,
            self.lbl_metric_items,
            self.lbl_metric_ratings,
            self.lbl_metric_density,
        )

    def _build_metric_tile(self, label: str, control: ft.Control, dark_mode: bool = False) -> DEx_Container:
        border_col = BORDER_DARK if dark_mode else BORDER_LIGHT
        text_muted = TEXT_MUTED_DARK if dark_mode else TEXT_MUTED_LIGHT
        return DEx_Container(
            col={"xs": 6, "sm": 6},
            border=ft.Border.all(1, border_col),
            border_radius=4,
            padding=12,
            content=DEx_Column(
                spacing=4,
                controls=[
                    DEx_Text(label, size=11, color=text_muted),
                    control,
                ],
            ),
        )

    def build(self, dark_mode: bool = False) -> ft.Control:
        # Card 1: Generación sintética
        card_synthetic = create_technical_card(
            title="Generación de Datos Sintéticos",
            subtitle="Crea usuarios, ítems y calificaciones aleatorias para pruebas.",
            col={"xs": 12, "md": 6},
            dark_mode=dark_mode,
            content=DEx_Column(
                spacing=12,
                controls=[
                    self.txt_users,
                    self.txt_items,
                    self.txt_ratings_per_user,
                    DEx_FilledButton(
                        content="Generar datos sintéticos",
                        bgcolor=ACCENT_COLOR,
                        color="#FFFFFF",
                        on_click=lambda e: self.on_generate(
                            int(self.txt_users.value or 0),
                            int(self.txt_items.value or 0),
                            int(self.txt_ratings_per_user.value or 0),
                        ) if self.on_generate else None,
                    ),
                ],
            ),
        )

        # Card 2: Carga CSV y Resumen
        card_csv_and_summary = create_technical_card(
            title="Importación CSV y Estado Global",
            subtitle="Carga calificaciones desde archivo y consulta métricas de densidad.",
            col={"xs": 12, "md": 6},
            dark_mode=dark_mode,
            content=DEx_Column(
                spacing=16,
                controls=[
                    DEx_Row(
                        controls=[
                            self.txt_csv_path,
                            DEx_FilledButton(
                                content="Cargar CSV",
                                bgcolor=ACCENT_COLOR,
                                color="#FFFFFF",
                                on_click=lambda e: self.on_load_csv(self.txt_csv_path.value) if self.on_load_csv else None,
                            ),
                        ]
                    ),
                    DEx_Text(
                        "Formato esperado: user_id, item_id, rating (1 a 5)",
                        size=11,
                        color=TEXT_MUTED_DARK if dark_mode else TEXT_MUTED_LIGHT,
                    ),
                    DEx_ResponsiveRow(
                        controls=[
                            self._build_metric_tile("USUARIOS", self.lbl_metric_users, dark_mode),
                            self._build_metric_tile("ÍTEMS", self.lbl_metric_items, dark_mode),
                            self._build_metric_tile("CALIFICACIONES", self.lbl_metric_ratings, dark_mode),
                            self._build_metric_tile("DENSIDAD MATRIZ", self.lbl_metric_density, dark_mode),
                        ]
                    ),
                    DEx_Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            DEx_OutlinedButton(
                                content="Limpiar todo y reiniciar",
                                style=ft.ButtonStyle(
                                    color=STATE_ERROR,
                                    side=ft.BorderSide(1, STATE_ERROR),
                                ),
                                on_click=lambda e: self.on_reset() if self.on_reset else None,
                            ),
                        ],
                    ),
                    self.status_container,
                ],
            ),
        )

        return DEx_ResponsiveRow(
            spacing=16,
            run_spacing=16,
            controls=[
                card_synthetic,
                card_csv_and_summary,
            ],
        )
