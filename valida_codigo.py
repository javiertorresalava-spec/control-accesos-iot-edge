import psycopg2

def validar_codigo(codigo):

    conexion = psycopg2.connect(
        host="localhost",
        database="controlaccesos",
        user="capstone",
        password="capstone123"
    )

    cursor = conexion.cursor()

    # código permanente

    cursor.execute("""
        SELECT id,
               nombre,
               vivienda_id
        FROM usuarios
        WHERE codigo_permanente = %s
    """, (codigo,))

    usuario = cursor.fetchone()

    if usuario:

        conexion.close()

        return {
            "valido": True,
            "tipo": "residente",
            "nombre": usuario[1],
            "vivienda_id": usuario[2]
        }

    # código temporal

    cursor.execute("""
        SELECT id,
               vivienda_id
        FROM codigos_temporales
        WHERE codigo = %s
        AND utilizado = false
        AND fecha_expiracion > NOW()
    """, (codigo,))

    temporal = cursor.fetchone()

    if temporal:

        cursor.execute("""
            UPDATE codigos_temporales
            SET utilizado = true
            WHERE id = %s
        """, (temporal[0],))

        conexion.commit()

        conexion.close()

        return {
            "valido": True,
            "tipo": "visitante",
            "vivienda_id": temporal[1]
        }

    conexion.close()

    return {
        "valido": False
    }
