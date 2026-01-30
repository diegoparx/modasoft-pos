import flet as ft
import database
import datetime

class ReportesView(ft.Container):
    def __init__(self, page: ft.Page, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True)
        self.page_ref = page
        self.brand_color = brand_color
        
        # --- FILTROS ---
        self.combo_filtro = ft.Dropdown(
            options=[
                ft.dropdown.Option("Hoy"),
                ft.dropdown.Option("Ayer"),
                ft.dropdown.Option("Esta Semana"),
                ft.dropdown.Option("Este Mes"),
                ft.dropdown.Option("Todo el Año"),
            ],
            value="Este Mes",
            on_change=self.cambiar_filtro,
            width=200,
            label="Rango de Tiempo",
            border_radius=10,
            content_padding=10,
            bgcolor=ft.Colors.WHITE
        )
        
        self.txt_fechas = ft.Text("", size=16, color=ft.Colors.BLUE_GREY_700, weight=ft.FontWeight.W_500)
        
        # --- KPI CARDS (Instancias privadas para actualización) ---
        self.card_total_ventas = self.crear_kpi("Total Ventas", "₲0", ft.Icons.MONETIZATION_ON, ft.Colors.GREEN_700, ft.Colors.GREEN_50)
        self.card_transacciones = self.crear_kpi("Transacciones", "0", ft.Icons.RECEIPT_LONG, ft.Colors.BLUE_700, ft.Colors.BLUE_50)
        self.card_balance = self.crear_kpi("Balance Neto", "₲0", ft.Icons.ACCOUNT_BALANCE_WALLET, ft.Colors.TEAL_700, ft.Colors.TEAL_50)
        self.card_gastos = self.crear_kpi("Total Gastos", "₲0", ft.Icons.REMOVE_CIRCLE, ft.Colors.RED_700, ft.Colors.RED_50)
        
        # Métodos Específicos
        self.card_contado = self.crear_kpi("Contado", "₲0", ft.Icons.MONEY, ft.Colors.CYAN_700, ft.Colors.CYAN_50)
        self.card_credito = self.crear_kpi("Crédito", "₲0", ft.Icons.CREDIT_SCORE, ft.Colors.ORANGE_700, ft.Colors.ORANGE_50)
        self.card_transf = self.crear_kpi("Transferencia", "₲0", ft.Icons.ACCOUNT_BALANCE, ft.Colors.INDIGO_700, ft.Colors.INDIGO_50)
        self.card_qr = self.crear_kpi("QR / Otros", "₲0", ft.Icons.QR_CODE_2, ft.Colors.PINK_700, ft.Colors.PINK_50)
        
        # --- GRAFICOS ---
        self.chart_pie = ft.PieChart(
            sections=[],
            sections_space=0,
            center_space_radius=40,
            expand=True,
        )
        
        self.chart_bar = ft.BarChart(
            bar_groups=[],
            border=ft.border.all(1, ft.Colors.TRANSPARENT),
            left_axis=ft.ChartAxis(labels_size=50, title=ft.Text("Monto", size=12, weight="bold"), title_size=30),
            bottom_axis=ft.ChartAxis(labels_size=25, title=ft.Text("Día", size=12, weight="bold"), title_size=30),
            horizontal_grid_lines=ft.ChartGridLines(color=ft.Colors.GREY_200, width=1, dash_pattern=[3, 3]),
            tooltip_bgcolor=ft.Colors.with_opacity(0.9, ft.Colors.BLUE_GREY_900),
            max_y=1000,
            interactive=True,
            expand=True
        )

        # --- TABLA DETALLE ---
        self.tabla_detalle = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID", weight="bold")),
                ft.DataColumn(ft.Text("Fecha", weight="bold")),
                ft.DataColumn(ft.Text("Cliente", weight="bold")),
                ft.DataColumn(ft.Text("Método", weight="bold")),
                ft.DataColumn(ft.Text("Total", weight="bold")),
            ],
            rows=[],
            heading_row_color=ft.Colors.BLUE_GREY_50,
            column_spacing=40,
            border_radius=10,
        )


        # --- CONSTRUCCIÓN DE LA VISTA (SCROLLABLE) ---
        self.content = ft.Column([
            ft.Row([ft.Container(expand=True), self.combo_filtro], alignment="end"),
            self.txt_fechas,
            ft.Container(height=10),
            
            # 2. Key Metrics Row
            ft.Text("Métricas Principales", size=18, weight="bold", color=ft.Colors.BLUE_GREY_800),
            ft.Row([
                self.card_total_ventas,
                self.card_gastos,
                self.card_balance,
                self.card_transacciones,
            ], spacing=15),
            
            # 3. Breakdown Row
            ft.Text("Desglose por Método de Pago", size=18, weight="bold", color=ft.Colors.BLUE_GREY_800),
            ft.Row([
                self.card_contado,
                self.card_credito,
                self.card_transf,
                self.card_qr,
            ], spacing=15),
            
            ft.Divider(height=40, color=ft.Colors.TRANSPARENT),
            
            # 4. Charts Section
            ft.Row([
                # Pie Chart Card
                ft.Container(
                    content=ft.Column([
                        ft.Text("Distribución de Pagos", size=20, weight="bold", color=ft.Colors.BLUE_GREY_800),
                        ft.Divider(),
                        ft.Container(content=self.chart_pie, expand=True, padding=20),
                    ], alignment=ft.MainAxisAlignment.START),
                    bgcolor=ft.Colors.WHITE, padding=25, border_radius=20, expand=1, height=450,
                    shadow=ft.BoxShadow(blur_radius=15, color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK))
                ),
                # Bar Chart Card
                ft.Container(
                    content=ft.Column([
                        ft.Text("Tendencia de Ventas Diarias", size=20, weight="bold", color=ft.Colors.BLUE_GREY_800),
                        ft.Divider(),
                        ft.Container(content=self.chart_bar, expand=True, padding=ft.padding.only(top=20, right=20, left=10)),
                    ], alignment=ft.MainAxisAlignment.START),
                    bgcolor=ft.Colors.WHITE, padding=25, border_radius=20, expand=2, height=450,
                    shadow=ft.BoxShadow(blur_radius=15, color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK))
                ),
            ], spacing=20),
            
            ft.Divider(height=40, color=ft.Colors.TRANSPARENT),
            
            # 5. Transaction Details Section
            ft.Text("Detalle de Últimas Transacciones", size=20, weight="bold", color=ft.Colors.BLUE_GREY_800),
            ft.Container(
                content=ft.Column([
                    ft.Container(
                        content=ft.Column([self.tabla_detalle], scroll=ft.ScrollMode.HIDDEN),
                        # No expand here to let it grow or scroll inside the main column
                    )
                ]),
                bgcolor=ft.Colors.WHITE, border_radius=20, padding=20,
                shadow=ft.BoxShadow(blur_radius=15, color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK))
            ),
            
            # Additional Spacer for scrolling
            ft.Container(height=50)
            
        ], spacing=25, scroll=ft.ScrollMode.ALWAYS, expand=True)
        
        # Initial data load
        self.cargar_datos("Este Mes")

    def crear_kpi(self, titulo, valor, icono, color_texto, color_fondo):
        return ft.Container(
            content=ft.Row([
                ft.Container(
                    content=ft.Icon(icono, color=color_texto, size=32),
                    padding=15, bgcolor=ft.Colors.WHITE, border_radius=15,
                    shadow=ft.BoxShadow(blur_radius=5, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK))
                ),
                ft.Column([
                    ft.Text(titulo, size=13, color=ft.Colors.BLUE_GREY_500, weight=ft.FontWeight.W_500),
                    ft.Text(valor, size=24, weight="bold", color=color_texto)
                ], spacing=2)
            ], alignment=ft.MainAxisAlignment.START),
            bgcolor=color_fondo, padding=20, border_radius=20, expand=True,
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK))
        )

    def cambiar_filtro(self, e):
        self.cargar_datos(self.combo_filtro.value)

    def calcular_fechas(self, opcion):
        hoy = datetime.date.today()
        if opcion == "Hoy":
            return hoy, hoy
        elif opcion == "Ayer":
            ayer = hoy - datetime.timedelta(days=1)
            return ayer, ayer
        elif opcion == "Esta Semana":
            inicio = hoy - datetime.timedelta(days=hoy.weekday())
            return inicio, hoy
        elif opcion == "Este Mes":
            inicio = hoy.replace(day=1)
            return inicio, hoy
        elif opcion == "Todo el Año":
            inicio = hoy.replace(month=1, day=1)
            return inicio, hoy
        return hoy, hoy

    def cargar_datos(self, filtro):
        f_inicio, f_fin = self.calcular_fechas(filtro)
        self.txt_fechas.value = f"{f_inicio.strftime('%d/%m/%Y')} al {f_fin.strftime('%d/%m/%Y')}"
        
        s_inicio = f_inicio.strftime("%Y-%m-%d")
        s_fin = f_fin.strftime("%Y-%m-%d")
        
        # --- DATOS DE BASE DE DATOS ---
        resumen = database.obtener_resumen_metodos_pago(s_inicio, s_fin)
        total_ventas = sum(r['total'] for r in resumen) or 0
        total_trans = sum(r['cantidad'] for r in resumen) or 0
        total_gastos = database.obtener_total_gastos(s_inicio, s_fin) or 0
        balance = total_ventas - total_gastos
        
        # Actualización de Cards
        self.card_total_ventas.content.controls[1].controls[1].value = self.formatear_guarani(total_ventas)
        self.card_transacciones.content.controls[1].controls[1].value = str(total_trans)
        self.card_gastos.content.controls[1].controls[1].value = self.formatear_guarani(total_gastos)
        self.card_balance.content.controls[1].controls[1].value = self.formatear_guarani(balance)
        self.card_balance.content.controls[1].controls[1].color = ft.Colors.TEAL_700 if balance >= 0 else ft.Colors.RED_700
        
        # Desglose Metodos
        mapa = {r['metodo']: r['total'] for r in resumen}
        self.card_contado.content.controls[1].controls[1].value = self.formatear_guarani(mapa.get("Contado", 0))
        self.card_credito.content.controls[1].controls[1].value = self.formatear_guarani(mapa.get("Crédito", 0))
        self.card_transf.content.controls[1].controls[1].value = self.formatear_guarani(mapa.get("Transferencia", 0))
        
        otros = mapa.get("QR", 0) + mapa.get("Tarjeta", 0) + mapa.get("Otro", 0)
        self.card_qr.content.controls[1].controls[1].value = self.formatear_guarani(otros)

        # --- PIE CHART ---
        self.chart_pie.sections = []
        colores = [ft.Colors.CYAN_400, ft.Colors.ORANGE_400, ft.Colors.INDIGO_400, ft.Colors.PINK_400, ft.Colors.AMBER_400]
        if total_ventas > 0:
            for i, r in enumerate(resumen):
                porcentaje = (r['total'] / total_ventas) * 100
                self.chart_pie.sections.append(
                    ft.PieChartSection(
                        r['total'],
                        title=f"{r['metodo']}\n{porcentaje:.0f}%",
                        title_style=ft.TextStyle(size=11, weight="bold", color="white"),
                        color=colores[i % len(colores)],
                        radius=50
                    )
                )

        # --- BAR CHART ---
        ventas_diarias = database.obtener_ventas_diarias(s_inicio, s_fin)
        self.chart_bar.bar_groups = []
        max_y = 0
        
        for i, v in enumerate(ventas_diarias):
            if v['total'] > max_y: max_y = v['total']
            self.chart_bar.bar_groups.append(
                ft.BarChartGroup(
                    x=i,
                    bar_rods=[
                        ft.BarChartRod(
                            from_y=0, to_y=v['total'], width=22, color=ft.Colors.CYAN_700,
                            tooltip=f"{v['fecha']}: {self.formatear_guarani(v['total'])}",
                            border_radius=ft.border_radius.vertical(top=8)
                        )
                    ]
                )
            )
        
        if max_y == 0: max_y = 1000
        self.chart_bar.max_y = max_y * 1.2
        
        # Eje Y Limpio
        self.chart_bar.left_axis.labels = [
            ft.ChartAxisLabel(value=0, label=ft.Text("0", size=11)),
            ft.ChartAxisLabel(value=self.chart_bar.max_y/2, label=ft.Text(self.formato_corto(self.chart_bar.max_y/2), size=11)),
            ft.ChartAxisLabel(value=self.chart_bar.max_y, label=ft.Text(self.formato_corto(self.chart_bar.max_y), size=11)),
        ]
        
        # Eje X - Saltos Inteligentes
        interval = 1 if len(ventas_diarias) < 12 else (3 if len(ventas_diarias) < 22 else 5)
        self.chart_bar.bottom_axis.labels = [
            ft.ChartAxisLabel(value=idx, label=ft.Text(v['fecha'][8:10], size=11))
            for idx, v in enumerate(ventas_diarias) if idx % interval == 0
        ]

        # --- TABLA DETALLE ---
        detalles = database.obtener_ventas_detalle_reporte(s_inicio, s_fin)
        self.tabla_detalle.rows = []
        for d in detalles:
            self.tabla_detalle.rows.append(
                ft.DataRow([
                    ft.DataCell(ft.Text(str(d['id']))),
                    ft.DataCell(ft.Text(d['fecha'])),
                    ft.DataCell(ft.Text(d['cliente'] or "Consumidor Final")),
                    ft.DataCell(ft.Text(d['metodo_pago'])),
                    ft.DataCell(ft.Text(self.formatear_guarani(d['total']), weight="bold", color=ft.Colors.BLACK)),
                ])
            )

        # Actualización UI
        if self.page:
            self.update()

    def formatear_guarani(self, valor):
        return f"₲{int(valor):,}".replace(',', '.')

    def formato_corto(self, val):
        if val >= 1000000: return f"{val/1000000:.1f}M"
        if val >= 1000: return f"{val/1000:.0f}K"
        return str(int(val))
