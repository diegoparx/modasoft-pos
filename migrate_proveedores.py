import sqlite3

def migrate():
    print("Migrando base de datos para Proveedores...")
    conn = sqlite3.connect("tienda_ropa.db")
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS proveedores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            contacto_vendedor TEXT,
            telefono TEXT,
            email TEXT,
            direccion TEXT,
            ciudad TEXT,
            rubro TEXT,
            observaciones TEXT
        )
    """)
    
    conn.commit()
    conn.close()
    print("Tabla 'proveedores' asegurada.")

if __name__ == "__main__":
    migrate()
