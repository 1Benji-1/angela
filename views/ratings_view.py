import flet as ft
from dex_framework import (
    DEx_Column,
    DEx_Row,
    DEx_ResponsiveRow,
    DEx_Container,
    DEx_Text,
    DEx_TextField,
    DEx_Slider,
    DEx_FilledButton,
    DEx_OutlinedButton,
    DEx_DataTable,
    DEx_Radio,
    DEx_RadioGroup,
)
from views.theme import (
    ACCENT_COLOR,
    BORDER_LIGHT,
    BORDER_DARK,
    TEXT_MUTED_LIGHT,
    TEXT_MUTED_DARK,
    STATE_ERROR,
    FONT_MONO,
    create_technical_card,
    create_status_badge,
    safe_update,
)


class RatingsView:
    """View 2: Register, modify, delete, and inspect ratings."""

    def __init__(self, on_rate=None, on_delete=None, on_query=None):
        self.on_rate = on_rate
        self.on_delete = on_delete
        self.on_query = on_query

        # Form fields
        self.txt_user_id = DEx_TextField(
            label="ID Usuario",
            hint_text="ej: 0",
            keyboard_type=ft.KeyboardType.NUMBER,
            dense=True,
            expand=True,
        )
        self.txt_item_id = DEx_TextField(
            label="ID Ítem",
            hint_text="ej: 0",
            keyboard_type=ft.KeyboardType.NUMBER,
            dense=True,
            expand=True,
        )
        self.slider_rating = DEx_Slider(
            min=1,
            max=5,
            divisions=4,
            value=3,
            label="{value}",
        )
        self.lbl_slider_val = DEx_Text("3", size=14, weight=ft.FontWeight.W_600, font_family=FONT_MONO)
        self.slider_rating.on_change = self._on_slider_change

        # Form status
        self.form_status = DEx_Container(
            content=create_status_badge("Listo para registrar o actualizar calificaciones.")
        )

        # Query controls
        self.radio_query_type = DEx_RadioGroup(
            content=DEx_Row(
                controls=[
                    DEx_Radio(value="user", label="Por Usuario"),
                    DEx_Radio(value="item", label="Por Ítem"),
                ]
            ),
            value="user",
        )
        self.txt_query_id = DEx_TextField(
            label="ID a consultar",
            hint_text="ej: 0",
            keyboard_type=ft.KeyboardType.NUMBER,
            dense=True,
            expand=True,
        )

        # Ratings table
        self.ratings_table = DEx_DataTable(
            columns=[
                ft.DataColumn(label=DEx_Text("USUARIO", size=12, weight=ft.FontWeight.W_600)),
                ft.DataColumn(label=DEx_Text("ÍTEM", size=12, weight=ft.FontWeight.W_600)),
                ft.DataColumn(label=DEx_Text("CALIFICACIÓN", size=12, weight=ft.FontWeight.W_600)),
            ],
            rows=[],
        )

    def _on_slider_change(self, e):
        self.lbl_slider_val.value = str(int(self.slider_rating.value))
        safe_update(self.lbl_slider_val)

    def set_status(self, message: str, is_error: bool = False, dark_mode: bool = False):
        self.form_status.content = create_status_badge(message, is_error, dark_mode)
        safe_update(self.form_status)

    def set_query_results(self, records: list[tuple[int, int, float]]):
        """Populates the ratings table with (user_id, item_id, rating) rows."""
        self.ratings_table.rows = [
            ft.DataRow(
                cells=[
                    ft.DataCell(DEx_Text(str(u), font_family=FONT_MONO)),
                    ft.DataCell(DEx_Text(str(i), font_family=FONT_MONO)),
                    ft.DataCell(
                        DEx_Text(
                            f"{r:.1f} ★",
                            font_family=FONT_MONO,
                            weight=ft.FontWeight.W_600,
                            color=ACCENT_COLOR,
                        )
                    ),
                ]
            )
            for u, i, r in records
        ]
        safe_update(self.ratings_table)

    def build(self, dark_mode: bool = False) -> ft.Control:
        card_form = create_technical_card(
            title="Alimentación de Estructuras (rate)",
            subtitle="Actualiza en simultáneo la Matriz Dispersa y el Mapa de Bits.",
            col={"xs": 12, "md": 6},
            dark_mode=dark_mode,
            content=DEx_Column(
                spacing=14,
                controls=[
                    DEx_Row(controls=[self.txt_user_id, self.txt_item_id]),
                    DEx_Column(
                        spacing=4,
                        controls=[
                            DEx_Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    DEx_Text("Valor de calificación (1 a 5):", size=12),
                                    self.lbl_slider_val,
                                ],
                            ),
                            self.slider_rating,
                        ],
                    ),
                    DEx_Row(
                        spacing=10,
                        controls=[
                            DEx_FilledButton(
                                content="Registrar / Modificar",
                                bgcolor=ACCENT_COLOR,
                                color="#FFFFFF",
                                on_click=lambda e: self.on_rate(
                                    int(self.txt_user_id.value or 0),
                                    int(self.txt_item_id.value or 0),
                                    float(self.slider_rating.value),
                                ) if self.on_rate else None,
                            ),
                            DEx_OutlinedButton(
                                content="Eliminar",
                                style=ft.ButtonStyle(
                                    color=STATE_ERROR,
                                    side=ft.BorderSide(1, STATE_ERROR),
                                ),
                                on_click=lambda e: self.on_delete(
                                    int(self.txt_user_id.value or 0),
                                    int(self.txt_item_id.value or 0),
                                ) if self.on_delete else None,
                            ),
                        ],
                    ),
                    self.form_status,
                ],
            ),
        )

        card_query = create_technical_card(
            title="Consulta de Calificaciones",
            subtitle="Filtra todas las calificaciones registradas por usuario o ítem.",
            col={"xs": 12, "md": 6},
            dark_mode=dark_mode,
            content=DEx_Column(
                spacing=14,
                controls=[
                    self.radio_query_type,
                    DEx_Row(
                        controls=[
                            self.txt_query_id,
                            DEx_FilledButton(
                                content="Buscar",
                                bgcolor=ACCENT_COLOR,
                                color="#FFFFFF",
                                on_click=lambda e: self.on_query(
                                    self.radio_query_type.value,
                                    int(self.txt_query_id.value or 0),
                                ) if self.on_query else None,
                            ),
                        ]
                    ),
                    DEx_Container(
                        height=250,
                        border=ft.Border.all(1, BORDER_DARK if dark_mode else BORDER_LIGHT),
                        border_radius=4,
                        content=ft.ListView(
                            controls=[self.ratings_table],
                            expand=True,
                        ),
                    ),
                ],
            ),
        )

        return DEx_ResponsiveRow(
            spacing=16,
            run_spacing=16,
            controls=[
                card_form,
                card_query,
            ],
        )
