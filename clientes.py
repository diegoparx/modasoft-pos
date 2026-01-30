import flet as ft
import database

class ClientesView(ft.Column):
    def __init__(self, page: ft.Page, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True)
        self.page = page
        self.brand_color = brand_color
        self.cliente_editando = None
        self.config_texto = database.obtener_config_texto()
        
        # --- Estilo común para TODOS los campos (COMPACTO) ---
        self.field_style = {
            "border_radius": 8,
            "height": 45,
            "text_size": 13,
            "content_padding": 8,
            "border_color": ft.Colors.CYAN_700,
        }

        # --- CAMPOS DE INFORMACIÓN PERSONAL ---
        self.txt_nombre = ft.TextField(
            label="Nombre", 
            expand=True,
            **self.field_style
        )
        
        self.txt_apellido = ft.TextField(
            label="Apellido", 
            expand=True,
            **self.field_style
        )
        
        self.txt_fecha_nac = ft.TextField(
            label="Fecha de Nacimiento",
            hint_text="DD/MM/AAAA",
            **self.field_style
        )
        
        # --- CAMPOS DE CONTACTO ---
        self.txt_ciudad = ft.TextField(
            label="Ciudad",
            value=self.config_texto.get('ultima_ciudad', ''),
            prefix_icon=ft.Icons.LOCATION_CITY,
            expand=True,
            **self.field_style
        )

        self.txt_direccion = ft.TextField(
            label="Dirección",
            prefix_icon=ft.Icons.HOME,
            expand=True,
            **self.field_style
        )
        
        self.txt_telefono = ft.TextField(
            label="Teléfono",
            prefix_icon=ft.Icons.PHONE,
            expand=True,
            **self.field_style
        )
        
        self.txt_email = ft.TextField(
            label="Email",
            prefix_icon=ft.Icons.EMAIL,
            expand=True,
            **self.field_style
        )
        
        # --- TIPO DE CLIENTE Y CRÉDITO ---
        # Estilo para Dropdown (sin height)
        dropdown_style = {
            "border_radius": 8,
            "text_size": 13,
            "content_padding": 8,
            "border_color": ft.Colors.CYAN_700,
        }
        
        self.combo_tipo = ft.Dropdown(
            label="Tipo de Cliente",
            value="Contado",
            expand=True,
            options=[
                ft.dropdown.Option("Contado"),
                ft.dropdown.Option("Crédito")
            ],
            on_change=self.cambiar_tipo_cliente,
            **dropdown_style
        )
        
        self.txt_limite_credito = ft.TextField(
            label="Límite de Crédito (PYG)",
            value="0",
            prefix_icon=ft.Icons.CREDIT_CARD,
            expand=True,
            disabled=True,  # Deshabilitado por defecto
            text_align="right",
            on_change=self.formatear_moneda,
            **self.field_style
        )

        # --- BOTONES ---
        self.btn_accion = ft.ElevatedButton(
            "GUARDAR CLIENTE", 
            icon=ft.Icons.PERSON_ADD, 
            on_click=self.registrar_cliente,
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
                ft.DataColumn(ft.Text("Nombre", weight="bold")),
                ft.DataColumn(ft.Text("Apellido", weight="bold")),
                ft.DataColumn(ft.Text("Ciudad", weight="bold")),
                ft.DataColumn(ft.Text("Teléfono", weight="bold")),
                ft.DataColumn(ft.Text("Tipo", weight="bold")),
                ft.DataColumn(ft.Text("Acciones", weight="bold")),
            ],
            rows=[]
        )

        self.controls = [self.crear_layout()]
        self.actualizar_tabla()
    def formatear_moneda(self, e):
        """Formatea el input con separadores de miles"""
        valor = self.txt_limite_credito.value.replace('.', '').replace(',', '')
        if valor.isdigit():
            formateado = f"{int(valor):,}".replace(',', '.')
            self.txt_limite_credito.value = formateado
            self.txt_limite_credito.update()

    def cambiar_tipo_cliente(self, e):
        """Habilita/deshabilita el campo de límite de crédito según el tipo"""
        if self.combo_tipo.value == "Crédito":
            self.txt_limite_credito.disabled = False
            self.txt_limite_credito.bgcolor = ft.Colors.WHITE
        else:
            self.txt_limite_credito.disabled = True
            self.txt_limite_credito.bgcolor = ft.Colors.GREY_200
            self.txt_limite_credito.value = "0"
        self.page.update()

    def registrar_cliente(self, e):
        if not self.txt_nombre.value or not self.txt_apellido.value:
            self.mostrar_snack("Complete nombre y apellido", ft.Colors.RED_700)
            return

        try:
            # Limpiar formato de límite de crédito
            limite = self.txt_limite_credito.value.replace('.', '') if self.txt_limite_credito.value else "0"
            ciudad = self.txt_ciudad.value.strip()
            
            # Guardar última ciudad usada
            if ciudad:
                database.guardar_config_texto('ultima_ciudad', ciudad)
            
            datos = (
                self.cliente_editando,  # ID (None si es nuevo)
                self.txt_nombre.value,
                self.txt_apellido.value,
                self.txt_fecha_nac.value,
                ciudad,
                self.txt_direccion.value,
                self.txt_telefono.value,
                self.txt_email.value,
                self.combo_tipo.value,
                float(limite)
            )
            database.guardar_cliente(datos)
            self.limpiar_campos()
            # Restaurar la ciudad después de limpiar
            self.txt_ciudad.value = ciudad
            
            self.actualizar_tabla()
            mensaje = "Cliente actualizado" if self.cliente_editando else "Cliente registrado con éxito"
            self.mostrar_snack(mensaje, ft.Colors.GREEN_700)
            self.cliente_editando = None
        except Exception as ex:
            self.mostrar_snack(f"Error: {str(ex)}", ft.Colors.RED_700)

    def editar_cliente(self, e, cliente):
        """Carga los datos del cliente en el formulario para editar"""
        self.cliente_editando = cliente[0]  # ID
        
        self.txt_nombre.value = cliente[1]
        self.txt_apellido.value = cliente[2]
        self.txt_fecha_nac.value = cliente[3] if cliente[3] else ""
        self.txt_ciudad.value = cliente[4] if cliente[4] else ""
        self.txt_direccion.value = cliente[5] if cliente[5] else ""
        self.txt_telefono.value = cliente[6] if cliente[6] else ""
        self.txt_email.value = cliente[7] if cliente[7] else ""
        self.combo_tipo.value = cliente[8]
        
        # Configurar límite de crédito
        # Forzar la actualización visual del campo dependiente
        if cliente[8] == "Crédito":
            self.txt_limite_credito.disabled = False
            self.txt_limite_credito.bgcolor = ft.Colors.WHITE
            # Asegurar formato entero sin decimales extraños
            limite_val = int(cliente[9]) if cliente[9] else 0
            self.txt_limite_credito.value = f"{limite_val:,}".replace(',', '.')
        else:
            self.txt_limite_credito.disabled = True
            self.txt_limite_credito.bgcolor = ft.Colors.GREY_200
            self.txt_limite_credito.value = "0"
        
        self.btn_accion.text = "ACTUALIZAR CLIENTE"
        self.btn_accion.icon = ft.Icons.UPDATE
        self.btn_cancelar.visible = True
        
        self.mostrar_snack(f"Editando: {cliente[1]} {cliente[2]}", ft.Colors.BLUE_700)
        self.page.update()

    def eliminar_cliente(self, e, cliente_id):
        """Elimina un cliente de la base de datos"""
        def confirmar_dialogo(e):
            database.eliminar_cliente(cliente_id)
            self.actualizar_tabla()
            self.mostrar_snack("Cliente eliminado", ft.Colors.ORANGE_700)
            dialogo.open = False
            self.page.update()

        def cancelar_dialogo(e):
            dialogo.open = False
            self.page.update()

        dialogo = ft.AlertDialog(
            modal=True,
            title=ft.Text("Confirmar Eliminación"),
            content=ft.Text("¿Está seguro de eliminar este cliente?\nEsta acción no se puede deshacer."),
            actions=[
                ft.TextButton("Cancelar", on_click=cancelar_dialogo),
                ft.TextButton("Eliminar", on_click=confirmar_dialogo, style=ft.ButtonStyle(color=ft.Colors.RED_700)),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.overlay.append(dialogo)
        dialogo.open = True
        self.page.update()

    def cancelar_edicion(self, e):
        """Cancela la edición y limpia el formulario"""
        self.limpiar_campos()
        # Restaurar la ciudad guardada
        self.txt_ciudad.value = database.obtener_config_texto().get('ultima_ciudad', '')
        self.cliente_editando = None
        self.btn_accion.text = "GUARDAR CLIENTE"
        self.btn_accion.icon = ft.Icons.PERSON_ADD
        self.btn_cancelar.visible = False
        self.page.update()

    def limpiar_campos(self):
        for f in [self.txt_nombre, self.txt_apellido, self.txt_fecha_nac, self.txt_telefono, 
                  self.txt_direccion, self.txt_email, self.txt_ciudad]:
            f.value = ""
        self.combo_tipo.value = "Contado"
        self.txt_limite_credito.value = "0"
        self.txt_limite_credito.disabled = True
        self.txt_limite_credito.bgcolor = ft.Colors.GREY_200
        self.page.update()

    def actualizar_tabla(self):
        self.tabla.rows.clear()
        for c in database.obtener_clientes():
            btn_editar = ft.IconButton(
                icon=ft.Icons.EDIT,
                icon_color=ft.Colors.BLUE_700,
                tooltip="Editar",
                on_click=lambda e, cli=c: self.editar_cliente(e, cli)
            )
            btn_eliminar = ft.IconButton(
                icon=ft.Icons.DELETE,
                icon_color=ft.Colors.RED_700,
                tooltip="Eliminar",
                on_click=lambda e, cli_id=c[0]: self.eliminar_cliente(e, cli_id)
            )
            
            self.tabla.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(c[0]))),
                    ft.DataCell(ft.Text(c[1])),
                    ft.DataCell(ft.Text(c[2])),
                    ft.DataCell(ft.Text(c[4] if c[4] else "-", color=ft.Colors.GREY_700)), # Ciudad
                    ft.DataCell(ft.Text(c[6] if c[6] else "-", color=ft.Colors.GREY_700)), # Telefono
                    ft.DataCell(ft.Text(c[8], color=ft.Colors.GREEN_700 if c[8] == "Contado" else ft.Colors.ORANGE_700, weight="bold")),
                    ft.DataCell(ft.Row([btn_editar, btn_eliminar], spacing=5)),
                ])
            )
        self.page.update()

    def mostrar_snack(self, texto, color):
        self.page.snack_bar = ft.SnackBar(ft.Text(texto), bgcolor=color)
        self.page.snack_bar.open = True
        self.page.update()

    def crear_layout(self):
        # PANEL DE FORMULARIO (IZQUIERDA) - ULTRA COMPACTO
        panel_formulario = ft.Container(
            content=ft.Column([
                # Encabezado
                ft.Row([
                    ft.Icon(ft.Icons.PEOPLE, color=ft.Colors.CYAN_800, size=22),
                    ft.Text("Registro de Cliente", size=16, weight="bold", color=ft.Colors.CYAN_900)
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                
                ft.Divider(height=5, color=ft.Colors.TRANSPARENT),
                
                # INFORMACIÓN PERSONAL
                ft.Text("Información Personal", size=12, weight="bold", color=ft.Colors.CYAN_900),
                
                # Fila: Nombre + Apellido
                ft.Row([self.txt_nombre, self.txt_apellido], spacing=8),
                
                # Fecha de Nacimiento
                self.txt_fecha_nac,
                
                ft.Divider(height=1),
                
                # INFORMACIÓN DE CONTACTO
                ft.Text("Información de Contacto", size=12, weight="bold", color=ft.Colors.CYAN_900),
                
                # Fila: Ciudad (Persistent) + Dirección
                ft.Row([self.txt_ciudad, self.txt_direccion], spacing=8),
                
                # Fila: Teléfono + Email
                ft.Row([self.txt_telefono, self.txt_email], spacing=8),
                
                ft.Divider(height=1),
                
                # TIPO DE CLIENTE
                ft.Text("Tipo de Cliente", size=12, weight="bold", color=ft.Colors.CYAN_900),
                
                # Fila: Tipo + Límite
                ft.Row([self.combo_tipo, self.txt_limite_credito], spacing=8),
                
                ft.Container(height=5),
                
                # Botones
                self.btn_accion,
                self.btn_cancelar,
                
            ], spacing=5),
            padding=20,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            border=ft.border.all(1, ft.Colors.CYAN_100),
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
            width=480
        )

        # PANEL DE TABLA (DERECHA)
        panel_tabla = ft.Container(
            expand=True,
            padding=20,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            border=ft.border.all(1, ft.Colors.GREY_200),
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.GROUPS, color=ft.Colors.CYAN_800, size=22),
                    ft.Text("Clientes Registrados", size=16, weight="bold", color=ft.Colors.CYAN_900)
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                
                ft.Divider(height=5),
                
                ft.Container(
                    content=ft.Column([self.tabla], scroll=ft.ScrollMode.ALWAYS),
                    expand=True,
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
