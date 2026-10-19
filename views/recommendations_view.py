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
    DEx_DataTable,
)
from views.theme import (
    ACCENT_COLOR,
    BORDER_LIGHT,
    BORDER_DARK,
    TEXT_MUTED_LIGHT,
    TEXT_MUTED_DARK,
    FONT_MONO,
    STATE_SUCCESS,
    create_technical_card,
    safe_update,
)


class RecommendationsView:
    """View 5: Generate recommendations, trace intermediate steps ('Qué pasó'), and compare memory consumption."""

    def __init__(self, on_generate_recommendations=None):
        self.on_generate_recommendations = on_generate_recommendations

        # Recommendation form
        self.txt_target_user = DEx_TextField(label="Usuario Objetivo", hint_text="ej: 0", dense=True, expand=True)
        self.slider_k = DEx_Slider(min=1, max=20, divisions=19, value=5, label="{value}")
        self.lbl_k_val = DEx_Text("5", size=14, weight=ft.FontWeight.W_600, font_family=FONT_MONO)
        self.slider_k.on_change = lambda e: self._on_k_slider_change()

        # Recommendation results table
        self.table_recommendations = DEx_DataTable(
            columns=[
                ft.DataColumn(label=DEx_Text("#", size=11, weight=ft.FontWeight.W_600)),
                ft.DataColumn(label=DEx_Text("ÍTEM", size=11, weight=ft.FontWeight.W_600)),
                ft.DataColumn(label=DEx_Text("SCORE ESTIMADO", size=11, weight=ft.FontWeight.W_600)),
            ],
            rows=[],
        )

        # "Qué pasó" - Intermediate steps lists
        self.txt_step1_similars = DEx_Text("Sin cálculo previo.", size=12, font_family=FONT_MONO)
        self.txt_step2_candidates = DEx_Text("Sin cálculo previo.", size=12, font_family=FONT_MONO)
        self.txt_step3_ranking = DEx_Text("Sin cálculo previo.", size=12, font_family=FONT_MONO)

        # Memory panel metrics
        self.lbl_dense_mem = DEx_Text("- KB", size=16, weight=ft.FontWeight.W_700, font_family=FONT_MONO)
        self.lbl_sparse_mem = DEx_Text("- KB", size=16, weight=ft.FontWeight.W_700, font_family=FONT_MONO)
        self.lbl_mem_savings = DEx_Text("-%", size=16, weight=ft.FontWeight.W_700, font_family=FONT_MONO, color=STATE_SUCCESS)

    def _on_k_slider_change(self):
        self.lbl_k_val.value = str(int(self.slider_k.value))
        safe_update(self.lbl_k_val)

    def set_results(
        self,
        recommendations: list[tuple[int, float]],
        similars: list[tuple[int, float]],
        candidates_count: int,
        dense_kb: float,
        sparse_kb: float,
    ):
        """Updates UI with computed recommendations and intermediate audit traces."""
        # Update Table
        self.table_recommendations.rows = [
            ft.DataRow(
                cells=[
                    ft.DataCell(DEx_Text(str(idx + 1), font_family=FONT_MONO)),
                    ft.DataCell(DEx_Text(str(item_id), font_family=FONT_MONO)),
                    ft.DataCell(
                        DEx_Text(
                            f"{score:.2f}",
                            font_family=FONT_MONO,
                            weight=ft.FontWeight.W_600,
                            color=ACCENT_COLOR,
                        )
                    ),
                ]
            )
            for idx, (item_id, score) in enumerate(recommendations)
        ]

        # Update Trace Steps
        similars_str = ", ".join([f"U{u} (J={j:.2f})" for u, j in similars[:5]]) or "Ninguno"
        self.txt_step1_similars.value = f"Top similares: {similars_str}"
        self.txt_step2_candidates.value = f"Ítems candidatos evaluados: {candidates_count}"
        self.txt_step3_ranking.value = f"Recomendaciones ordenadas: {len(recommendations)} ítems elegibles."

        # Memory
        savings = ((dense_kb - sparse_kb) / dense_kb * 100) if dense_kb > 0 else 0.0
        self.lbl_dense_mem.value = f"{dense_kb:.1f} KB"
        self.lbl_sparse_mem.value = f"{sparse_kb:.1f} KB"
        self.lbl_mem_savings.value = f"{savings:.1f}% ahorro"

        safe_update(
            self.table_recommendations,
            self.txt_step1_similars,
            self.txt_step2_candidates,
            self.txt_step3_ranking,
            self.lbl_dense_mem,
            self.lbl_sparse_mem,
            self.lbl_mem_savings,
        )

    def build(self, dark_mode: bool = False) -> ft.Control:
        card_recs = create_technical_card(
            title="Generador de Recomendaciones",
            subtitle="Filtrado colaborativo basado en usuarios usando BitSet y Matriz Dispersa.",
            col={"xs": 12, "md": 6},
            dark_mode=dark_mode,
            content=DEx_Column(
                spacing=14,
                controls=[
                    DEx_Row(
                        controls=[
                            self.txt_target_user,
                            DEx_FilledButton(
                                content="Calcular",
                                bgcolor=ACCENT_COLOR,
                                color="#FFFFFF",
                                on_click=lambda e: self.on_generate_recommendations(
                                    int(self.txt_target_user.value or 0),
                                    int(self.slider_k.value or 5),
                                ) if self.on_generate_recommendations else None,
                            ),
                        ]
                    ),
                    DEx_Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            DEx_Text("Cantidad de recomendaciones (k):", size=12),
                            self.lbl_k_val,
                        ],
                    ),
                    self.slider_k,
                    DEx_Container(
                        height=220,
                        border=ft.Border.all(1, BORDER_DARK if dark_mode else BORDER_LIGHT),
                        border_radius=4,
                        content=ft.ListView(
                            controls=[self.table_recommendations],
                            expand=True,
                        ),
                    ),
                ],
            ),
        )

        card_audit_and_memory = create_technical_card(
            title="Trazabilidad ('Qué pasó') y Análisis de Memoria",
            subtitle="Inspección de pasos intermedios y eficiencia de la estructura dispersa.",
            col={"xs": 12, "md": 6},
            dark_mode=dark_mode,
            content=DEx_Column(
                spacing=14,
                controls=[
                    DEx_Text("PASOS INTERMEDIOS DE INFERENCIA", size=11, weight=ft.FontWeight.W_600),
                    DEx_Container(
                        padding=10,
                        border=ft.Border.all(1, BORDER_DARK if dark_mode else BORDER_LIGHT),
                        border_radius=4,
                        content=DEx_Column(
                            spacing=6,
                            controls=[
                                self.txt_step1_similars,
                                self.txt_step2_candidates,
                                self.txt_step3_ranking,
                            ],
                        ),
                    ),
                    ft.Divider(height=1, color=BORDER_DARK if dark_mode else BORDER_LIGHT),
                    DEx_Text("CONSUMO DE MEMORIA (Densa vs Dispersa)", size=11, weight=ft.FontWeight.W_600),
                    DEx_ResponsiveRow(
                        controls=[
                            DEx_Container(
                                col={"xs": 4},
                                content=DEx_Column(
                                    spacing=2,
                                    controls=[
                                        DEx_Text("DENSA", size=10, color=TEXT_MUTED_DARK if dark_mode else TEXT_MUTED_LIGHT),
                                        self.lbl_dense_mem,
                                    ],
                                ),
                            ),
                            DEx_Container(
                                col={"xs": 4},
                                content=DEx_Column(
                                    spacing=2,
                                    controls=[
                                        DEx_Text("DISPERSA", size=10, color=TEXT_MUTED_DARK if dark_mode else TEXT_MUTED_LIGHT),
                                        self.lbl_sparse_mem,
                                    ],
                                ),
                            ),
                            DEx_Container(
                                col={"xs": 4},
                                content=DEx_Column(
                                    spacing=2,
                                    controls=[
                                        DEx_Text("EFICIENCIA", size=10, color=TEXT_MUTED_DARK if dark_mode else TEXT_MUTED_LIGHT),
                                        self.lbl_mem_savings,
                                    ],
                                ),
                            ),
                        ]
                    ),
                ],
            ),
        )

        return DEx_ResponsiveRow(
            spacing=16,
            run_spacing=16,
            controls=[
                card_recs,
                card_audit_and_memory,
            ],
        )
