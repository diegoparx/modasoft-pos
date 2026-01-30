import flet as ft
import database

class UsuariosView(ft.Column):
    def __init__(self, page: ft.Page, usuario_actual=None, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True)
        self.page = page
        self.brand_color = brand_color
        self.usuario_actual = usuario_actual
        self.user_editando = None
        
        # --- Estilo común para TODOS los campos (COMPACTO) ---
        self.field_style = {
            "border_radius": 8,
            "height": 45,
            "text_size": 13,
            "content_padding": 8,
            "border_color": ft.Colors.CYAN_700,
        }

        # --- CAMPOS ---
        self.txt_username = ft.TextField(label="Usuario (Login)", expand=True, **self.field_style)
        self.txt_pass = ft.TextField(label="Contraseña", password=True, can_reveal_password=True, expand=True, **self.field_style)
        self.txt_nombre = ft.TextField(label="Nombre Completo", expand=True, **self.field_style)
        
        # Estilo para Dropdown (sin height)
        dropdown_style = self.field_style.copy()
        dropdown_style.pop("height", None)

        self.combo_rol = ft.Dropdown(
            label="Rol / Permisos",
            value="Vendedor",
            options=[
                ft.dropdown.Option("Admin"),
                ft.dropdown.Option("Vendedor")
            ],
            expand=True,
            **dropdown_style
        )
        self.combo_rol.height = 45

        # --- BOTONES ---
        self.btn_accion = ft.ElevatedButton(
            "GUARDAR USUARIO", 
            icon=ft.Icons.SAVE_ROUNDED, 
            on_click=self.registrar_user,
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
            column_spacing=20,
            columns=[
                ft.DataColumn(ft.Text("ID", weight="bold")),
                ft.DataColumn(ft.Text("Usuario", weight="bold")),
                ft.DataColumn(ft.Text("Nombre", weight="bold")),
                ft.DataColumn(ft.Text("Rol", weight="bold")),
                ft.DataColumn(ft.Text("Acciones", weight="bold")),
            ],
            rows=[]
        )

        # Solo si es ADMIN puede ver la gestión
        if self.usuario_actual and self.usuario_actual[4] == "Admin":
            self.controls = [self.crear_layout()]
            self.actualizar_tabla()
        else:
            self.controls = [
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.SECURITY_ROUNDED, size=100, color=ft.Colors.RED_400),
                        ft.Text("Acceso Restringido", size=30, weight="bold", color=ft.Colors.CYAN_900),
                        ft.Text("Solo los administradores pueden gestionar usuarios.", color=ft.Colors.GREY_600)
                    ], alignment="center", horizontal_alignment="center"),
                    expand=True, alignment=ft.alignment.center
                )
            ]

    def registrar_user(self, e):
        if not self.txt_username.value or not self.txt_pass.value:
            self.mostrar_snack("Usuario y contraseña requeridos", ft.Colors.RED_700)
            return

        try:
            datos = (
                self.user_editando,
                self.txt_username.value,
                self.txt_pass.value,
                self.txt_nombre.value,
                self.combo_rol.value
            )
            database.guardar_usuario(datos)
            self.limpiar_campos()
            self.actualizar_tabla()
            mensaje = "Usuario actualizado" if self.user_editando else "Usuario registrado con éxito"
            self.mostrar_snack(mensaje, ft.Colors.GREEN_700)
            self.user_editando = None
        except Exception as ex:
            self.mostrar_snack(f"Error: {str(ex)}", ft.Colors.RED_700)

    def editar_user(self, e, user):
        self.user_editando = user[0]
        self.txt_username.value = user[1]
        self.txt_pass.value = user[2]
        self.txt_nombre.value = user[3]
        self.combo_rol.value = user[4]
        
        self.btn_accion.text = "ACTUALIZAR USUARIO"
        self.btn_accion.icon = ft.Icons.UPDATE
        self.btn_cancelar.visible = True
        self.mostrar_snack(f"Editando: {user[1]}", ft.Colors.BLUE_700)
        self.page.update()

    def eliminar_user(self, e, id_u):
        if self.usuario_actual and self.usuario_actual[0] == id_u:
            self.mostrar_snack("No puedes eliminar tu propia cuenta", ft.Colors.RED_700)
            return

        def confirmar(e):
            database.eliminar_usuario(id_u)
            self.actualizar_tabla()
            self.mostrar_snack("Usuario eliminado", ft.Colors.ORANGE_700)
            dialogo.open = False
            self.page.update()

        dialogo = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación"),
            content=ft.Text("¿Está seguro de eliminar este usuario?\nEsta acción no se puede deshacer."),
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
        self.user_editando = None
        self.btn_accion.text = "GUARDAR USUARIO"
        self.btn_accion.icon = ft.Icons.SAVE_ROUNDED
        self.btn_cancelar.visible = False
        self.page.update()

    def limpiar_campos(self):
        for f in [self.txt_username, self.txt_pass, self.txt_nombre]:
            f.value = ""
        self.combo_rol.value = "Vendedor"
        self.page.update()

    def actualizar_tabla(self):
        self.tabla.rows.clear()
        for u in database.obtener_usuarios():
            self.tabla.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(u[0]))),
                    ft.DataCell(ft.Text(u[1], weight="bold")),
                    ft.DataCell(ft.Text(u[3] or "-")),
                    ft.DataCell(ft.Container(
                        content=ft.Text(u[4], size=11, color="white", weight="bold"), 
                        bgcolor=ft.Colors.CYAN_800 if u[4] == "Admin" else ft.Colors.BLUE_400, 
                        padding=ft.padding.symmetric(horizontal=10, vertical=5), 
                        border_radius=5
                    )),
                    ft.DataCell(ft.Row([
                        ft.IconButton(ft.Icons.EDIT, icon_color=ft.Colors.BLUE_700, on_click=lambda e, user=u: self.editar_user(e, user)),
                        ft.IconButton(ft.Icons.DELETE, icon_color=ft.Colors.RED_700, on_click=lambda e, id_u=u[0]: self.eliminar_user(e, id_u))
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
                    ft.Icon(ft.Icons.MANAGE_ACCOUNTS_ROUNDED, color=ft.Colors.CYAN_800, size=22),
                    ft.Text("Ficha de Usuario", size=16, weight="bold", color=ft.Colors.CYAN_900)
                ], alignment=ft.MainAxisAlignment.CENTER),
                
                ft.Divider(height=5, color=ft.Colors.TRANSPARENT),
                ft.Text("Credenciales de Acceso", size=12, weight="bold", color=ft.Colors.CYAN_900),
                self.txt_username,
                self.txt_pass,
                
                ft.Divider(height=1, color=ft.Colors.CYAN_100),
                ft.Text("Información de Perfil", size=12, weight="bold", color=ft.Colors.CYAN_900),
                self.txt_nombre,
                self.combo_rol,
                
                ft.Container(height=10),
                self.btn_accion,
                self.btn_cancelar,
            ], spacing=10, scroll=ft.ScrollMode.AUTO),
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
                    ft.Icon(ft.Icons.PERSON_SEARCH_ROUNDED, color=ft.Colors.CYAN_800, size=22),
                    ft.Text("Cuentas del Sistema", size=16, weight="bold", color=ft.Colors.CYAN_900)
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
