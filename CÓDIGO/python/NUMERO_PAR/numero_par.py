# Número de ejemplo
numero = 43


# Función para determinar si un número es par
def es_par(n):
    return n % 2 == 0


# Verificar si el número es par
if es_par(numero):
    print(f"El número {numero} es par.")
else:
    print(f"El número {numero} no es par.")
