import serial.tools.list_ports
import serial
import openpyxl
import matplotlib.pyplot as plt
import pandas as pd
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog
import os  # Necesario para interactuar con rutas de archivos

long = 30
vecV = [0.0] * long  # Inicia con 10 elementos, todos en cero
vecI = [0.0] * long
vecP = [0.0] * long
puerto_selec = ""

dato_rx = ""
datos = ""

# ventana principal
ventana = tk.Tk()
ventana.title("MPPT-soft")
ventana.geometry("275x200")
ventana.config(bg="black")
lista_puertos = tk.Listbox()
porcentaje = tk.Label(ventana, text="")


def guardar():
    wb = openpyxl.Workbook()
    hoja = wb.active
    hoja.title = "Valores"
    b1 = hoja.cell(row=1, column=1, value="Vp")
    b1 = hoja.cell(row=1, column=2, value="Ip")
    b1 = hoja.cell(row=1, column=3, value="P")
    for i in range(2, len(vecV)):
        b1 = hoja.cell(row=i, column=1, value=vecV[i - 2])
        b1 = hoja.cell(row=i, column=2, value=vecI[i - 2])
        b1 = hoja.cell(row=i, column=3, value=vecP[i - 2])

    wb.save("productos.xlsx")
    messagebox.showinfo("Aviso", "Guardado correctamente.")
    print("Guardado")
    btn_guardar.place_forget()


def graficar():
    """
    Permite al usuario seleccionar un archivo Excel, lee los datos
    de las columnas 'Vp' y 'P' y genera un gráfico de Potencia vs. Tensión.
    Implementa la limpieza de duplicados y redondeo de valores.
    """
    # 1. Abrir diálogo para que el usuario seleccione el archivo
    filepath = filedialog.askopenfilename(
        defaultextension=".xlsx",
        filetypes=[("Archivos de Excel", "*.xlsx"), ("Todos los archivos", "*.*")],
        title="Seleccionar archivo de datos para graficar",
    )

    if not filepath:  # Si el usuario cancela el diálogo
        messagebox.showinfo("Cancelado", "Selección de archivo cancelada.")
        print("Selección de archivo cancelada por el usuario.")
        return

    # 2. Leer los datos del archivo Excel seleccionado y procesarlos
    try:
        # Usa pandas para leer el archivo Excel
        # sheet_name=0 indica la primera hoja del libro
        datos = pd.read_excel(filepath, sheet_name=0)

        # Verificar si las columnas necesarias existen
        if "Vp" not in datos.columns or "P" not in datos.columns:
            messagebox.showerror(
                "Error de Columnas",
                f"El archivo '{os.path.basename(filepath)}' no contiene las columnas 'Vp' y/o 'P'.",
            )
            print(f"Error: Columnas 'Vp' o 'P' no encontradas en {filepath}")
            return

        # 1. Eliminar filas duplicadas (mismo Vp y P)
        datos = datos.drop_duplicates(subset=["Vp", "P"])

        # 2. Redondear valores para evitar superposición (opcional, como en tu función original)
        datos["Vp"] = datos["Vp"].round(2)
        datos["P"] = datos["P"].round(2)

        # Extraer los datos para graficar
        v = datos["Vp"]
        p = datos["P"]

        if v.empty or p.empty:
            messagebox.showwarning(
                "Advertencia",
                "No hay datos válidos (después de la limpieza) para graficar en las columnas 'Vp' y 'P'.",
            )
            print("No hay datos válidos para graficar.")
            return

    except FileNotFoundError:
        messagebox.showerror(
            "Error de Archivo",
            f"El archivo '{os.path.basename(filepath)}' no se encontró.",
        )
        print(f"Error: Archivo no encontrado: {filepath}")
        return
    except Exception as e:
        messagebox.showerror(
            "Error de Lectura",
            f"No se pudo leer el archivo '{os.path.basename(filepath)}': {e}",
        )
        print(f"Error al leer el archivo: {e}")
        return

    # 3. Generar el gráfico (tu lógica de la función 'graficar' adaptada)
    try:
        fig, ax1 = plt.subplots(
            figsize=(10, 6)
        )  # Puedes ajustar el tamaño de la figura

        ax1.plot(v, p, color="#F08C08", linewidth=1.50)
        ax1.set_ylabel("Potencia [W]")
        ax1.set_xlabel("Tensión [Volt]")  # Cambiado a ax1.set_xlabel para consistencia
        ax1.set_title(
            f"Gráfico de Potencia vs. Tensión - {os.path.basename(filepath)}"
        )  # Título dinámico
        ax1.grid(True)  # Agregar cuadrícula

        plt.show()  # Muestra la ventana con la gráfica

        messagebox.showinfo("Gráfica Creada", "La gráfica de los datos se ha mostrado.")
        print("Gráfica mostrada correctamente.")

    except Exception as e:
        messagebox.showerror(
            "Error de Graficado", f"No se pudo generar la gráfica: {e}"
        )
        print(f"Error al graficar: {e}")


# --- Ejemplo de Uso ---
if __name__ == "__main__":
    # Necesitas inicializar Tkinter para que los diálogos funcionen correctamente
    # si ejecutas el script directamente.
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()  # Oculta la ventana principal de Tkinter

    print("Iniciando la función de graficado desde archivo...")

    root.destroy()  # Cierra la instancia de Tkinter


def listar_puertos():
    # lista de puertos COM disponibles
    lista_puertos.place(x=10, y=40, width=60, height=150)
    ports = list(serial.tools.list_ports.comports())
    if ports:
        for port in ports:
            lista_puertos.insert(tk.END, port.device)
    else:
        lista_puertos.insert(tk.END, "Sin puertos disponibles.")
    ventana.update()
    # lista para mostrar los puertos


def salir():
    ventana.destroy()


def iniciar():
    porcentaje.place(x=45, y=70, width=200, height=70)
    porcentaje.config(bg="black", fg="green", font=("Arial", 16))
    porc = 0
    porcentaje.config(text=f"Procesado: {porc:.2f}%")
    lista_puertos.place_forget()
    try:
        puerto_selec = lista_puertos.get(tk.ACTIVE)
        serialPort = serial.Serial(puerto_selec, 9600, timeout=1)
        print("Conectado")
    except:
        print("No se pudo conectar")

    chek = 1  # colocar en 1 para iniciar
    st = 0  # Colocar en 0 para iniciar
    if serialPort != "":
        while chek:
            if st == 0:
                mensaje = 2  # comienzo enviando 51 para reset
                # serialPort.write(mensaje.to_bytes(1, "big"))
                serialPort.write(mensaje)
                dato_rx = serialPort.readline().decode("utf-8").rstrip("\n")
                print(dato_rx)
                if dato_rx == "1":
                    mensaje = 2
                    serialPort.write(mensaje.to_bytes(1, "big"))
                    cont = 0
                    st = 1
            if st == 1:
                datos = serialPort.readline().decode("utf-8").rstrip("\n")
                print(datos)
                if datos == "A":
                    st = 2
                else:
                    div1 = datos.split(":")
                    if len(div1) == 2:
                        vecV[cont] = float(div1[0])
                        vecI[cont] = float(div1[1])
                        vecP[cont] = abs(vecV[cont] * vecI[cont])
                        potencia = f"{vecP[cont]:.2f}"
                        cont = cont + 1
                        print(cont)
                        porcentaje.config(text=f"Potencia: {potencia}")
                        ventana.update()
            if st == 2:
                st = 0
                cont = 0
                chek = 0
        porcentaje.place_forget()
        btn_guardar.place(x=85, y=70)
        ventana.update()
    else:
        print("Desconectado")


# Botón listar puertos
btn_listar = tk.Button(
    ventana,
    text="Puertos",
    command=listar_puertos,
    bg="green",
    fg="white",
    font=("Arial", 12),
)
btn_listar.place(x=5, y=5)

# Botón para conectar
btn_ejecutar = tk.Button(
    ventana,
    text="Ejecutar",
    command=iniciar,
    bg="blue",
    fg="white",
    font=("Arial", 12),
)
btn_ejecutar.place(x=75, y=5)

# Botón para graficar
btn_guardar = tk.Button(
    ventana,
    text="Guardar Datos",
    command=guardar,
    bg="blue",
    fg="white",
    font=("Arial", 12),
)


# Botón para graficar
btn_graficar = tk.Button(
    ventana,
    text="Graficar",
    command=graficar,
    bg="blue",
    fg="white",
    font=("Arial", 12),
)
btn_graficar.place(x=150, y=5)

# Botón para cerrar
btn_salir = tk.Button(
    ventana,
    text="Salir",
    command=salir,
    bg="red",
    fg="white",
    font=("Arial", 12),
)
btn_salir.place(x=225, y=5)

ventana.mainloop()
