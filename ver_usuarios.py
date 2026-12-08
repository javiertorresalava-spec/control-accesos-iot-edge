import psycopg2

conexion = psycopg2.connect(
    host="localhost",
    database="controlaccesos",
    user="capstone",
    password="capstone123"
)

cursor = conexion.cursor()

cursor.execute("""
SELECT id,
       nombre,
       codigo_permanente,
       vivienda_id
FROM usuarios
ORDER BY id
""")

for fila in cursor.fetchall():
    print(fila)

conexion.close()
