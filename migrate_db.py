import sqlite3

def migrate():
    print("Starting migration...")
    conn = sqlite3.connect("tienda_ropa.db")
    cursor = conn.cursor()
    
    # Check existing columns
    cursor.execute("PRAGMA table_info(clientes)")
    existing_cols = [col[1] for col in cursor.fetchall()]
    print(f"Existing columns: {existing_cols}")
    
    columns_to_add = [
        ("ciudad", "TEXT"),
        ("direccion", "TEXT"),
        ("telefono", "TEXT"),
        ("email", "TEXT"),
        ("tipo_cliente", "TEXT DEFAULT 'Contado'"),
        ("limite_credito", "REAL DEFAULT 0")
    ]
    
    for col_name, col_def in columns_to_add:
        if col_name not in existing_cols:
            try:
                print(f"Adding column: {col_name}")
                cursor.execute(f"ALTER TABLE clientes ADD COLUMN {col_name} {col_def}")
            except Exception as e:
                print(f"Error adding {col_name}: {e}")
        else:
            print(f"Column {col_name} already exists.")
            
    conn.commit()
    conn.close()
    print("Migration finished.")

if __name__ == "__main__":
    migrate()
