import flet as ft
import database
import datetime
from style_system import StyleSystem

class BIView(ft.Container):
    def __init__(self, page: ft.Page, brand_color=StyleSystem.PRIMARY):
        super().__init__(expand=True)
        self.page_ref = page
        self.brand_color = brand_color
        
        # --- DATOS ---
        self.stats_inventario = database.obtener_estadisticas_inventario()
        self.datos_categorias = database.obtener_resumen_categorias_bi()
        
        # --- UI COMPONENTS ---
        self.init_ui()

    def init_ui(self):
        # 1. KPI CARDS SUPERIORES
        kpi_row = ft.Row([
            self.crear_kpi_bi("INVERSIÓN TOTAL", f"₲{int(self.stats_inventario['valor']):,}", ft.Icons.INVENTORY, ft.Colors.BLUE_800),
            self.crear_kpi_bi("VENTA POTENCIAL", f"₲{int(self.stats_inventario['venta']):,}", ft.Icons.ACCOUNT_BALANCE, ft.Colors.GREEN_800),
            self.crear_kpi_bi("GANANCIA PROYECTADA", f"₲{int(self.stats_inventario['ganancia']):,}", ft.Icons.TRENDING_UP, ft.Colors.TEAL_800),
            self.crear_kpi_bi("ROI ESTIMADO", f"{self.calcular_roi()}%", ft.Icons.PIE_CHART, ft.Colors.PURPLE_800),
        ], spacing=20)

        # 2. GRAFICO DE CATEGORIAS (BAR CHART)
        chart_categorias = self.crear_grafico_categorias()

        # 3. LISTAS INTELIGENTES (TABS)
        tabs_bi = ft.Tabs(
            selected_index=0,
            animation_duration=300,
            tabs=[
                ft.Tab(text="Top Rentabilidad (Mayor Margen)", icon=ft.Icons.STAR),
                ft.Tab(text="Radar de Rotación (Baja)", icon=ft.Icons.RADAR),
                ft.Tab(text="Productos Críticos (Sin Stock)", icon=ft.Icons.WARNING_AMBER),
            ],
            expand=True,
            on_change=self.cambiar_tab_listas
        )
        
        self.lista_contenido = ft.ListView(expand=True, spacing=10, padding=10)
        self.cargar_lista_inteligente('rentable')

        # CONSTRUCCIÓN FINAL
        self.content = ft.Column([
            ft.Text("Business Intelligence & Estrategia", size=28, weight="bold", color=ft.Colors.BLUE_GREY_900),
            ft.Text("Análisis en tiempo real de la salud operativa de tu negocio.", size=14, color=ft.Colors.BLUE_GREY_400),
            ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
            
            kpi_row,
            
            ft.Divider(height=30, color=ft.Colors.TRANSPARENT),
            
            ft.Row([
                # Gráfico
                ft.Container(
                    content=ft.Column([
                        ft.Text("Valorización de Stock por Categoría", size=18, weight="bold"),
                        ft.Container(content=chart_categorias, height=350, padding=20)
                    ]),
                    bgcolor=ft.Colors.WHITE, padding=20, border_radius=15, expand=2, shadow=StyleSystem.SHADOW_BASIC
                ),
                # Listas
                ft.Container(
                    content=ft.Column([
                        tabs_bi,
                        self.lista_contenido
                    ]),
                    bgcolor=ft.Colors.WHITE, padding=20, border_radius=15, expand=3, height=500, shadow=StyleSystem.SHADOW_BASIC
                )
            ], spacing=20, vertical_alignment=ft.CrossAxisAlignment.START),
            
            ft.Container(height=20)
        ], scroll=ft.ScrollMode.ALWAYS, spacing=10)

    def crear_kpi_bi(self, titulo, valor, icono, color):
        return ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(icono, color=color, size=24),
                    ft.Text(titulo, size=12, weight="bold", color=ft.Colors.BLUE_GREY_400),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Text(valor.replace(',', '.'), size=22, weight="bold", color=color),
            ], spacing=5),
            bgcolor=ft.Colors.WHITE,
            padding=20,
            border_radius=15,
            expand=True,
            border=ft.border.only(left=ft.border.BorderSide(5, color)),
            shadow=StyleSystem.SHADOW_BASIC
        )

    def calcular_roi(self):
        inversion = self.stats_inventario['valor']
        ganancia = self.stats_inventario['ganancia']
        if inversion == 0: return 0
        return round((ganancia / inversion) * 100, 1)

    def crear_grafico_categorias(self):
        if not self.datos_categorias:
            return ft.Center(content=ft.Text("No hay datos de categorías"))

        groups = []
        max_val = 0
        for i, row in enumerate(self.datos_categorias[:8]):
            # row: (cat, piezas, inversion, venta, ganancia)
            val = row[2] # Usamos Inversion para el grafico
            if val > max_val: max_val = val
            groups.append(
                ft.BarChartGroup(
                    x=i,
                    bar_rods=[
                        ft.BarChartRod(
                            from_y=0, to_y=val, width=30, color=StyleSystem.PRIMARY,
                            tooltip=f"{row[0]}: ₲{int(val):,}".replace(',', '.'),
                            border_radius=ft.border_radius.vertical(top=10)
                        )
                    ]
                )
            )

        if max_y := max_val * 1.2:
            pass
        else:
            max_y = 1000

        return ft.BarChart(
            bar_groups=groups,
            border=ft.border.all(1, ft.Colors.TRANSPARENT),
            left_axis=ft.ChartAxis(labels_size=50),
            bottom_axis=ft.ChartAxis(
                labels=[ft.ChartAxisLabel(value=i, label=ft.Text(row[0][:5], size=10)) for i, row in enumerate(self.datos_categorias[:8])],
                labels_size=30
            ),
            max_y=max_y,
            expand=True
        )

    def cargar_lista_inteligente(self, modo):
        prods = database.obtener_productos_inteligencia(modo)
        self.lista_contenido.controls.clear()
        
        if not prods:
            self.lista_contenido.controls.append(ft.Text("No se encontraron registros.", italic=True))
        else:
            for p in prods:
                # p: id, nombre, talla, cat, costo, p_min, p_may, p_cred, stock, ...
                margen = p[5] - p[4]
                roi_p = round((margen / p[4]) * 100, 1) if p[4] > 0 else 0
                
                info_extra = ""
                badge_color = ft.Colors.GREY_400
                if modo == 'rentable':
                    info_extra = f"Margen: ₲{int(margen):,} ({roi_p}%)"
                    badge_color = ft.Colors.AMBER_700
                elif modo == 'baja':
                    info_extra = "Sin ventas registradas."
                    badge_color = ft.Colors.BLUE_GREY_400
                elif modo == 'critico':
                    info_extra = f"Stock crítico: {p[8]} un."
                    badge_color = ft.Colors.RED_700

                self.lista_contenido.controls.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Container(
                                content=ft.Text(str(p[0])), width=40, height=40, border_radius=20, 
                                bgcolor=ft.Colors.BLUE_50, alignment=ft.alignment.center
                            ),
                            ft.Column([
                                ft.Text(p[1], weight="bold", size=14),
                                ft.Text(info_extra, size=12, color=ft.Colors.BLUE_GREY_400),
                            ], expand=True, spacing=0),
                            ft.Container(
                                content=ft.Text(f"₲{int(p[5]):,}".replace(',', '.'), weight="bold"),
                                padding=ft.padding.symmetric(horizontal=10, vertical=5),
                                bgcolor=ft.Colors.GREEN_50, border_radius=8
                            )
                        ]),
                        padding=10, border_radius=10, border=ft.border.all(1, ft.Colors.GREY_200)
                    )
                )
        if self.page_ref:
            try:
                self.update()
            except:
                pass

    def cambiar_tab_listas(self, e):
        idx = e.control.selected_index
        modos = ['rentable', 'baja', 'critico']
        self.cargar_lista_inteligente(modos[idx])
