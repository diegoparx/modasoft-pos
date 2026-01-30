import sqlite3

def migrate():
    print("Migrando base de datos...")
    conn = sqlite3.connect("tienda_ropa.db")
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gastos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            categoria TEXT,
            monto REAL,
            descripcion TEXT
        )
    """)
    
    conn.commit()
    conn.close()
    print("Tabla 'gastos' creada correctamente.")

if __name__ == "__main__":
    migrate()
