import flet as ft
import database
import urllib.parse
import datetime

class EtiquetasView(ft.Container):
    def __init__(self, page: ft.Page, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True)
        self.page_ref = page
        self.brand_color = brand_color
        self.config = database.obtener_config_general()
        self.producto_seleccionado = None
        
        # Componentes UI
        self.txt_buscar = ft.TextField(
            hint_text="Buscar producto por nombre o código...",
            prefix_icon=ft.Icons.SEARCH,
            on_change=self.buscar_productos,
            border_radius=25,
            bgcolor=ft.Colors.WHITE
        )
        
        self.lista_resultados = ft.ListView(expand=True, spacing=10, height=300)
        self.preview_container = ft.Container(
            content=ft.Text("Seleccione un producto para previsualizar", color=ft.Colors.GREY_400, italic=True),
            alignment=ft.alignment.center,
            expand=True,
            border=ft.border.all(1, ft.Colors.GREY_200),
            border_radius=15,
            bgcolor=ft.Colors.WHITE
        )
        
        self.txt_cantidad = ft.TextField(
            label="Cantidad de etiquetas",
            value="1",
            width=150,
            text_align="center",
            input_filter=ft.InputFilter(allow=True, regex_string=r"[0-9]")
        )
        
        self.setup_ui()

    def setup_ui(self):
        # Panel Izquierdo: Buscador
        col_busqueda = ft.Column([
            ft.Text("Buscador de Productos", size=20, weight="bold", color=ft.Colors.CYAN_900),
            self.txt_buscar,
            ft.Container(
                content=self.lista_resultados,
                padding=ft.padding.only(top=0, left=10, right=10, bottom=10),
                border=ft.border.all(1, ft.Colors.CYAN_50),
                border_radius=15,
                bgcolor=ft.Colors.WHITE,
                expand=True
            )
        ], expand=True, spacing=15)

        # Panel Derecho: Previsualización y Configuración
        col_preview = ft.Column([
            ft.Text("Vista Previa de Etiqueta", size=20, weight="bold", color=ft.Colors.CYAN_900),
            ft.Container(
                content=self.preview_container,
                padding=20,
                expand=True
            ),
            ft.Row([
                self.txt_cantidad,
                ft.ElevatedButton(
                    "IMPRIMIR ETIQUETAS",
                    icon=ft.Icons.PRINT,
                    bgcolor=ft.Colors.CYAN_800,
                    color=ft.Colors.WHITE,
                    height=50,
                    on_click=self.imprimir_etiquetas
                )
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=20)
        ], expand=True, spacing=15)


        self.content = ft.Container(
            content=ft.Column([
                ft.Row([
                    col_busqueda,
                    ft.VerticalDivider(width=1),
                    col_preview
                ], spacing=30, expand=True)
            ]),
            padding=30
        )

    def buscar_productos(self, e):
        query = self.txt_buscar.value.lower()
        if len(query) < 2:
            self.lista_resultados.controls.clear()
            self.update()
            return
            
        prods = database.obtener_productos(query)
        self.lista_resultados.controls.clear()
        
        for p in prods:
            self.lista_resultados.controls.append(
                ft.ListTile(
                    title=ft.Text(p[1], weight="bold"),
                    subtitle=ft.Text(f"REF: {p[0]} - ₲{int(p[5]):,}".replace(',', '.')),
                    trailing=ft.IconButton(ft.Icons.ADD_CIRCLE_OUTLINE, on_click=lambda e, prod=p: self.seleccionar_producto(prod)),
                    on_click=lambda e, prod=p: self.seleccionar_producto(prod)
                )
            )
        self.update()

    def seleccionar_producto(self, prod):
        self.producto_seleccionado = prod
        self.generar_vista_previa()

    def generar_vista_previa(self):
        p = self.producto_seleccionado
        if not p: return

        # URL para generar código de barras Code 128 via API de TEC-IT
        bc_url = f"https://barcode.tec-it.com/barcode.ashx?data={p[0]}&code=Code128&translate-esc=true"
        
        logo_path = self.config.get('negocio_logo', '')
        nombre_negocio = self.config.get('negocio_nombre', 'MODASOFT POS')

        # Diseño de la etiqueta (Simulamos tamaño adhesivo con más altura)
        etiqueta = ft.Container(
            width=280,
            height=200, # Aumentado de 180 a 200 para que entre el código
            bgcolor=ft.Colors.WHITE,
            border=ft.border.all(1, ft.Colors.BLACK),
            padding=10,
            content=ft.Column([
                # Braneo Superior (Solo texto)
                ft.Text(nombre_negocio.upper(), size=11, weight="bold", color=ft.Colors.BLACK, text_align="center"),
                
                ft.Divider(height=5, thickness=1, color=ft.Colors.BLACK),
                
                # Datos Producto
                ft.Text(p[1].upper(), size=13, weight="bold", max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, text_align="center", color=ft.Colors.BLACK),
                ft.Text(f"REF: {p[0]} - Talle: {p[2] if p[2] else 'U'}", size=10, weight="w500", color=ft.Colors.BLACK),
                
                # Precio (Destacado)
                ft.Container(
                    content=ft.Text(f"₲{int(p[5]):,}".replace(',', '.'), size=26, weight="bold", color=ft.Colors.BLACK),
                    alignment=ft.alignment.center,
                    margin=ft.margin.symmetric(vertical=2)
                ),
                
                # Código de Barras
                ft.Container(
                    content=ft.Image(src=bc_url, width=220, height=60, fit=ft.ImageFit.CONTAIN),
                    alignment=ft.alignment.center
                ),
                ft.Text(p[0], size=9, text_align="center", color=ft.Colors.BLACK)
                
            ], spacing=2, alignment="center", horizontal_alignment="center")
        )
        
        self.preview_container.content = etiqueta
        self.update()

    def imprimir_etiquetas(self, e):
        if not self.producto_seleccionado:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text("Seleccione un producto primero"), bgcolor=ft.Colors.RED_600)
            self.page_ref.snack_bar.open = True
            self.page_ref.update()
            return

        p = self.producto_seleccionado
        cant = int(self.txt_cantidad.value) if self.txt_cantidad.value else 1
        printer_name = self.config.get('impresora_etiquetas', '')

        try:
            # Creamos un contenido de etiqueta simple para la impresora térmica
            # En un entorno real con drivers específicos, aquí se enviaría el diseño ZPL/TSPL o el PDF
            contenido_label = f"{self.config.get('negocio_nombre', '').upper()}\n"
            contenido_label += f"{p[1].upper()}\n"
            contenido_label += f"REF: {p[0]}\n"
            contenido_label += f"PRECIO: Gs {int(p[5]):,}\n".replace(',', '.')
            contenido_label += f"CANTIDAD: {cant}\n"
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=".txt", mode="w", encoding="utf-8") as f:
                f.write(contenido_label)
                temp_path = f.name

            if printer_name:
                import subprocess
                # Comando para imprimir múltiples copias si el usuario lo pidió
                for _ in range(cant):
                    ps_cmd = f'Get-Content -Path "{temp_path}" -Raw | Out-Printer -Name "{printer_name}"'
                    subprocess.run(["powershell", "-Command", ps_cmd], shell=True)
            else:
                os.startfile(temp_path, "print")

            self.page_ref.snack_bar = ft.SnackBar(
                ft.Text(f"Enviando {cant} etiqueta(s) a {printer_name if printer_name else 'impresora predeterminada'}..."), 
                bgcolor=ft.Colors.GREEN_600
            )
        except Exception as ex:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"Error al imprimir: {str(ex)}"), bgcolor=ft.Colors.RED_600)
            
        self.page_ref.snack_bar.open = True
        self.page_ref.update()
