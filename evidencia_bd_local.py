import psycopg2

def guardar_evidencia_bd(
    usuario,
    tipo_usuario,
    url_foto,
    vivienda_id
):

    conexion = psycopg2.connect(
        host="localhost",
        database="controlaccesos",
        user="capstone",
        password="capstone123"
    )

    cursor = conexion.cursor()

    cursor.execute("""
        INSERT INTO historial_accesos
        (
            usuario,
            tipo_usuario,
            acceso,
            evidencia_foto,
            vivienda_id
        )
        VALUES
        (
            %s,
            %s,
            true,
            %s,
            %s
        )
    """,
    (
        usuario,
        tipo_usuario,
        url_foto,
        vivienda_id
    ))

    conexion.commit()
    conexion.close()

    print("📷 Evidencia registrada")
