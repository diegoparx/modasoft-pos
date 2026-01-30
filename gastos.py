import flet as ft
import database

class GastosView(ft.Row):
    def __init__(self, page: ft.Page, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True)
        self.page_ref = page
        self.brand_color = brand_color
        
        
        # --- Estilo común para campos ---
        self.field_style = {
            "border_radius": 8,
            "height": 45,
            "text_size": 13,
            "content_padding": 8,
            "border_color": ft.Colors.CYAN_700,
        }
        
        # --- IZQUIERDA: FORMULARIO DE GASTOS ---
        self.grid_gastos = ft.GridView(
            runs_count=2,
            max_extent=150,
            child_aspect_ratio=1.2, # Un poco más rectangular para el texto
            spacing=10,
            run_spacing=10,
            expand=True
        )
        
        # Definir accesos directos
        accesos = [
            ("Alquiler", ft.Icons.HOME_WORK, ft.Colors.CYAN_800),
            ("Luz (ANDE)", ft.Icons.BOLT, ft.Colors.AMBER_700),
            ("Agua (ESSAP)", ft.Icons.WATER_DROP, ft.Colors.BLUE_400),
            ("Internet/WIFI", ft.Icons.WIFI, ft.Colors.INDIGO_400),
            ("Sueldos", ft.Icons.PEOPLE, ft.Colors.GREEN_600),
            ("Proveedores", ft.Icons.LOCAL_SHIPPING, ft.Colors.ORANGE_800),
            ("Insumos", ft.Icons.CLEANING_SERVICES, ft.Colors.PURPLE_400),
            ("Otros", ft.Icons.MORE_HORIZ, ft.Colors.GREY_600),
        ]
        
        for titulo, icono, color in accesos:
            self.grid_gastos.controls.append(
                self.crear_tarjeta_gasto(titulo, icono, color)
            )

        container_izquierda = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.REMOVE_CIRCLE_ROUNDED, color=ft.Colors.CYAN_800, size=22),
                    ft.Text("Registro de Gasto", size=16, weight="bold", color=ft.Colors.CYAN_900)
                ], alignment=ft.MainAxisAlignment.CENTER),
                
                ft.Divider(height=5, color=ft.Colors.TRANSPARENT),
                ft.Text("Categorías Rápidas", size=12, weight="bold", color=ft.Colors.CYAN_900),
                ft.Container(content=self.grid_gastos, expand=True),
                
                ft.Divider(height=10, color=ft.Colors.CYAN_100),
                ft.Text("Nota Informativa", size=11, italic=True, color=ft.Colors.GREY_600),
                ft.Text("Los gastos registrados se restan automáticamente del efectivo disponible en el arqueo de caja actual.", size=11, color=ft.Colors.GREY_500),
            ], spacing=8),
            width=480, # Estandarizado
            padding=20,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            border=ft.border.all(1, ft.Colors.CYAN_100),
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK))
        )

        # --- DERECHA: TABLA DE GASTOS ---
        self.tabla_gastos = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID", weight="bold")),
                ft.DataColumn(ft.Text("Fecha", weight="bold")),
                ft.DataColumn(ft.Text("Categoría", weight="bold")),
                ft.DataColumn(ft.Text("Descripción", weight="bold")),
                ft.DataColumn(ft.Text("Monto", weight="bold")),
            ],
            rows=[],
            heading_row_color=ft.Colors.CYAN_100,
            column_spacing=20
        )

        container_derecha = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.HISTORY_ROUNDED, color=ft.Colors.CYAN_800, size=22),
                    ft.Text("Movimientos de Caja Salientes", size=16, weight="bold", color=ft.Colors.CYAN_900)
                ], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(height=5),
                ft.Container(
                    content=ft.Column([self.tabla_gastos], scroll=ft.ScrollMode.ALWAYS),
                    expand=True
                )
            ], spacing=8),
            expand=True,
            padding=20,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            border=ft.border.all(1, ft.Colors.GREY_200),
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK))
        )

        self.controls = [
            ft.Container(
                content=ft.Column([
                    ft.Row([container_izquierda, container_derecha], spacing=15, vertical_alignment=ft.CrossAxisAlignment.START, expand=True)
                ]),
                padding=15, expand=True
            )
        ]
        self.padding = 0
        
        # Helper para el dialogo
        self.txt_monto = ft.TextField(label="Monto Retirado (₲)", **self.field_style, prefix_text="₲ ")
        self.txt_desc = ft.TextField(label="Motivo / Descripción", **self.field_style)
        self.categoria_actual = ""

        self.cargar_gastos()

    def crear_tarjeta_gasto(self, titulo, icono, color):
        return ft.Container(
            content=ft.Column([
                ft.Icon(icono, size=30, color=ft.Colors.WHITE),
                ft.Text(titulo, size=11, weight="bold", color=ft.Colors.WHITE, text_align="center")
            ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=5),
            bgcolor=color,
            border_radius=10,
            padding=5,
            ink=True,
            on_click=lambda e: self.abrir_dialogo(titulo),
            shadow=ft.BoxShadow(blur_radius=5, color=ft.Colors.with_opacity(0.2, color))
        )

    def abrir_dialogo(self, categoria):
        self.categoria_actual = categoria
        self.txt_monto.value = ""
        self.txt_desc.value = ""
        
        self.dialogo = ft.AlertDialog(
            title=ft.Row([ft.Icon(ft.Icons.PAYMENT, color=ft.Colors.RED_600), ft.Text(f"Registrar Gasto: {categoria}")]),
            content=ft.Column([
                ft.Text(f"Estas registrando una salida de dinero en concepto de {categoria}.", size=12),
                self.txt_monto,
                self.txt_desc
            ], height=160, tight=True, spacing=15),
            actions=[
                ft.TextButton("CANCELAR", on_click=self.cerrar_dialogo),
                ft.ElevatedButton("CONFIRMAR GASTO", on_click=self.guardar_gasto, bgcolor=ft.Colors.RED_600, color="white")
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )
        
        self.page_ref.overlay.append(self.dialogo)
        self.dialogo.open = True
        self.page_ref.update()

    def cerrar_dialogo(self, e):
        self.dialogo.open = False
        self.page_ref.update()

    def guardar_gasto(self, e):
        try:
            monto_str = self.txt_monto.value.replace('.', '').replace(',', '')
            monto = float(monto_str)
            if monto <= 0: raise ValueError
            
            database.registrar_gasto(self.categoria_actual, monto, self.txt_desc.value)
            
            self.cerrar_dialogo(None)
            self.cargar_gastos()
            
            self.page_ref.snack_bar = ft.SnackBar(ft.Text("✅ Gasto registrado correctamente"), bgcolor=ft.Colors.GREEN_700)
            self.page_ref.snack_bar.open = True
            self.page_ref.update()
            
        except:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text("⚠️ Por favor ingresa un monto válido"), bgcolor=ft.Colors.RED_700)
            self.page_ref.snack_bar.open = True
            self.page_ref.update()

    def cargar_gastos(self):
        gastos = database.obtener_gastos()
        self.tabla_gastos.rows.clear()
        
        for g in gastos:
            # g: id, fecha, categoria, monto, descripcion
            self.tabla_gastos.rows.append(
                ft.DataRow([
                    ft.DataCell(ft.Text(str(g[0]))),
                    ft.DataCell(ft.Text(g[1])), # Fecha
                    ft.DataCell(ft.Container(
                        content=ft.Text(g[2], size=10, weight="bold", color="white"),
                        bgcolor=ft.Colors.CYAN_800, padding=ft.padding.symmetric(horizontal=8, vertical=4), border_radius=5
                    )),
                    ft.DataCell(ft.Text(g[4] or "-")), # Desc
                    ft.DataCell(ft.Text(f"₲{int(g[3]):,}".replace(',', '.'), color=ft.Colors.RED_700, weight="bold")),
                ])
            )
        
        if self.page: 
            self.tabla_gastos.update()
