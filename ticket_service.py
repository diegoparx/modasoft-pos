import flet as ft
import database
import os
import tempfile
import datetime

class TicketService:
    @staticmethod
    def generar_texto_ticket(datos_venta, items, config_negocio, ancho=32):
        """
        Genera una cadena de texto formateada para ticket térmico.
        ancho: 32 caracteres (estándar 58mm) o 42 (80mm).
        """
        linea = "-" * ancho
        doble_linea = "=" * ancho
        
        # --- CABECERA ---
        nombre = config_negocio.get('negocio_nombre', 'MODASOFT POS').upper()
        dir = config_negocio.get('negocio_direccion', '')
        tel = config_negocio.get('negocio_telefono', '')
        
        ticket = []
        ticket.append(nombre.center(ancho))
        if dir: ticket.append(dir.center(ancho))
        if tel: ticket.append(f"Tel: {tel}".center(ancho))
        ticket.append(doble_linea)
        
        # --- INFO VENTA ---
        ticket.append(f"TICKET NRO: {str(datos_venta['id']).zfill(6)}")
        ticket.append(f"FECHA: {datos_venta['fecha']}")
        ticket.append(f"CLIENTE: {datos_venta['cliente'][:ancho-9]}")
        if datos_venta.get('vendedor'):
            ticket.append(f"VENDEDOR: {datos_venta['vendedor'][:ancho-10]}")
        ticket.append(linea)
        
        # --- COLUMNAS ---
        ticket.append("CANT  DESCRIPCION       TOTAL")
        ticket.append(linea)
        
        # --- ITEMS ---
        for item in items:
            cant = str(item['cantidad']).ljust(4)
            nombre_p = item['nombre'][:17].ljust(17)
            subt = f"{int(item['subtotal']):,}".replace(',', '.').rjust(9)
            ticket.append(f"{cant} {nombre_p} {subt}")
        
        ticket.append(linea)
        
        # --- TOTALES ---
        total_str = f"TOTAL:  ₲{int(datos_venta['total']):,}".replace(',', '.')
        ticket.append(total_str.rjust(ancho))
        
        metodo = f"PAGO: {datos_venta['metodo_pago']}"
        ticket.append(metodo.rjust(ancho))
        
        if datos_venta['metodo_pago'] == "Contado":
            recibido = f"RECIBIDO: ₲{int(datos_venta['monto_recibido']):,}".replace(',', '.')
            vuelto = f"VUELTO:   ₲{int(datos_venta['vuelto']):,}".replace(',', '.')
            ticket.append(recibido.rjust(ancho))
            ticket.append(vuelto.rjust(ancho))
        
        elif datos_venta['metodo_pago'] == "Crédito":
            entrega = f"ENTREGA:  ₲{int(datos_venta.get('entrega', 0)):,}".replace(',', '.')
            saldo = f"SALDO P.: ₲{int(datos_venta.get('saldo_pendiente', 0)):,}".replace(',', '.')
            ticket.append(entrega.rjust(ancho))
            ticket.append(saldo.rjust(ancho))
            
            # Info de Cuotas
            cuotas = datos_venta.get('cuotas', [])
            if cuotas:
                ticket.append(linea)
                ticket.append("DETALLE DE CUOTAS")
                cant_c = len(cuotas)
                monto_c = int(cuotas[0]['monto'])
                prox_venc = cuotas[0]['vencimiento']
                
                ticket.append(f"TOTAL CUOTAS: {cant_c}")
                ticket.append(f"IMP. CUOTA:   ₲{monto_c:,}".replace(',', '.'))
                try:
                    d_venc = datetime.datetime.strptime(prox_venc, "%Y-%m-%d").strftime("%d/%m/%Y")
                    ticket.append(f"PROX. VENC.:  {d_venc}")
                except:
                    ticket.append(f"PROX. VENC.:  {prox_venc}")
            
        ticket.append("")
        ticket.append("¡Gracias por su compra!".center(ancho))
        ticket.append(doble_linea)
        ticket.append("\n\n\n\n")
        
        return "\n".join(ticket)

    @staticmethod
    def generar_texto_recibo_cobro(datos_pago, config_negocio, ancho=32):
        """
        Genera una cadena de texto para un recibo de cobro de cuenta corriente.
        """
        linea = "-" * ancho
        doble_linea = "=" * ancho
        
        # --- CABECERA ---
        nombre = config_negocio.get('negocio_nombre', 'MODASOFT POS').upper()
        dir = config_negocio.get('negocio_direccion', '')
        tel = config_negocio.get('negocio_telefono', '')
        
        ticket = []
        ticket.append(nombre.center(ancho))
        if dir: ticket.append(dir.center(ancho))
        if tel: ticket.append(f"Tel: {tel}".center(ancho))
        ticket.append(doble_linea)
        
        ticket.append("RECIBO DE PAGO".center(ancho))
        ticket.append(linea)
        
        # --- INFO PAGO ---
        ticket.append(f"RECIBO NRO: {str(datos_pago['id']).zfill(6)}")
        ticket.append(f"FECHA: {datos_pago['fecha']}")
        ticket.append(f"CLIENTE: {datos_pago['cliente'][:ancho-9]}")
        ticket.append(linea)
        
        # --- DETALLE ECONOMICO ---
        ticket.append("DETALLE DEL MOVIMIENTO")
        ticket.append(linea)
        
        deuda_ant = f"DEUDA ANTERIOR: ₲{int(datos_pago['deuda_anterior']):,}".replace(',', '.')
        pago_str = f"PAGO RECIBIDO:  ₲{int(datos_pago['monto_pagado']):,}".replace(',', '.')
        saldo_str = f"SALDO ACTUAL:   ₲{int(datos_pago['deuda_actual']):,}".replace(',', '.')
        
        ticket.append(deuda_ant.rjust(ancho))
        ticket.append(pago_str.rjust(ancho))
        ticket.append(linea)
        ticket.append(saldo_str.rjust(ancho))
        
        if datos_pago.get('nota'):
            ticket.append(linea)
            ticket.append(f"NOTA: {datos_pago['nota']}")
            
        ticket.append("")
        ticket.append("¡Gracias por su pago!".center(ancho))
        ticket.append(doble_linea)
        ticket.append("\n\n\n\n")
        
        return "\n".join(ticket)

class TicketDialog(ft.AlertDialog):
    def __init__(self, page: ft.Page, datos, items=None, on_close=None, tipo="VENTA"):
        super().__init__()
        self.page_ref = page
        self.on_close = on_close
        self.config_negocio = database.obtener_config_texto()
        
        titulo_texto = "Previsualización de Ticket" if tipo == "VENTA" else "Previsualización de Recibo"
        self.title = ft.Row([
            ft.Icon(ft.Icons.RECEIPT_LONG, color=ft.Colors.CYAN_800),
            ft.Text(titulo_texto)
        ])
        
        if tipo == "VENTA":
            self.texto_ticket = TicketService.generar_texto_ticket(datos, items, self.config_negocio)
        else:
            self.texto_ticket = TicketService.generar_texto_recibo_cobro(datos, self.config_negocio)
        
        self.content = ft.Container(
            content=ft.Column([
                ft.Container(
                    content=ft.Text(
                        self.texto_ticket,
                        font_family="Courier New",
                        size=12,
                    ),
                    bgcolor=ft.Colors.YELLOW_50,
                    padding=20,
                    border=ft.border.all(1, ft.Colors.BLACK12),
                    border_radius=5,
                    width=300,
                )
            ], scroll=ft.ScrollMode.ALWAYS, height=400),
            width=350
        )
        
        self.actions = [
            ft.TextButton("CANCELAR", on_click=self.cerrar),
            ft.ElevatedButton(
                "IMPRIMIR",
                icon=ft.Icons.PRINT,
                bgcolor=ft.Colors.CYAN_800,
                color=ft.Colors.WHITE,
                on_click=self.imprimir
            )
        ]

    def cerrar(self, e):
        self.open = False
        self.page_ref.update()
        if self.on_close:
            self.on_close()

    def imprimir(self, e):
        try:
            printer_name = self.config_negocio.get('impresora_tickets', '')
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=".txt", mode="w", encoding="utf-8") as f:
                f.write(self.texto_ticket)
                temp_path = f.name
            
            if printer_name:
                # Usar PowerShell para enviar a una impresora específica
                import subprocess
                ps_cmd = f'Get-Content -Path "{temp_path}" -Raw | Out-Printer -Name "{printer_name}"'
                subprocess.run(["powershell", "-Command", ps_cmd], shell=True)
            else:
                # Usar impresora predeterminada
                os.startfile(temp_path, "print")
            
            self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"Enviando a {printer_name if printer_name else 'impresora predeterminada'}..."), bgcolor=ft.Colors.GREEN_700)
            self.page_ref.snack_bar.open = True
            
            self.cerrar(None)
        except Exception as ex:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"Error al imprimir: {str(ex)}"), bgcolor=ft.Colors.RED_600)
            self.page_ref.snack_bar.open = True
            self.page_ref.update()
