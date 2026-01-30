import flet as ft
import database

class ProveedoresView(ft.Column):
    def __init__(self, page: ft.Page, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True)
        self.page = page
        self.brand_color = brand_color
        self.prov_editando = None
        
        # --- Estilo común para TODOS los campos (COMPACTO) ---
        self.field_style = {
            "border_radius": 8,
            "height": 45,
            "text_size": 13,
            "content_padding": 8,
            "border_color": ft.Colors.CYAN_700,
        }

        # --- CAMPOS ---
        self.txt_nombre = ft.TextField(label="Nombre Empresa/Proveedor", expand=True, **self.field_style)
        self.txt_contacto = ft.TextField(label="Contacto Vendedor", expand=True, **self.field_style)
        self.txt_telefono = ft.TextField(label="Teléfono", prefix_icon=ft.Icons.PHONE, expand=True, **self.field_style)
        self.txt_email = ft.TextField(label="Email", prefix_icon=ft.Icons.EMAIL, expand=True, **self.field_style)
        self.txt_ciudad = ft.TextField(label="Ciudad", expand=True, **self.field_style)
        self.txt_direccion = ft.TextField(label="Dirección", expand=True, **self.field_style)
        self.txt_rubro = ft.TextField(label="Rubro (ej. Ropa, Calzado)", expand=True, **self.field_style)
        
        obs_style = self.field_style.copy()
        obs_style.pop("height", None)
        self.txt_obs = ft.TextField(label="Observaciones", expand=True, multiline=True, height=80, **obs_style)

        # --- BOTONES ---
        self.btn_accion = ft.ElevatedButton(
            "GUARDAR PROVEEDOR", 
            icon=ft.Icons.SAVE_ROUNDED, 
            on_click=self.registrar_prov,
            height=45,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.CYAN_800, 
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=8)
            )
        )

        self.btn_cancelar = ft.ElevatedButton(
            "CANCELAR", 
            icon=ft.Icons.CLOSE, 
            on_click=self.cancelar_edicion,
            height=45,
            visible=False,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.RED_600, 
                color=ft.Colors.WHITE, 
                shape=ft.RoundedRectangleBorder(radius=8)
            )
        )

        # --- TABLA ---
        self.tabla = ft.DataTable(
            heading_row_color=ft.Colors.CYAN_100,
            column_spacing=15,
            columns=[
                ft.DataColumn(ft.Text("ID", weight="bold")),
                ft.DataColumn(ft.Text("Proveedor", weight="bold")),
                ft.DataColumn(ft.Text("Contacto", weight="bold")),
                ft.DataColumn(ft.Text("Teléfono", weight="bold")),
                ft.DataColumn(ft.Text("Rubro", weight="bold")),
                ft.DataColumn(ft.Text("Acciones", weight="bold")),
            ],
            rows=[]
        )

        self.controls = [self.crear_layout()]
        self.actualizar_tabla()

    def registrar_prov(self, e):
        if not self.txt_nombre.value:
            self.mostrar_snack("El nombre es obligatorio", ft.Colors.RED_700)
            return

        try:
            datos = (
                self.prov_editando,
                self.txt_nombre.value,
                self.txt_contacto.value,
                self.txt_telefono.value,
                self.txt_email.value,
                self.txt_direccion.value,
                self.txt_ciudad.value,
                self.txt_rubro.value,
                self.txt_obs.value
            )
            database.guardar_proveedor(datos)
            self.limpiar_campos()
            self.actualizar_tabla()
            mensaje = "Proveedor actualizado" if self.prov_editando else "Proveedor registrado con éxito"
            self.mostrar_snack(mensaje, ft.Colors.GREEN_700)
            self.prov_editando = None
        except Exception as ex:
            self.mostrar_snack(f"Error: {str(ex)}", ft.Colors.RED_700)

    def editar_prov(self, e, prov):
        self.prov_editando = prov[0]
        self.txt_nombre.value = prov[1]
        self.txt_contacto.value = prov[2]
        self.txt_telefono.value = prov[3]
        self.txt_email.value = prov[4]
        self.txt_direccion.value = prov[5]
        self.txt_ciudad.value = prov[6]
        self.txt_rubro.value = prov[7]
        self.txt_obs.value = prov[8]
        
        self.btn_accion.text = "ACTUALIZAR PROVEEDOR"
        self.btn_accion.icon = ft.Icons.UPDATE
        self.btn_cancelar.visible = True
        self.mostrar_snack(f"Editando: {prov[1]}", ft.Colors.BLUE_700)
        self.page.update()

    def eliminar_prov(self, e, id_prov):
        def confirmar(e):
            database.eliminar_proveedor(id_prov)
            self.actualizar_tabla()
            self.mostrar_snack("Proveedor eliminado", ft.Colors.ORANGE_700)
            dialogo.open = False
            self.page.update()

        dialogo = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación"),
            content=ft.Text("¿Está seguro de eliminar este proveedor?\nEsta acción no se puede deshacer."),
            actions=[
                ft.TextButton("CANCELAR", on_click=lambda _: setattr(dialogo, 'open', False) or self.page.update()),
                ft.ElevatedButton("ELIMINAR", bgcolor=ft.Colors.RED_600, color="white", on_click=confirmar),
            ],
            actions_alignment=ft.MainAxisAlignment.CENTER
        )
        self.page.overlay.append(dialogo)
        dialogo.open = True
        self.page.update()

    def cancelar_edicion(self, e):
        self.limpiar_campos()
        self.prov_editando = None
        self.btn_accion.text = "GUARDAR PROVEEDOR"
        self.btn_accion.icon = ft.Icons.SAVE_ROUNDED
        self.btn_cancelar.visible = False
        self.page.update()

    def limpiar_campos(self):
        for f in [self.txt_nombre, self.txt_contacto, self.txt_telefono, self.txt_email, 
                  self.txt_ciudad, self.txt_direccion, self.txt_rubro, self.txt_obs]:
            f.value = ""
        self.page.update()

    def actualizar_tabla(self):
        self.tabla.rows.clear()
        for p in database.obtener_proveedores():
            self.tabla.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(p[0]))),
                    ft.DataCell(ft.Text(p[1], weight="bold")),
                    ft.DataCell(ft.Text(p[2] or "-")),
                    ft.DataCell(ft.Text(p[3] or "-")),
                    ft.DataCell(ft.Container(content=ft.Text(p[7] or "-", size=11), bgcolor=ft.Colors.CYAN_50, padding=5, border_radius=5)),
                    ft.DataCell(ft.Row([
                        ft.IconButton(ft.Icons.EDIT, icon_color=ft.Colors.BLUE_700, on_click=lambda e, prov=p: self.editar_prov(e, prov)),
                        ft.IconButton(ft.Icons.DELETE, icon_color=ft.Colors.RED_700, on_click=lambda e, id_p=p[0]: self.eliminar_prov(e, id_p))
                    ], spacing=5)),
                ])
            )
        if self.page: self.page.update()

    def mostrar_snack(self, texto, color):
        self.page.snack_bar = ft.SnackBar(ft.Text(texto), bgcolor=color)
        self.page.snack_bar.open = True
        self.page.update()

    def crear_layout(self):
        panel_formulario = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.LOCAL_SHIPPING_ROUNDED, color=ft.Colors.CYAN_800, size=22),
                    ft.Text("Ficha de Proveedor", size=16, weight="bold", color=ft.Colors.CYAN_900)
                ], alignment=ft.MainAxisAlignment.CENTER),
                
                ft.Divider(height=5, color=ft.Colors.TRANSPARENT),
                ft.Text("Datos de la Empresa", size=12, weight="bold", color=ft.Colors.CYAN_900),
                self.txt_nombre,
                ft.Row([self.txt_rubro, self.txt_ciudad], spacing=8),
                self.txt_direccion,
                
                ft.Divider(height=1, color=ft.Colors.CYAN_100),
                ft.Text("Contacto y Ventas", size=12, weight="bold", color=ft.Colors.CYAN_900),
                self.txt_contacto,
                ft.Row([self.txt_telefono, self.txt_email], spacing=8),
                
                ft.Divider(height=1, color=ft.Colors.CYAN_100),
                self.txt_obs,
                
                ft.Container(height=5),
                self.btn_accion,
                self.btn_cancelar,
            ], spacing=8, scroll=ft.ScrollMode.AUTO),
            padding=20, 
            bgcolor=ft.Colors.WHITE, 
            border_radius=12,
            border=ft.border.all(1, ft.Colors.CYAN_100),
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
            width=480
        )

        panel_tabla = ft.Container(
            expand=True, 
            padding=20, 
            bgcolor=ft.Colors.WHITE, 
            border_radius=12,
            border=ft.border.all(1, ft.Colors.GREY_200),
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.LIST_ALT_ROUNDED, color=ft.Colors.CYAN_800, size=22),
                    ft.Text("Lista de Proveedores", size=16, weight="bold", color=ft.Colors.CYAN_900)
                ], alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(height=5),
                ft.Container(
                    content=ft.Column([self.tabla], scroll=ft.ScrollMode.ALWAYS), 
                    expand=True
                )
            ], spacing=8)
        )


        return ft.Container(
            padding=15,
            content=ft.Column([
                ft.Row([panel_formulario, panel_tabla], spacing=15, vertical_alignment=ft.CrossAxisAlignment.START)
            ]),
            expand=True
        )
