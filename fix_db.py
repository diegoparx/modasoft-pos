import sqlite3

def fix_db():
    print("Iniciando reparación de base de datos...")
    conn = sqlite3.connect("tienda_ropa.db")
    cursor = conn.cursor()

    # 1. Normalizar ATRIBUTOS (mapear duplicados por nombre al ID más bajo)
    cursor.execute("SELECT nombre, MIN(id) FROM atributos GROUP BY nombre HAVING COUNT(*) > 1")
    duplicados_attr = cursor.fetchall()
    print(f"Atributos duplicados encontrados: {len(duplicados_attr)}")
    for nombre, min_id in duplicados_attr:
        print(f"Fixing atributo: {nombre} -> ID {min_id}")
        cursor.execute("UPDATE atributo_valores SET atributo_id = ? WHERE atributo_id IN (SELECT id FROM atributos WHERE nombre = ? AND id != ?)", (min_id, nombre, min_id))
        cursor.execute("UPDATE categoria_atributos SET atributo_id = ? WHERE atributo_id IN (SELECT id FROM atributos WHERE nombre = ? AND id != ?)", (min_id, nombre, min_id))
        cursor.execute("UPDATE variante_atributos SET atributo_id = ? WHERE atributo_id IN (SELECT id FROM atributos WHERE nombre = ? AND id != ?)", (min_id, nombre, min_id))
        cursor.execute("DELETE FROM atributos WHERE nombre = ? AND id != ?", (nombre, min_id))

    # 2. Normalizar VALORES (mapear duplicados por atributo_id y valor al ID más bajo)
    cursor.execute("SELECT atributo_id, valor, MIN(id) FROM atributo_valores GROUP BY atributo_id, valor HAVING COUNT(*) > 1")
    duplicados_val = cursor.fetchall()
    print(f"Valores duplicados encontrados: {len(duplicados_val)}")
    for attr_id, valor, min_id in duplicados_val:
        # print(f"Fixing valor: {valor} (Attr {attr_id}) -> ID {min_id}")
        cursor.execute("UPDATE variante_atributos SET valor_id = ? WHERE valor_id IN (SELECT id FROM atributo_valores WHERE atributo_id = ? AND valor = ? AND id != ?)", (min_id, attr_id, valor, min_id))
        cursor.execute("DELETE FROM atributo_valores WHERE atributo_id = ? AND valor = ? AND id != ?", (attr_id, valor, min_id))

    # 3. Limpiar relaciones Categoría-Atributo duplicadas
    cursor.execute("SELECT COUNT(*) FROM categoria_atributos")
    total_cat_attr_before = cursor.fetchone()[0]
    cursor.execute("DELETE FROM categoria_atributos WHERE id NOT IN (SELECT MIN(id) FROM categoria_atributos GROUP BY categoria_id, atributo_id)")
    cursor.execute("SELECT COUNT(*) FROM categoria_atributos")
    total_cat_attr_after = cursor.fetchone()[0]
    print(f"Relaciones Categoría-Atributo limpiadas: {total_cat_attr_before - total_cat_attr_after}")

    conn.commit()
    conn.close()
    print("Reparación completada.")

if __name__ == "__main__":
    fix_db()
