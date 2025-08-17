import openpyxl
from tkinter import messagebox
from tkinter import filedialog  # ¡Importa filedialog!
import os  # Necesario para verificar la existencia del archivo


def guardar_datos_a_excel(voltajes, corrientes, potencias, btn_guardar_widget=None):
    """
    Guarda los datos de voltaje, corriente y potencia en un archivo Excel.
    Pregunta al usuario por el nombre y la ubicación del archivo,
    y verifica si el archivo ya existe para evitar sobrescribir.

    Args:
        voltajes (list): Lista de valores de voltaje.
        corrientes (list): Lista de valores de corriente.
        potencias (list): Lista de valores de potencia.
        btn_guardar_widget (tkinter.Widget, optional): El widget del botón de guardar
                                                    a ocultar después de guardar.
                                                    Por defecto es None.
    """
    if not (voltajes and corrientes and potencias):
        messagebox.showwarning("Advertencia", "No hay datos para guardar.")
        print("No hay datos para guardar.")
        return

    if not (len(voltajes) == len(corrientes) == len(potencias)):
        messagebox.showerror(
            "Error",
            "Las listas de datos tienen longitudes diferentes. No se puede guardar.",
        )
        print("Error: Las listas de datos tienen longitudes diferentes.")
        return

    # --- Pide al usuario el nombre del archivo y la ubicación ---
    filename = filedialog.asksaveasfilename(
        defaultextension=".xlsx",  # Extensión por defecto si el usuario no la pone
        filetypes=[
            ("Archivos de Excel", "*.xlsx"),
            ("Todos los archivos", "*.*"),
        ],  # Filtros de tipos de archivo
        title="Guardar datos de medición como...",  # Título de la ventana de diálogo
    )

    if (
        not filename
    ):  # Si el usuario cancela el diálogo (cierra la ventana o presiona Cancelar)
        messagebox.showinfo("Cancelado", "Operación de guardado cancelada.")
        print("Guardado cancelado por el usuario.")
        return

    # --- Lógica para evitar sobrescribir el archivo ---
    # La función asksaveasfilename ya suele gestionar la advertencia de sobrescritura
    # en la mayoría de los sistemas operativos. Sin embargo, podemos añadir una
    # capa extra de seguridad si es necesario o un mensaje personalizado.
    # Por ejemplo, si quisiera añadir un contador al final del nombre:
    base, ext = os.path.splitext(
        filename
    )  # Separa el nombre base del archivo y su extensión
    counter = 1
    # Mantén el nombre original sugerido por el usuario si no existe
    final_filename = filename

    # Bucle para encontrar un nombre de archivo que no exista
    # Esto es útil si quieres un comportamiento de 'guardar como una copia'
    # en lugar de sobrescribir, o si el filedialog no maneja bien la advertencia.
    while os.path.exists(final_filename):
        response = messagebox.askyesnocancel(
            "Archivo ya existe",
            f"El archivo '{os.path.basename(final_filename)}' ya existe.\n"
            + "¿Desea sobrescribirlo?\n\n"
            + "Sí: Sobrescribir.\n"
            + "No: Intentar con un nuevo nombre (ej: nombre (1).xlsx).\n"
            + "Cancelar: Abortar guardado.",
        )

        if response is True:  # El usuario eligió sobrescribir
            break  # Sale del bucle y usa final_filename tal cual
        elif (
            response is False
        ):  # El usuario eligió no sobrescribir, generar nuevo nombre
            final_filename = f"{base} ({counter}){ext}"
            counter += 1
            # Reintentar el bucle con el nuevo nombre
        else:  # El usuario eligió Cancelar
            messagebox.showinfo("Guardado cancelado", "Operación de guardado abortada.")
            print("Guardado abortado por el usuario (archivo existente).")
            return  # Sale de la función

    # --- Resto del código de guardado (sin cambios significativos aquí) ---
    wb = openpyxl.Workbook()
    hoja = wb.active
    hoja.title = "Valores"

    hoja.cell(row=1, column=1, value="Vp")
    hoja.cell(row=1, column=2, value="Ip")
    hoja.cell(row=1, column=3, value="P")

    for i, (v, c, p) in enumerate(zip(voltajes, corrientes, potencias)):
        hoja.cell(row=i + 2, column=1, value=v)
        hoja.cell(row=i + 2, column=2, value=c)
        hoja.cell(row=i + 2, column=3, value=p)

    try:
        wb.save(final_filename)  # Usa el nombre de archivo final determinado
        messagebox.showinfo("Aviso", f"Guardado correctamente en '{final_filename}'.")
        print(f"Datos guardados en: {final_filename}")
        if btn_guardar_widget:
            btn_guardar_widget.place_forget()
    except Exception as e:
        messagebox.showerror("Error de Guardado", f"No se pudo guardar el archivo: {e}")
        print(f"Error al guardar: {e}")


# --- Ejemplo de uso (asegúrate de que tkinter esté inicializado si lo usas en una GUI) ---
if __name__ == "__main__":
    # Necesitas inicializar Tkinter para que los diálogos funcionen correctamente
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()  # Oculta la ventana principal de Tkinter

    ejemplo_vecV = [1.2, 2.3, 3.4, 4.5, 5.6]
    ejemplo_vecI = [0.1, 0.2, 0.3, 0.4, 0.5]
    ejemplo_vecP = [0.12, 0.46, 1.02, 1.80, 2.80]

    class MockButton:
        def place_forget(self):
            print("Botón de guardar ocultado.")

    mock_btn_guardar = MockButton()

    print("Intentando guardar datos...")
    guardar_datos_a_excel(
        ejemplo_vecV, ejemplo_vecI, ejemplo_vecP, btn_guardar_widget=mock_btn_guardar
    )

    # Puedes probar el comportamiento con un archivo que ya exista
    # Al ejecutar por segunda vez con el mismo nombre, verás la pregunta de sobrescritura.
    # También puedes crear un archivo vacío llamado "mis_datos_fotovoltaicos.xlsx"
    # en la misma carpeta para probar el comportamiento.

    root.destroy()  # Cierra la instancia de Tkinter
