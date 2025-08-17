texto1 = "Bienvenidos a esta instroduccion de programacion en python"
texto2 = "Bienvenidos a esta instroduccion de programacion en python"

# observar que se puede declarar de las dos maneras, con "" y ''

# Pregunto si alguna palabra esta dentro del texto

if "python" in texto1:  # pregunta si 'python' ESTA en el texto
    print("si")  # si la palabra esta en el texto imprime 'si'
else:  # caso contrario
    print("no")  # si la palabra no esta en el texto imprime 'no'


if "CUATRO" not in texto1:  # pregunta si 'python' NO ESTA en el texto
    print("correcto")  # si la palabra NO ESTA en el texto imprime 'correcto'
else:  # caso contrario
    print("incorrecto")  # si la palabra ESTA en el texto imprime 'incorrecto'
