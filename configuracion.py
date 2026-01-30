import flet as ft
import database
import os
import subprocess
from version import APP_NAME, APP_VERSION
from update_manager import UpdateManager
import threading
import datetime

class ConfigView(ft.Container):
    def __init__(self, page: ft.Page, usuario_actual=None, on_save_callback=None, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True)
        self.page_ref = page
        self.usuario_actual = usuario_actual
        self.on_save_callback = on_save_callback
        self.brand_color = brand_color
        self.config = database.obtener_config_general()
        
        # --- File Picker for Logo ---
        self.picker = ft.FilePicker(on_result=self.logo_seleccionado)
        self.folder_picker = ft.FilePicker(on_result=self.carpeta_seleccionada)
        self.page_ref.overlay.extend([self.picker, self.folder_picker])
        
        # --- UI COMPONENTS ---
        # Tab 1: Personalización
        self.txt_negocio = ft.TextField(label="Nombre del Negocio", value=self.config.get('negocio_nombre', ''), expand=True)
        self.txt_direccion = ft.TextField(label="Dirección", value=self.config.get('negocio_direccion', ''), expand=True)
        self.txt_telefono = ft.TextField(label="Teléfono de contacto", value=self.config.get('negocio_telefono', ''), expand=True)
        
        self.tema_switch = ft.Switch(
            label="Modo Oscuro", 
            value=True if self.config.get('tema_modo') == "dark" else False,
            on_change=self.cambiar_tema_local
        )
        
        # --- Descubrimiento de Impresoras ---
        lista_printers = self.obtener_lista_impresoras()
        opciones_printers = [ft.dropdown.Option(p) for p in lista_printers]
        if not opciones_printers:
            opciones_printers = [ft.dropdown.Option("(No se detectaron impresoras)")]

        # --- Tab 1.5: Impresoras ---
        self.txt_impresora_tickets = ft.Dropdown(
            label="Seleccionar Impresora de Tickets (Ticketera)",
            value=self.config.get('impresora_tickets', None),
            options=opciones_printers,
            expand=True
        )
        self.txt_impresora_etiquetas = ft.Dropdown(
            label="Seleccionar Impresora de Etiquetas",
            value=self.config.get('impresora_etiquetas', None),
            options=opciones_printers,
            expand=True
        )
        
        # Logo preview
        self.img_logo = ft.Image(
            src=self.config.get('negocio_logo', ''),
            width=100, height=100, fit=ft.ImageFit.CONTAIN,
            border_radius=50,
            visible=True if self.config.get('negocio_logo') else False
        )
        self.lbl_no_logo = ft.Text("Sin Logo", color=ft.Colors.GREY_500, visible=not self.img_logo.visible)

        # Tab 2: Backup
        self.backup_switch = ft.Switch(
            label="Copia de Seguridad Automática (al cerrar caja)",
            value=True if self.config.get('backup_habilitado') == "1" else False
        )
        self.txt_ruta_backup = ft.TextField(
            label="Ruta de Carpeta de Destino",
            value=self.config.get('backup_ruta', ''),
            read_only=True,
            expand=True,
            **{
                "border_radius": 8,
                "height": 45,
                "text_size": 13,
                "content_padding": 8,
                "border_color": ft.Colors.CYAN_700,
            }
        )

        self.btn_save = ft.ElevatedButton(
            "GUARDAR TODA LA CONFIGURACIÓN",
            icon=ft.Icons.SAVE,
            height=50,
            on_click=self.guardar_todo,
            bgcolor=ft.Colors.CYAN_800,
            color=ft.Colors.WHITE
        )
        
        # Tab: Actualizaciones
        self.txt_github_repo = ft.TextField(
            label="Repositorio GitHub (usuario/repositorio)",
            value=self.config.get('github_repo', ''),
            hint_text="Ej: usuario/mi-pos",
            expand=True
        )
        self.txt_version_actual = ft.Text(f"Versión Actual: {APP_VERSION}", weight="bold", size=16)
        self.txt_version_disponible = ft.Text("", size=14, color=ft.Colors.GREY_700)
        self.txt_notas_release = ft.Text("", selectable=True, size=12)
        self.btn_verificar = ft.ElevatedButton(
            "Verificar Actualizaciones",
            icon=ft.Icons.REFRESH,
            on_click=self.verificar_actualizaciones,
            bgcolor=ft.Colors.BLUE_700,
            color="white"
        )
        self.btn_descargar = ft.ElevatedButton(
            "Descargar e Instalar",
            icon=ft.Icons.DOWNLOAD,
            on_click=self.descargar_actualizar,
            bgcolor=ft.Colors.GREEN_700,
            color="white",
            visible=False
        )
        self.progress_descarga = ft.ProgressBar(visible=False)
        self.auto_check_switch = ft.Switch(
            label="Verificar actualizaciones al iniciar",
            value=True if self.config.get('auto_check_updates') == '1' else False
        )
        
        self.update_info = None  # Almacena info del release

        self.setup_ui()

    def setup_ui(self):
        # Panel Colores Sidebar
        colores = [
            ("#E0F7FA", "Cyan"), ("#F3E5F5", "Purple"), ("#E8F5E9", "Green"), 
            ("#FFF3E0", "Orange"), ("#ECEFF1", "Grey"), ("#E3F2FD", "Blue"),
            ("#263238", "Dark Blue"), ("#000000", "Black")
        ]
        
        self.color_selected = self.config.get('color_sidebar', '#E0F7FA')
        
        row_colores = ft.Row(spacing=10)
        for code, name in colores:
            circle = ft.Container(
                width=30, height=30, bgcolor=code, border_radius=15,
                border=ft.border.all(2, ft.Colors.CYAN_800 if code == self.color_selected else ft.Colors.TRANSPARENT),
                on_click=lambda e, c=code: self.seleccionar_color(e, c),
                tooltip=name
            )
            row_colores.controls.append(circle)
        self.row_colores = row_colores

        tab_personalizar = ft.Container(
            content=ft.Column([
                ft.Text("Identidad del Negocio", size=20, weight="bold"),
                ft.Row([
                    ft.Column([
                        ft.Container(
                            content=ft.Stack([self.img_logo, self.lbl_no_logo]),
                            width=100, height=100, bgcolor=ft.Colors.GREY_100, border_radius=50,
                            alignment=ft.alignment.center
                        ),
                        ft.TextButton("Cambiar Logo", icon=ft.Icons.IMAGE, on_click=lambda _: self.picker.pick_files())
                    ], horizontal_alignment="center"),
                    ft.Column([
                        self.txt_negocio,
                        self.txt_direccion,
                        self.txt_telefono,
                    ], expand=True, spacing=10)
                ], spacing=20),
                
                ft.Divider(height=40),
                ft.Text("Apariencia del Sistema", size=20, weight="bold"),
                self.tema_switch,
                ft.Text("Color de la Barra Lateral:"),
                self.row_colores,
            ], spacing=15, scroll=ft.ScrollMode.ALWAYS),
            padding=20
        )

        tab_backup = ft.Container(
            content=ft.Column([
                ft.Text("Respaldo de Información", size=20, weight="bold"),
                ft.Text("Configura dónde se guardarán las copias de seguridad de tu base de datos.", color=ft.Colors.GREY_600),
                ft.Container(height=10),
                
                ft.Text("📍 Carpeta de Destino:", weight="bold"),
                ft.Row([
                    self.txt_ruta_backup,
                    ft.IconButton(
                        icon=ft.Icons.FOLDER_OPEN,
                        icon_color=ft.Colors.CYAN_800,
                        on_click=lambda _: self.folder_picker.get_directory_path(),
                        tooltip="Seleccionar Carpeta"
                    )
                ]),
                
                ft.Container(height=10),
                self.backup_switch,
                
                ft.Divider(),
                ft.Text("🚀 Acciones Inmediatas:", weight="bold"),
                ft.ElevatedButton(
                    "RESPALDAR BASE DE DATOS AHORA",
                    icon=ft.Icons.BACKUP,
                    bgcolor=ft.Colors.GREEN_700,
                    color=ft.Colors.WHITE,
                    on_click=self.realizar_backup_manual,
                    height=45
                ),
                
                ft.Container(height=10),
                ft.Container(
                    content=ft.Text("Nota: Si el backup automático está activado, el sistema creará una copia cada vez que realices un cierre de caja.", size=12, italic=True),
                    padding=10, bgcolor=ft.Colors.AMBER_50, border_radius=5
                )
            ], spacing=20),
            padding=20
        )

        tab_mantenimiento = ft.Container(
            content=ft.Column([
                ft.Text("Mantenimiento del Sistema", size=20, weight="bold"),
                ft.Text("Estas acciones son críticas y afectan la integridad de los datos.", color=ft.Colors.RED_600),
                ft.Divider(),
                ft.Container(
                    padding=20,
                    bgcolor=ft.Colors.RED_50,
                    border_radius=10,
                    border=ft.border.all(1, ft.Colors.RED_200),
                    content=ft.Column([
                        ft.Row([
                            ft.Icon(ft.Icons.WARNING_ROUNDED, color=ft.Colors.RED_700),
                            ft.Text("BORRADO TOTAL DE DATOS", weight="bold", color=ft.Colors.RED_700, size=16),
                        ]),
                        ft.Text("Esta acción eliminará permanentemente todas las ventas, productos, clientes, deudas y movimientos de caja. No se puede deshacer.", size=13),
                        ft.ElevatedButton(
                            "REINICIAR SISTEMA (BORRADO TOTAL)",
                            icon=ft.Icons.DELETE_FOREVER,
                            bgcolor=ft.Colors.RED_700,
                            color=ft.Colors.WHITE,
                            on_click=self.abrir_dialogo_reinicio
                        )
                    ], spacing=10)
                )
            ], spacing=20),
            padding=20
        )

        tab_impresoras = ft.Container(
            content=ft.Column([
                ft.Text("Configuración de Impresoras", size=20, weight="bold"),
                ft.Text("Indica el nombre exacto de tus impresoras tal como aparecen en el Panel de Control de Windows.", color=ft.Colors.GREY_600),
                ft.Container(height=10),
                
                ft.Row([
                    ft.Icon(ft.Icons.RECEIPT),
                    self.txt_impresora_tickets
                ]),
                ft.Text("Esta impresora se usará para comprobantes de venta y recibos de cobro.", size=12, italic=True),
                
                ft.Divider(height=30),
                
                ft.Row([
                    ft.Icon(ft.Icons.LABEL),
                    self.txt_impresora_etiquetas
                ]),
                ft.Text("Esta impresora se usará para las etiquetas de productos con código de barras.", size=12, italic=True),
                
                ft.Container(height=20),
                ft.Container(
                    content=ft.Row([
                        ft.Icon(ft.Icons.INFO_OUTLINE, color=ft.Colors.CYAN_700),
                        ft.Text("Si dejas el campo vacío, se usará la impresora predeterminada de Windows.", size=12)
                    ]),
                    padding=10, bgcolor=ft.Colors.CYAN_50, border_radius=5
                )
            ], spacing=15),
            padding=20
        )
        
        tab_actualizaciones = ft.Container(
            content=ft.Column([
                ft.Text("Sistema de Actualizaciones Remoto", size=20, weight="bold"),
                ft.Text("Mantén el software actualizado desde GitHub para recibir correcciones y mejoras.", color=ft.Colors.GREY_600),
                ft.Container(height=10),
                
                self.txt_version_actual,
                self.txt_version_disponible,
                
                ft.Divider(),
                
                ft.Text("🔗 Configuración de Repositorio:", weight="bold"),
                self.txt_github_repo,
                ft.Row([self.btn_verificar], spacing=10),
                
                ft.Container(
                    content=ft.Column([
                        ft.Text("Notas de la Versión:", weight="bold"),
                        self.txt_notas_release
                    ], visible=False, spacing=5),
                    ref=ft.Ref[ft.Container]()
                ),
                
                self.progress_descarga,
                self.btn_descargar,
                
                ft.Divider(),
                self.auto_check_switch,
                
                ft.Container(height=10),
                ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Icon(ft.Icons.INFO_OUTLINE, color=ft.Colors.BLUE_700),
                            ft.Text("Importante", weight="bold", color=ft.Colors.BLUE_700)
                        ]),
                        ft.Text("• Se creará un backup automático antes de aplicar la actualización", size=12),
                        ft.Text("• Tu base de datos e imágenes NO se modificarán", size=12),
                        ft.Text("• Solo se actualizarán los archivos de código del sistema", size=12),
                    ], spacing=5),
                    padding=10, bgcolor=ft.Colors.BLUE_50, border_radius=5
                )
            ], spacing=15, scroll=ft.ScrollMode.ALWAYS),
            padding=20
        )

        self.tabs = ft.Tabs(
            selected_index=0,
            animation_duration=300,
            tabs=[
                ft.Tab(text="Personalización", icon=ft.Icons.PALETTE, content=tab_personalizar),
                ft.Tab(text="Impresoras", icon=ft.Icons.PRINT, content=tab_impresoras),
                ft.Tab(text="Copias de Seguridad", icon=ft.Icons.CLOUD_SYNC, content=tab_backup),
                ft.Tab(text="Actualizaciones", icon=ft.Icons.SYSTEM_UPDATE, content=tab_actualizaciones),
                ft.Tab(text="Mantenimiento", icon=ft.Icons.BUILD, content=tab_mantenimiento),
            ],
            expand=True
        )


        self.main_content = ft.Column([
            self.tabs,
            ft.Container(height=10),
            self.btn_save
        ], expand=True)

        self.content = self.main_content

    def seleccionar_color(self, e, code):
        self.color_selected = code
        for c in self.row_colores.controls:
            c.border = ft.border.all(2, ft.Colors.CYAN_800 if c.bgcolor == code else ft.Colors.TRANSPARENT)
        self.row_colores.update()

    def logo_seleccionado(self, e: ft.FilePickerResultEvent):
        if e.files:
            file_path = e.files[0].path
            self.img_logo.src = file_path
            self.img_logo.visible = True
            self.lbl_no_logo.visible = False
            self.img_logo.update()
            self.lbl_no_logo.update()

    def carpeta_seleccionada(self, e: ft.FilePickerResultEvent):
        if e.path:
            self.txt_ruta_backup.value = e.path
            self.txt_ruta_backup.update()

    def realizar_backup_manual(self, e):
        ruta = self.txt_ruta_backup.value
        if not ruta:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text("⚠️ Primero debes seleccionar una carpeta de destino."), bgcolor=ft.Colors.RED_800)
            self.page_ref.snack_bar.open = True
            self.page_ref.update()
            return
            
        exito, resultado = database.realizar_backup(ruta)
        if exito:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"✅ Respaldo creado: {os.path.basename(resultado)}"), bgcolor=ft.Colors.GREEN_800)
        else:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"❌ Error: {resultado}"), bgcolor=ft.Colors.RED_800)
        
        self.page_ref.snack_bar.open = True
        self.page_ref.update()

    def cambiar_tema_local(self, e):
        # Feedback visual inmediato
        self.page_ref.theme_mode = ft.ThemeMode.DARK if self.tema_switch.value else ft.ThemeMode.LIGHT
        self.page_ref.update()

    def obtener_lista_impresoras(self):
        try:
            # Ejecutamos comando de PowerShell para listar nombres de impresoras
            resultado = subprocess.check_output(["powershell", "Get-Printer | Select-Object -ExpandProperty Name"], text=True, encoding="cp1252")
            impresoras = [linea.strip() for linea in resultado.split('\n') if linea.strip()]
            return sorted(impresoras)
        except Exception as ex:
            print(f"Error al listar impresoras: {ex}")
            return []

    def guardar_todo(self, e):
        def confirmar(e):
            try:
                database.guardar_config_general('negocio_nombre', self.txt_negocio.value)
                database.guardar_config_general('negocio_direccion', self.txt_direccion.value)
                database.guardar_config_general('negocio_telefono', self.txt_telefono.value)
                database.guardar_config_general('negocio_logo', self.img_logo.src)
                database.guardar_config_general('tema_modo', "dark" if self.tema_switch.value else "light")
                database.guardar_config_general('color_sidebar', self.color_selected)
                database.guardar_config_general('backup_habilitado', "1" if self.backup_switch.value else "0")
                database.guardar_config_general('backup_ruta', self.txt_ruta_backup.value)
                database.guardar_config_general('impresora_tickets', self.txt_impresora_tickets.value)
                database.guardar_config_general('impresora_etiquetas', self.txt_impresora_etiquetas.value)
                database.guardar_config_general('github_repo', self.txt_github_repo.value)
                database.guardar_config_general('auto_check_updates', '1' if self.auto_check_switch.value else '0')
                
                self.page_ref.snack_bar = ft.SnackBar(ft.Text("Configuración guardada correctamente."), bgcolor=ft.Colors.GREEN_800)
                self.page_ref.snack_bar.open = True
                
                # Ejecutar refresco instantáneo si existe el callback
                if self.on_save_callback:
                    self.on_save_callback()
                
                dialogo.open = False
                self.page_ref.update()
            except Exception as ex:
                self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"Error al guardar: {str(ex)}"), bgcolor=ft.Colors.RED_800)
                self.page_ref.snack_bar.open = True
                self.page_ref.update()

        dialogo = ft.AlertDialog(
            title=ft.Text("Confirmar Cambios"),
            content=ft.Text("¿Estás seguro de que deseas guardar los cambios en la configuración?"),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda _: setattr(dialogo, 'open', False) or self.page_ref.update()),
                ft.ElevatedButton("Sí, Guardar", bgcolor=ft.Colors.CYAN_800, color="white", on_click=confirmar)
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        self.page_ref.overlay.append(dialogo)
        dialogo.open = True
        self.page_ref.update()

    def abrir_dialogo_reinicio(self, e):
        # Campo de contraseña
        txt_pass_confirm = ft.TextField(
            label="Escribe tu contraseña para confirmar",
            password=True,
            can_reveal_password=True,
            border_radius=10,
            on_submit=lambda _: ejecutar_reinicio(None)
        )

        def ejecutar_reinicio(e):
            if not txt_pass_confirm.value:
                return
            
            # Verificar contraseña del usuario actual
            if self.usuario_actual and txt_pass_confirm.value == self.usuario_actual[2]: # Pass está en indice 2
                try:
                    database.reiniciar_sistema_total()
                    dialogo_reinicio.open = False
                    self.page_ref.snack_bar = ft.SnackBar(ft.Text("⚠️ SISTEMA REINICIADO: Todos los datos fueron borrados."), bgcolor=ft.Colors.RED_900)
                    self.page_ref.snack_bar.open = True
                    self.page_ref.update()
                    
                    # Opcional: Podríamos forzar un cierre de sesión
                except Exception as ex:
                    self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"Error al reiniciar: {str(ex)}"), bgcolor=ft.Colors.RED_800)
                    self.page_ref.snack_bar.open = True
                    self.page_ref.update()
            else:
                txt_pass_confirm.error_text = "Contraseña incorrecta"
                txt_pass_confirm.update()

        dialogo_reinicio = ft.AlertDialog(
            title=ft.Text("⚠️ ADVERTENCIA CRÍTICA", color=ft.Colors.RED_700),
            content=ft.Column([
                ft.Text("¿Estás absolutamente seguro de que deseas borrar TODO el sistema?"),
                ft.Text("Se perderán ventas, productos, clientes y registros de caja para siempre.", size=12, italic=True),
                ft.Container(height=10),
                txt_pass_confirm
            ], tight=True, spacing=10),
            actions=[
                ft.TextButton("CANCELAR", on_click=lambda _: setattr(dialogo_reinicio, 'open', False) or self.page_ref.update()),
                ft.ElevatedButton("SÍ, BORRAR TODO", bgcolor=ft.Colors.RED_700, color="white", on_click=ejecutar_reinicio)
            ]
        )

        self.page_ref.overlay.append(dialogo_reinicio)
        dialogo_reinicio.open = True
        self.page_ref.update()
    
    def verificar_actualizaciones(self, e):
        repo = self.txt_github_repo.value.strip()
        if not repo:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text("⚠️ Debes ingresar un repositorio GitHub primero"), bgcolor=ft.Colors.ORANGE_800)
            self.page_ref.snack_bar.open = True
            self.page_ref.update()
            return
        
        # Deshabilitar botón mientras verifica
        self.btn_verificar.disabled = True
        self.btn_verificar.text = "Verificando..."
        self.btn_verificar.update()
        
        def verificar_thread():
            updater = UpdateManager(APP_VERSION, APP_NAME)
            hay_update, resultado = updater.check_for_updates(repo)
            
            if hay_update:
                self.update_info = resultado
                self.txt_version_disponible.value = f"✅ Nueva versión disponible: {resultado['version']}"
                self.txt_version_disponible.color = ft.Colors.GREEN_700
                self.txt_notas_release.value = resultado['body'][:500]  # Limitar longitud
                self.btn_descargar.visible = True
                
                # Guardar última verificación
                database.guardar_config_general('last_update_check', datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
            else:
                self.update_info = None
                self.txt_version_disponible.value = f"ℹ️ {resultado}"
                self.txt_version_disponible.color = ft.Colors.BLUE_700
                self.txt_notas_release.value = ""
                self.btn_descargar.visible = False
            
            self.btn_verificar.disabled = False
            self.btn_verificar.text = "Verificar Actualizaciones"
            self.page_ref.update()
        
        threading.Thread(target=verificar_thread, daemon=True).start()
    
    def descargar_actualizar(self, e):
        if not self.update_info:
            return
        
        updater = UpdateManager(APP_VERSION, APP_NAME)
        is_installer = self.update_info.get('is_installer', False)
        
        # Confirmar con el usuario
        def proceder_descarga(ev):
            dlg.open = False
            self.page_ref.update()
            
            self.btn_descargar.disabled = True
            self.btn_descargar.text = "Descargando..."
            self.progress_descarga.visible = True
            self.page_ref.update()
            
            def descarga_thread():
                def progreso_callback(descargado, total):
                    if total > 0:
                        self.progress_descarga.value = descargado / total
                        self.progress_descarga.update()
                
                if is_installer:
                    # Modo EXE: Descargar instalador
                    installer_path = updater.download_installer(
                        self.update_info['download_url'],
                        self.update_info['download_name'],
                        callback=progreso_callback
                    )
                    
                    if installer_path:
                        # Preguntar si ejecutar ahora
                        def ejecutar_instalador(e_inner):
                            dlg_ejecutar.open = False
                            self.page_ref.update()
                            
                            exito, mensaje = updater.run_installer_and_exit(installer_path)
                            
                            if exito:
                                # Cerrar la aplicación después de lanzar el instalador
                                self.page_ref.snack_bar = ft.SnackBar(
                                    ft.Text("✅ Instalador ejecutado. La aplicación se cerrará."),
                                    bgcolor=ft.Colors.GREEN_700
                                )
                                self.page_ref.snack_bar.open = True
                                self.page_ref.update()
                                
                                # Dar tiempo para que el usuario vea el mensaje
                                import time
                                time.sleep(2)
                                
                                # Cerrar aplicación
                                self.page_ref.window.destroy()
                            else:
                                self.page_ref.snack_bar = ft.SnackBar(
                                    ft.Text(f"❌ {mensaje}"),
                                    bgcolor=ft.Colors.RED_700
                                )
                                self.page_ref.snack_bar.open = True
                                self.page_ref.update()
                        
                        dlg_ejecutar = ft.AlertDialog(
                            title=ft.Text("Instalador Descargado"),
                            content=ft.Text(
                                f"El instalador se descargó correctamente.\n\n"
                                f"¿Deseas ejecutarlo ahora?\n\n"
                                f"La aplicación se cerrará y el instalador se encargará de la actualización."
                            ),
                            actions=[
                                ft.TextButton("Más tarde", on_click=lambda _: setattr(dlg_ejecutar, 'open', False) or self.page_ref.update()),
                                ft.ElevatedButton("Ejecutar Ahora", on_click=ejecutar_instalador, bgcolor=ft.Colors.GREEN_700, color="white")
                            ]
                        )
                        self.page_ref.overlay.append(dlg_ejecutar)
                        dlg_ejecutar.open = True
                        self.page_ref.update()
                    else:
                        self.page_ref.snack_bar = ft.SnackBar(
                            ft.Text("❌ Error al descargar el instalador"),
                            bgcolor=ft.Colors.RED_700
                        )
                        self.page_ref.snack_bar.open = True
                        self.page_ref.update()
                else:
                    # Modo Python: Descargar ZIP y aplicar
                    zip_path = updater.download_update(self.update_info['download_url'], callback=progreso_callback)
                    
                    if zip_path:
                        # Aplicar actualización
                        exito, mensaje = updater.apply_update(zip_path)
                        
                        if exito:
                            self.page_ref.snack_bar = ft.SnackBar(
                                ft.Text(f"✅ {mensaje}\n\n🔄 Reinicia la aplicación para completar la actualización."),
                                bgcolor=ft.Colors.GREEN_700
                            )
                        else:
                            self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"❌ {mensaje}"), bgcolor=ft.Colors.RED_700)
                    else:
                        self.page_ref.snack_bar = ft.SnackBar(ft.Text("❌ Error al descargar la actualización"), bgcolor=ft.Colors.RED_700)
                    
                    self.page_ref.snack_bar.open = True
                    self.page_ref.update()
                
                self.btn_descargar.disabled = False
                self.btn_descargar.text = "Descargar e Instalar"
                self.btn_descargar.visible = False
                self.progress_descarga.visible = False
                self.page_ref.update()
            
            threading.Thread(target=descarga_thread, daemon=True).start()
        
        mensaje_confirmacion = (
            f"Se descargará e instalará la versión {self.update_info['version']}.\n\n"
        )
        
        if is_installer:
            mensaje_confirmacion += "Se descargará el instalador oficial.\nLa aplicación se cerrará para completar la instalación."
        else:
            mensaje_confirmacion += "Se creará un backup automático antes de proceder."
        
        dlg = ft.AlertDialog(
            title=ft.Text("Confirmar Actualización"),
            content=ft.Text(mensaje_confirmacion),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda _: setattr(dlg, 'open', False) or self.page_ref.update()),
                ft.ElevatedButton("Continuar", on_click=proceder_descarga, bgcolor=ft.Colors.GREEN_700, color="white")
            ]
        )
        self.page_ref.overlay.append(dlg)
        dlg.open = True
        self.page_ref.update()
