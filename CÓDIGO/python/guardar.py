import pandas as pd

# Crear un diccionario con datos de ejemplo
data = {
    "Nombre": ["Juan", "María", "Pedro"],
    "Edad": [25, 30, 22],
    "Ciudad": ["Madrid", "Barcelona", "Valencia"],
}

# Crear un DataFrame a partir del diccionario
df = pd.DataFrame(data)

# Guardar el DataFrame en un archivo Excel llamado "datos.xlsx"
df.to_excel("datos.xlsx", index=False)

# Imprimir un mensaje de éxito
print("Los datos se han guardado en el archivo datos.xlsx")
