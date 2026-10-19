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
    BIT_OFF_LIGHT,
    BIT_OFF_DARK,
    FONT_MONO,
    create_technical_card,
    create_status_badge,
    safe_update,
)


class SparseMatrixView:
    """View 3: Paginated visual grid, cell query, row/column highlighting, and occupancy metrics."""

    def __init__(self, on_get_cell=None, on_page_change=None, on_highlight=None):
        self.on_get_cell = on_get_cell
        self.on_page_change = on_page_change
        self.on_highlight = on_highlight

        self.row_page = 0
        self.col_page = 0
        self.page_size = 20

        self.highlight_row: int | None = None
        self.highlight_col: int | None = None

        # Stats
        self.lbl_occupied = DEx_Text("0", size=18, weight=ft.FontWeight.W_700, font_family=FONT_MONO)
        self.lbl_total_cells = DEx_Text("0", size=18, weight=ft.FontWeight.W_700, font_family=FONT_MONO)
        self.lbl_sparsity = DEx_Text("0.00%", size=18, weight=ft.FontWeight.W_700, font_family=FONT_MONO)

        # Direct cell query
        self.txt_get_row = DEx_TextField(label="Fila (Usuario)", hint_text="0", dense=True, expand=True)
        self.txt_get_col = DEx_TextField(label="Columna (Ítem)", hint_text="0", dense=True, expand=True)
        self.lbl_cell_result = DEx_Text("-", size=14, weight=ft.FontWeight.W_600, font_family=FONT_MONO)

        # Highlight inputs
        self.txt_hl_row = DEx_TextField(label="Resaltar Fila", hint_text="ej: 0", dense=True, expand=True)
        self.txt_hl_col = DEx_TextField(label="Resaltar Columna", hint_text="ej: 0", dense=True, expand=True)

        # Grid view container
        self.grid_container = DEx_Column(spacing=2)
        self.lbl_page_info = DEx_Text(
            f"Filas 0..19 | Columnas 0..19",
            size=12,
            font_family=FONT_MONO,
        )

    def set_metrics(self, occupied: int, n_rows: int, n_cols: int):
        total = n_rows * n_cols
        ratio = (occupied / total * 100) if total > 0 else 0.0
        self.lbl_occupied.value = f"{occupied:,}"
        self.lbl_total_cells.value = f"{total:,}"
        self.lbl_sparsity.value = f"{ratio:.2f}%"
        safe_update(self.lbl_occupied, self.lbl_total_cells, self.lbl_sparsity)

    def set_query_result(self, row: int, col: int, value: float):
        self.lbl_cell_result.value = f"M[{row}, {col}] = {value}"
        safe_update(self.lbl_cell_result)

    def render_grid(
        self,
        occupied_cells: set[tuple[int, int]],
        dark_mode: bool = False,
    ):
        """Renders the 20x20 paginated viewport with subtle activation transition."""
        bit_off = BIT_OFF_DARK if dark_mode else BIT_OFF_LIGHT
        highlight_color = "#D97706"  # Amber accent for highlighted row/col intersection

        rows = []
        start_r = self.row_page * self.page_size
        start_c = self.col_page * self.page_size

        for r_idx in range(start_r, start_r + self.page_size):
            cell_row = []
            is_row_hl = self.highlight_row is not None and r_idx == self.highlight_row

            for c_idx in range(start_c, start_c + self.page_size):
                is_col_hl = self.highlight_col is not None and c_idx == self.highlight_col
                is_occupied = (r_idx, c_idx) in occupied_cells

                if is_row_hl and is_col_hl:
                    bg = highlight_color
                elif is_occupied:
                    bg = ACCENT_COLOR
                elif is_row_hl or is_col_hl:
                    bg = "#388BFD" if dark_mode else "#B6D3FE"
                else:
                    bg = bit_off

                cell_row.append(
                    DEx_Container(
                        width=14,
                        height=14,
                        border_radius=2,
                        bgcolor=bg,
                        tooltip=f"Fila {r_idx}, Col {c_idx}{' (Ocupada)' if is_occupied else ''}",
                        animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
                    )
                )

            rows.append(DEx_Row(spacing=2, controls=cell_row))

        self.grid_container.controls = rows
        self.lbl_page_info.value = f"Filas {start_r}..{start_r + self.page_size - 1} | Columnas {start_c}..{start_c + self.page_size - 1}"
        safe_update(self.grid_container, self.lbl_page_info)

    def build(self, dark_mode: bool = False) -> ft.Control:
        card_controls = create_technical_card(
            title="Métricas y Consulta de la Matriz",
            subtitle="Inspección directa mediante get() y selector de resaltado ortogonal.",
            col={"xs": 12, "md": 5},
            dark_mode=dark_mode,
            content=DEx_Column(
                spacing=14,
                controls=[
                    # Metrics
                    DEx_ResponsiveRow(
                        controls=[
                            DEx_Container(
                                col={"xs": 4},
                                content=DEx_Column(
                                    spacing=2,
                                    controls=[
                                        DEx_Text("OCUPADAS", size=10, color=TEXT_MUTED_DARK if dark_mode else TEXT_MUTED_LIGHT),
                                        self.lbl_occupied,
                                    ],
                                ),
                            ),
                            DEx_Container(
                                col={"xs": 4},
                                content=DEx_Column(
                                    spacing=2,
                                    controls=[
                                        DEx_Text("TOTAL MATRIZ", size=10, color=TEXT_MUTED_DARK if dark_mode else TEXT_MUTED_LIGHT),
                                        self.lbl_total_cells,
                                    ],
                                ),
                            ),
                            DEx_Container(
                                col={"xs": 4},
                                content=DEx_Column(
                                    spacing=2,
                                    controls=[
                                        DEx_Text("% OCUPACIÓN", size=10, color=TEXT_MUTED_DARK if dark_mode else TEXT_MUTED_LIGHT),
                                        self.lbl_sparsity,
                                    ],
                                ),
                            ),
                        ]
                    ),
                    ft.Divider(height=1, color=BORDER_DARK if dark_mode else BORDER_LIGHT),
                    # Direct query
                    DEx_Text("Consulta Puntual (get)", size=12, weight=ft.FontWeight.W_600),
                    DEx_Row(controls=[self.txt_get_row, self.txt_get_col]),
                    DEx_Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            DEx_FilledButton(
                                content="Consultar (get)",
                                bgcolor=ACCENT_COLOR,
                                color="#FFFFFF",
                                on_click=lambda e: self.on_get_cell(
                                    int(self.txt_get_row.value or 0),
                                    int(self.txt_get_col.value or 0),
                                ) if self.on_get_cell else None,
                            ),
                            self.lbl_cell_result,
                        ],
                    ),
                    ft.Divider(height=1, color=BORDER_DARK if dark_mode else BORDER_LIGHT),
                    # Highlighting
                    DEx_Text("Resaltado de Fila / Columna", size=12, weight=ft.FontWeight.W_600),
                    DEx_Row(controls=[self.txt_hl_row, self.txt_hl_col]),
                    DEx_Row(
                        controls=[
                            DEx_OutlinedButton(
                                content="Aplicar Resaltado",
                                on_click=lambda e: self._handle_highlight(),
                            ),
                            DEx_OutlinedButton(
                                content="Limpiar",
                                on_click=lambda e: self._clear_highlight(),
                            ),
                        ]
                    ),
                ],
            ),
        )

        card_grid = create_technical_card(
            title="Visor Paginado de la Matriz (20 × 20)",
            subtitle="Representación de celdas ocupadas con navegación de coordenadas.",
            col={"xs": 12, "md": 7},
            dark_mode=dark_mode,
            content=DEx_Column(
                spacing=12,
                controls=[
                    DEx_Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            self.lbl_page_info,
                            DEx_Row(
                                spacing=4,
                                controls=[
                                    DEx_OutlinedButton(
                                        content="← Filas",
                                        on_click=lambda e: self._prev_row_page(),
                                    ),
                                    DEx_OutlinedButton(
                                        content="Filas →",
                                        on_click=lambda e: self._next_row_page(),
                                    ),
                                    DEx_OutlinedButton(
                                        content="← Cols",
                                        on_click=lambda e: self._prev_col_page(),
                                    ),
                                    DEx_OutlinedButton(
                                        content="Cols →",
                                        on_click=lambda e: self._next_col_page(),
                                    ),
                                ],
                            ),
                        ],
                    ),
                    DEx_Container(
                        padding=12,
                        border=ft.Border.all(1, BORDER_DARK if dark_mode else BORDER_LIGHT),
                        border_radius=4,
                        content=self.grid_container,
                    ),
                ],
            ),
        )

        return DEx_ResponsiveRow(
            spacing=16,
            run_spacing=16,
            controls=[
                card_controls,
                card_grid,
            ],
        )

    def _handle_highlight(self):
        self.highlight_row = int(self.txt_hl_row.value) if self.txt_hl_row.value else None
        self.highlight_col = int(self.txt_hl_col.value) if self.txt_hl_col.value else None
        if self.on_highlight:
            self.on_highlight(self.highlight_row, self.highlight_col)

    def _clear_highlight(self):
        self.highlight_row = None
        self.highlight_col = None
        self.txt_hl_row.value = ""
        self.txt_hl_col.value = ""
        safe_update(self.txt_hl_row, self.txt_hl_col)
        if self.on_highlight:
            self.on_highlight(None, None)

    def _prev_row_page(self):
        if self.row_page > 0:
            self.row_page -= 1
            if self.on_page_change:
                self.on_page_change(self.row_page, self.col_page)

    def _next_row_page(self):
        self.row_page += 1
        if self.on_page_change:
            self.on_page_change(self.row_page, self.col_page)

    def _prev_col_page(self):
        if self.col_page > 0:
            self.col_page -= 1
            if self.on_page_change:
                self.on_page_change(self.row_page, self.col_page)

    def _next_col_page(self):
        self.col_page += 1
        if self.on_page_change:
            self.on_page_change(self.row_page, self.col_page)
