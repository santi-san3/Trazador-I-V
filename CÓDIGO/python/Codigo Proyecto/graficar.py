import pandas as pd  # ¡Importar pandas!
import matplotlib.pyplot as plt
from tkinter import messagebox
from tkinter import filedialog
import os  # Necesario para interactuar con rutas de archivos


def graficar_desde_archivo():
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
    graficar_desde_archivo()

    root.destroy()  # Cierra la instancia de Tkinter
