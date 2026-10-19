import flet as ft
from dex_framework import (
    DEx_Column,
    DEx_Row,
    DEx_ResponsiveRow,
    DEx_Container,
    DEx_Text,
    DEx_TextField,
    DEx_FilledButton,
    DEx_Radio,
    DEx_RadioGroup,
)
from views.theme import (
    ACCENT_COLOR,
    BORDER_LIGHT,
    BORDER_DARK,
    TEXT_MUTED_LIGHT,
    TEXT_MUTED_DARK,
    BIT_OFF_LIGHT,
    BIT_OFF_DARK,
    FONT_MONO,
    create_technical_card,
    safe_update,
)


class BitsetView:
    """View 4: Inspect individual user BitSet, set operations (AND, OR, AND NOT), and Jaccard similarity."""

    def __init__(self, on_inspect_user=None, on_compare_users=None):
        self.on_inspect_user = on_inspect_user
        self.on_compare_users = on_compare_users

        # Single user inspection
        self.txt_single_user = DEx_TextField(label="ID de Usuario", hint_text="ej: 0", dense=True, expand=True)
        self.lbl_single_count = DEx_Text("0", size=16, weight=ft.FontWeight.W_700, font_family=FONT_MONO)
        self.container_single_bits = DEx_Row(wrap=True, spacing=3, run_spacing=3)

        # Comparison controls
        self.txt_user_a = DEx_TextField(label="Usuario A", hint_text="ej: 0", dense=True, expand=True)
        self.txt_user_b = DEx_TextField(label="Usuario B", hint_text="ej: 1", dense=True, expand=True)
        self.radio_op = DEx_RadioGroup(
            content=DEx_Row(
                wrap=True,
                spacing=8,
                controls=[
                    DEx_Radio(value="and", label="AND (En común)"),
                    DEx_Radio(value="diff_a", label="AND NOT (Solo A)"),
                    DEx_Radio(value="diff_b", label="Solo B"),
                    DEx_Radio(value="or", label="OR (Unión)"),
                ],
            ),
            value="and",
        )

        # Comparison results
        self.lbl_jaccard_val = DEx_Text("0.0000", size=22, weight=ft.FontWeight.W_700, font_family=FONT_MONO, color=ACCENT_COLOR)
        self.lbl_card_inter = DEx_Text("0", size=14, font_family=FONT_MONO)
        self.lbl_card_union = DEx_Text("0", size=14, font_family=FONT_MONO)
        self.container_result_bits = DEx_Row(wrap=True, spacing=3, run_spacing=3)

    def render_single_bitset(self, bitset_items: set[int], total_items: int = 50, dark_mode: bool = False):
        """Displays bits for a single user."""
        bit_off = BIT_OFF_DARK if dark_mode else BIT_OFF_LIGHT
        controls = []
        for i in range(total_items):
            is_active = i in bitset_items
            controls.append(
                DEx_Container(
                    width=16,
                    height=16,
                    border_radius=2,
                    bgcolor=ACCENT_COLOR if is_active else bit_off,
                    tooltip=f"Ítem {i}: {'Calificado' if is_active else 'Sin calificar'}",
                    animate=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
                )
            )
        self.container_single_bits.controls = controls
        self.lbl_single_count.value = f"{len(bitset_items)} de {total_items} bits encendidos"
        safe_update(self.container_single_bits, self.lbl_single_count)

    def render_operation_result(
        self,
        result_bits: set[int],
        jaccard: float,
        inter_count: int,
        union_count: int,
        total_items: int = 50,
        dark_mode: bool = False,
    ):
        """Displays resulting bits and metrics after comparison."""
        bit_off = BIT_OFF_DARK if dark_mode else BIT_OFF_LIGHT
        controls = []
        for i in range(total_items):
            is_active = i in result_bits
            controls.append(
                DEx_Container(
                    width=16,
                    height=16,
                    border_radius=2,
                    bgcolor=ACCENT_COLOR if is_active else bit_off,
                    tooltip=f"Ítem {i}: {'Activo en resultado' if is_active else 'Inactivo'}",
                    animate=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
                )
            )
        self.container_result_bits.controls = controls
        self.lbl_jaccard_val.value = f"{jaccard:.4f}"
        self.lbl_card_inter.value = f"|A ∩ B| = {inter_count}"
        self.lbl_card_union.value = f"|A ∪ B| = {union_count}"

        safe_update(
            self.container_result_bits,
            self.lbl_jaccard_val,
            self.lbl_card_inter,
            self.lbl_card_union,
        )

    def build(self, dark_mode: bool = False) -> ft.Control:
        card_single = create_technical_card(
            title="Mapa de Bits Individual",
            subtitle="Representación compacta de ítems calificados por un usuario.",
            col={"xs": 12, "md": 5},
            dark_mode=dark_mode,
            content=DEx_Column(
                spacing=14,
                controls=[
                    DEx_Row(
                        controls=[
                            self.txt_single_user,
                            DEx_FilledButton(
                                content="Ver BitSet",
                                bgcolor=ACCENT_COLOR,
                                color="#FFFFFF",
                                on_click=lambda e: self.on_inspect_user(
                                    int(self.txt_single_user.value or 0)
                                ) if self.on_inspect_user else None,
                            ),
                        ]
                    ),
                    self.lbl_single_count,
                    DEx_Container(
                        padding=12,
                        border=ft.Border.all(1, BORDER_DARK if dark_mode else BORDER_LIGHT),
                        border_radius=4,
                        content=self.container_single_bits,
                    ),
                ],
            ),
        )

        card_compare = create_technical_card(
            title="Operaciones entre Conjuntos y Similitud de Jaccard",
            subtitle="Cálculo algebraico bit a bit entre perfiles de usuario.",
            col={"xs": 12, "md": 7},
            dark_mode=dark_mode,
            content=DEx_Column(
                spacing=14,
                controls=[
                    DEx_Row(controls=[self.txt_user_a, self.txt_user_b]),
                    self.radio_op,
                    DEx_FilledButton(
                        content="Comparar Usuarios",
                        bgcolor=ACCENT_COLOR,
                        color="#FFFFFF",
                        on_click=lambda e: self.on_compare_users(
                            int(self.txt_user_a.value or 0),
                            int(self.txt_user_b.value or 0),
                            self.radio_op.value,
                        ) if self.on_compare_users else None,
                    ),
                    ft.Divider(height=1, color=BORDER_DARK if dark_mode else BORDER_LIGHT),
                    DEx_Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            DEx_Column(
                                spacing=2,
                                controls=[
                                    DEx_Text("SIMILITUD DE JACCARD", size=10, color=TEXT_MUTED_DARK if dark_mode else TEXT_MUTED_LIGHT),
                                    self.lbl_jaccard_val,
                                ],
                            ),
                            DEx_Column(
                                spacing=4,
                                controls=[
                                    self.lbl_card_inter,
                                    self.lbl_card_union,
                                ],
                            ),
                        ],
                    ),
                    DEx_Container(
                        padding=12,
                        border=ft.Border.all(1, BORDER_DARK if dark_mode else BORDER_LIGHT),
                        border_radius=4,
                        content=self.container_result_bits,
                    ),
                ],
            ),
        )

        return DEx_ResponsiveRow(
            spacing=16,
            run_spacing=16,
            controls=[
                card_single,
                card_compare,
            ],
        )
