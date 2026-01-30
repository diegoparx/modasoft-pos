import flet as ft
import database
import urllib.parse
import datetime

class DashboardView(ft.Container):
    def __init__(self, page: ft.Page, on_action=None, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True)
        self.page_ref = page
        self.on_action = on_action # Callback to switch tabs
        self.brand_color = brand_color
        self.config = database.obtener_config_general()
        
        # UI Components to update
        self.kpi_ventas = None
        self.kpi_cobros = None
        self.kpi_gastos = None
        self.kpi_balance = None
        
        self.list_alertas = ft.Column(spacing=8)
        self.list_recientes = ft.Column(spacing=5)
        self.list_top_prod = ft.Column(spacing=5)
        
        self.setup_ui()
        self.cargar_datos()

    def setup_ui(self):
        # --- 1. ACCIONES RÁPIDAS (GRANDES Y ARRIBA) ---
        quick_actions = ft.Row([
            self.crear_tarjeta_accion_grande("Ventas", ft.Icons.SHOPPING_CART_CHECKOUT, ft.Colors.BLUE_600),
            self.crear_tarjeta_accion_grande("Cobros", ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED, ft.Colors.GREEN_600),
            self.crear_tarjeta_accion_grande("Gastos", ft.Icons.RECEIPT_LONG_ROUNDED, ft.Colors.RED_500),
            self.crear_tarjeta_accion_grande("Inventario", ft.Icons.INVENTORY_2_ROUNDED, ft.Colors.AMBER_700),
            self.crear_tarjeta_accion_grande("Etiquetas", ft.Icons.LABEL_IMPORTANT_ROUNDED, ft.Colors.INDIGO_600),
        ], spacing=15, alignment=ft.MainAxisAlignment.CENTER)

        # --- 2. KPIs FINANCIEROS (RESUMIDOS) ---
        self.kpi_ventas = self.crear_kpi_compacto("Ventas Hoy", "₲0", ft.Icons.TRENDING_UP, ft.Colors.CYAN_700)
        self.kpi_cobros = self.crear_kpi_compacto("Cobros Hoy", "₲0", ft.Icons.PAYMENTS, ft.Colors.GREEN_600)
        self.kpi_gastos = self.crear_kpi_compacto("Gastos Hoy", "₲0", ft.Icons.TRENDING_DOWN, ft.Colors.RED_600)
        self.kpi_balance = self.crear_kpi_compacto("Balance Real", "₲0", ft.Icons.MONETIZATION_ON, ft.Colors.BLUE_GREY_700)

        kpis_row = ft.Row([self.kpi_ventas, self.kpi_cobros, self.kpi_gastos, self.kpi_balance], spacing=15)

        # --- 3. CONTENIDO PRINCIPAL (3 COLUMNAS PARA LLENAR ESPACIO) ---
        
        # COL A: Alertas y Notificaciones
        panel_alertas = ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE, color=ft.Colors.ORANGE_800, size=20), ft.Text("Atención Crítica", weight="bold", size=16)]),
                ft.Divider(height=1),
                self.list_alertas
            ], spacing=10),
            bgcolor=ft.Colors.WHITE, padding=20, border_radius=15, expand=1,
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK))
        )

        # COL B: Actividad Reciente
        panel_reciente = ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.HISTORY, color=ft.Colors.BLUE_GREY_600, size=20), ft.Text("Actividad Reciente", weight="bold", size=16)]),
                ft.Divider(height=1),
                self.list_recientes
            ], spacing=10),
            bgcolor=ft.Colors.WHITE, padding=20, border_radius=15, expand=1,
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK))
        )

        # COL C: Productos Estrella
        panel_estrellas = ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.STAR, color=ft.Colors.AMBER_600, size=20), ft.Text("Favoritos", weight="bold", size=16)]),
                ft.Divider(height=1),
                self.list_top_prod
            ], spacing=10),
            bgcolor=ft.Colors.WHITE, padding=20, border_radius=15, expand=1,
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK))
        )


        self.main_content = ft.Column([
            quick_actions,
            ft.Container(height=5),
            kpis_row,
            ft.Container(height=5),
            ft.Row([panel_alertas, panel_reciente, panel_estrellas], spacing=15, expand=True)
        ], spacing=10, scroll=ft.ScrollMode.HIDDEN)

        self.padding = 0
        self.alignment = ft.alignment.top_center
        self.content = ft.Container(content=self.main_content, padding=ft.padding.only(top=2, left=20, right=20, bottom=10))

    def crear_tarjeta_accion_grande(self, texto, icono, color):
        # Usar el color para el fondo y blanco para el contenido
        return ft.Container(
            content=ft.Column([
                ft.Icon(icono, size=35, color=ft.Colors.WHITE),
                ft.Text(texto.upper(), weight="bold", color=ft.Colors.WHITE, size=13)
            ], alignment="center", horizontal_alignment="center", spacing=8),
            bgcolor=color,
            expand=True,
            height=110,
            border_radius=18,
            ink=True,
            on_click=lambda _: self.on_action(texto),
            shadow=ft.BoxShadow(
                blur_radius=15, 
                color=ft.Colors.with_opacity(0.2, color),
                spread_radius=1
            ),
            animate=ft.Animation(300, "ease_out")
        )

    def crear_kpi_compacto(self, titulo, valor, icono, color):
        return ft.Container(
            content=ft.Row([
                ft.Container(
                    content=ft.Icon(icono, color=color, size=24),
                    padding=12, 
                    bgcolor=ft.Colors.with_opacity(0.08, color), 
                    border_radius=15
                ),
                ft.Column([
                    ft.Text(titulo, size=12, color=ft.Colors.BLUE_GREY_400, weight="w600"),
                    ft.Text(valor, size=22, weight="bold", color=ft.Colors.BLUE_GREY_900)
                ], spacing=-2, expand=True)
            ], spacing=15, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            bgcolor=ft.Colors.WHITE, 
            padding=18, 
            border_radius=15, 
            expand=True,
            border=ft.border.only(left=ft.BorderSide(4, color)),
            shadow=ft.BoxShadow(
                blur_radius=12, 
                color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
                offset=ft.Offset(0, 4)
            )
        )

    def cargar_datos(self):
        try:
            # 1. Obtener Datos
            res = database.obtener_resumen_dashboard()
            cobros_hoy = database.obtener_cobros_hoy()
            gastos_hoy = database.obtener_total_gastos(datetime.datetime.now().strftime("%Y-%m-%d"), datetime.datetime.now().strftime("%Y-%m-%d"))
            balance = res['ventas_monto'] + cobros_hoy - gastos_hoy
            
            # 2. Actualizar KPIs
            self.kpi_ventas.content.controls[1].controls[1].value = f"₲{int(res['ventas_monto']):,}".replace(',', '.')
            self.kpi_cobros.content.controls[1].controls[1].value = f"₲{int(cobros_hoy):,}".replace(',', '.')
            self.kpi_gastos.content.controls[1].controls[1].value = f"₲{int(gastos_hoy):,}".replace(',', '.')
            self.kpi_balance.content.controls[1].controls[1].value = f"₲{int(balance):,}".replace(',', '.')
            
            # 3. Alertas
            self.list_alertas.controls.clear()
            if not res['caja_activa']:
                self.list_alertas.controls.append(self.crear_item_alerta("CAJA CERRADA", "Abrir para operar", ft.Icons.LOCK_PERSON_ROUNDED, ft.Colors.RED_600, "Caja"))
            
            mora = database.obtener_clientes_en_mora()
            if mora:
                self.list_alertas.controls.append(self.crear_item_alerta(f"{len(mora)} Morosos", "Gestionar cobro", ft.Icons.ERROR_OUTLINE, ft.Colors.RED_400, "Cobros"))
            
            cumples = database.obtener_clientes_cumpleanos()
            for c in cumples:
                self.list_alertas.controls.append(self.crear_item_cumple(c))

            # Stock
            conn = database.conectar(); cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM productos WHERE stock < 5 AND stock > 0")
            low = cursor.fetchone()[0]; conn.close()
            if low > 0:
                self.list_alertas.controls.append(self.crear_item_alerta(f"{low} Stock Bajo", "Reponer pronto", ft.Icons.INVENTORY_2_OUTLINED, ft.Colors.AMBER_800, "Inventario"))

            # 4. Recientes
            self.list_recientes.controls.clear()
            ultimas = database.obtener_ultimas_ventas(6)
            for v in ultimas:
                self.list_recientes.controls.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Column([
                                ft.Text(v[2] or "C. Ocasional", size=13, weight="bold"),
                                ft.Text(f"Tick #{v[0]} - {v[4]}", size=11, color=ft.Colors.GREY_600),
                            ], expand=True, spacing=0),
                            ft.Text(f"₲{int(v[3]):,}".replace(',', '.'), size=13, weight="bold", color=ft.Colors.CYAN_800)
                        ]),
                        padding=ft.padding.symmetric(vertical=5)
                    )
                )

            # 5. Top
            self.list_top_prod.controls.clear()
            tops = database.obtener_top_productos_mes()
            for t in tops:
                self.list_top_prod.controls.append(
                    ft.Row([
                        ft.Icon(ft.Icons.LABEL_OUTLINE, size=16, color=ft.Colors.CYAN_300),
                        ft.Text(t[0], size=12, weight="w500", expand=True),
                        ft.Container(content=ft.Text(f"{t[1]}", size=10, color="white", weight="bold"), bgcolor=ft.Colors.CYAN_800, padding=ft.padding.symmetric(horizontal=8, vertical=2), border_radius=10)
                    ])
                )
        except Exception as e:
            print(f"Error cargando dashboard: {e}")

        if self.page: self.update()

    def crear_item_alerta(self, titulo, sub, icono, color, tab):
        return ft.Container(
            content=ft.Row([
                ft.Icon(icono, color=color, size=24),
                ft.Column([
                    ft.Text(titulo, size=13, weight="bold"),
                    ft.Text(sub, size=11, color=ft.Colors.GREY_600)
                ], spacing=-3, expand=True),
                ft.IconButton(ft.Icons.CHEVRON_RIGHT, icon_size=16, on_click=lambda _: self.on_action(tab))
            ]),
            padding=10, border_radius=12, bgcolor=ft.Colors.GREY_50
        )

    def crear_item_cumple(self, cli):
        wa_url = f"https://wa.me/595{cli[3].replace('-', '').replace(' ', '')}?text=¡Feliz Cumpleaños {cli[1]}! 🎉"
        return ft.Container(
            content=ft.Row([
                ft.Icon(ft.Icons.CAKE, color=ft.Colors.PINK_400, size=24),
                ft.Column([
                    ft.Text(f"CUMPLE: {cli[1]}", size=13, weight="bold"),
                    ft.Text("Felicitar por WS", size=11, color=ft.Colors.GREY_600)
                ], spacing=-3, expand=True),
                ft.IconButton(ft.Icons.CHAT_ROUNDED, icon_color=ft.Colors.GREEN_600, icon_size=18, on_click=lambda _: self.page.launch_url(wa_url))
            ]),
            padding=10, border_radius=12, bgcolor=ft.Colors.PINK_50
        )
