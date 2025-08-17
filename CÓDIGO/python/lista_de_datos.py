# Las listas de datos nos sirven par asignar un conjunto de datos relacionados a un solo objeto
# por ejemplo podria crear una lista de datos de una persona y en la lista colocar
# caracteristicas, como el nombre, altura, edad, sexo, etc

# CREANDO UNA LISTA
persona = ["santi", 1.79, 27, "masculino"]

# ACCEDIENDO A TODA LA LISTA
print(persona)  # esto muestra la lista completa en consola

# ACCEDIENDO A UN SOLO ELEMENTO DE LA LISTA
print(
    "el nombre es" + persona[0]
)  # accede al elemento 0 de la lista, siempre se cuenta desde cero
print("la altura es es" + persona[1])  # accede al elemento 1 de la
print("la edad es" + persona[2])
print("el sexo es" + persona[3])
