from app.database.azure_storage import subir_imagen

print("Inicio")

url = subir_imagen(
    "/home/capstonejt/proyecto-capstone/fotos/visitante1.jpg",
    "visitante1.jpg"
)

print("URL:")
print(url)

print("Fin")
