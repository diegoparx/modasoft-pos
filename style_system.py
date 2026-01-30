import flet as ft

class StyleSystem:
    # --- COLORES PRIMARIOS ---
    PRIMARY = ft.Colors.CYAN_800
    PRIMARY_LIGHT = ft.Colors.CYAN_100
    PRIMARY_DARK = ft.Colors.CYAN_900
    
    SECONDARY = ft.Colors.BLUE_GREY_800
    ACCENT = ft.Colors.AMBER_600
    
    # --- SEMÁNTICOS ---
    SUCCESS = ft.Colors.GREEN_700
    ERROR = ft.Colors.RED_700
    WARNING = ft.Colors.ORANGE_700
    INFO = ft.Colors.BLUE_700
    
    # --- SUPERFICIES ---
    BG_LIGHT = ft.Colors.CYAN_50
    BG_DARK = ft.Colors.BLUE_GREY_900
    SURFACE_LIGHT = ft.Colors.WHITE
    SURFACE_DARK = ft.Colors.BLUE_GREY_800
    
    # --- TEXTO ---
    TEXT_MAIN_LIGHT = ft.Colors.BLUE_GREY_900
    TEXT_MAIN_DARK = ft.Colors.CYAN_50
    TEXT_DIM_LIGHT = ft.Colors.BLUE_GREY_400
    TEXT_DIM_DARK = ft.Colors.CYAN_200
    
    # --- EFECTOS ---
    SHADOW_BASIC = ft.BoxShadow(
        blur_radius=10,
        color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK),
        spread_radius=1
    )
    
    GLASS_EFFECT = {
        "bgcolor": ft.Colors.with_opacity(0.7, ft.Colors.WHITE),
        "blur": 10,
        "border": ft.border.all(1, ft.Colors.with_opacity(0.2, ft.Colors.WHITE))
    }

    @staticmethod
    def get_main_button(text, icon=None, color=PRIMARY, on_click=None, **kwargs):
        return ft.ElevatedButton(
            content=ft.Row([
                ft.Icon(icon, size=20) if icon else ft.Container(),
                ft.Text(text, weight="bold")
            ], alignment="center", spacing=10) if icon else ft.Text(text, weight="bold"),
            style=ft.ButtonStyle(
                color=ft.Colors.WHITE,
                bgcolor=color,
                shape=ft.RoundedRectangleBorder(radius=10),
                padding=20
            ),
            on_click=on_click,
            **kwargs
        )

    @staticmethod
    def get_card_container(content, padding=15):
        return ft.Container(
            content=content,
            padding=padding,
            bgcolor=ft.Colors.WHITE,
            border_radius=15,
            shadow=StyleSystem.SHADOW_BASIC
        )
