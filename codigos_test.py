import psycopg2

conexion = psycopg2.connect(
    host="localhost",
    database="controlaccesos",
    user="capstone",
    password="capstone123"
)

cursor = conexion.cursor()

cursor.execute("""
SELECT codigo,
       vivienda_id,
       utilizado
FROM codigos_temporales
ORDER BY id DESC
LIMIT 10
""")

for fila in cursor.fetchall():
    print(fila)

conexion.close()
