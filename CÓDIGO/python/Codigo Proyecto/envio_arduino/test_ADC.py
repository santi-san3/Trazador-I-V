import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import serial
import serial.tools.list_ports
import time
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import re


class STM32GUI:
    def __init__(self, master):
        self.master = master
        master.title("Adquisición de Datos STM32")
        master.geometry("600x650")  # Aumenta el tamaño para acomodar el nuevo gráfico
        master.resizable(True, True)

        self.ser = None
        self.data_store = []
        self.acquisition_active = False

        # Definir las claves esperadas y sus nombres de columna
        self.expected_keys = {
            "V_IN": "Tensión Entrada (V)",
            "I_IN": "Corriente Entrada (A)",
            "V_OUT": "Radiación (W/m²)",  # Asumo V_OUT es Radiación
            "I_OUT": "Temperatura (°C)",  # Asumo I_OUT es Temperatura
        }
        # Lista de nombres de columnas para el DataFrame, en el orden deseado
        self.df_columns = list(self.expected_keys.values()) + ["Potencia (W)"]

        self.selected_port = tk.StringVar()
        self.selected_baudrate = tk.StringVar(value="9600")

        self.adc_read_delay = tk.StringVar(value="1000")
        self.pwm_step = tk.StringVar(value="5")

        self.style = ttk.Style()
        self.style.configure("TButton", font=("Helvetica", 10), padding=8)
        self.style.map(
            "TButton",
            background=[
                ("active", "#e0e0e0"),
                ("!disabled", "#f0f0f0"),
            ],
            foreground=[("active", "black"), ("!disabled", "black")],
        )
        # --- Nuevo estilo para la visualización del MPPT ---
        self.style.configure(
            "MPPT.TLabel", font=("Helvetica", 16, "bold"), foreground="navy"
        )
        self.style.configure(
            "MPPT.Value.TLabel", font=("Helvetica", 18, "bold"), foreground="darkgreen"
        )
        self.style.configure(
            "MPPT.Header.TLabel", font=("Helvetica", 20, "bold"), foreground="darkred"
        )

        self.setup_ui()

    def setup_ui(self):
        connection_frame = ttk.LabelFrame(self.master, text="Configuración de Conexión")
        connection_frame.pack(pady=10, padx=10, fill="x")

        ttk.Label(connection_frame, text="Puerto Serial:").grid(
            row=0, column=0, padx=5, pady=5, sticky="w"
        )
        self.port_combobox = ttk.Combobox(
            connection_frame, textvariable=self.selected_port, state="readonly"
        )
        self.port_combobox.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        self.port_combobox["values"] = self.get_available_ports()
        if self.port_combobox["values"]:
            self.port_combobox.set(self.port_combobox["values"][0])
        connection_frame.grid_columnconfigure(1, weight=1)

        self.refresh_button = ttk.Button(
            connection_frame, text="Refrescar Puertos", command=self.refresh_ports
        )
        self.refresh_button.grid(row=0, column=2, padx=5, pady=5)
        self.add_button_hover_effect(self.refresh_button)

        ttk.Label(connection_frame, text="Baudrate:").grid(
            row=1, column=0, padx=5, pady=5, sticky="w"
        )
        self.baudrate_entry = ttk.Entry(
            connection_frame, textvariable=self.selected_baudrate
        )
        self.baudrate_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        self.connect_button = ttk.Button(
            connection_frame, text="Conectar", command=self.connect_device
        )
        self.connect_button.grid(row=2, column=0, columnspan=3, pady=10)
        self.add_button_hover_effect(self.connect_button)

        parameters_frame = ttk.LabelFrame(self.master, text="Parámetros de Adquisición")
        parameters_frame.pack(pady=5, padx=10, fill="x")

        ttk.Label(parameters_frame, text="Retardo ADC (ms):").grid(
            row=0, column=0, padx=5, pady=5, sticky="w"
        )
        self.adc_delay_entry = ttk.Entry(
            parameters_frame, textvariable=self.adc_read_delay
        )
        self.adc_delay_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        ttk.Label(parameters_frame, text="Paso PWM:").grid(
            row=1, column=0, padx=5, pady=5, sticky="w"
        )
        self.pwm_step_entry = ttk.Entry(parameters_frame, textvariable=self.pwm_step)
        self.pwm_step_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        parameters_frame.grid_columnconfigure(1, weight=1)

        controls_frame = ttk.LabelFrame(self.master, text="Control de Adquisición")
        controls_frame.pack(pady=10, padx=10, fill="x")

        self.start_button = ttk.Button(
            controls_frame,
            text="Iniciar Adquisición",
            command=self.start_acquisition,
            state=tk.DISABLED,
        )
        self.start_button.grid(row=0, column=0, padx=10, pady=5)
        self.add_button_hover_effect(self.start_button)

        self.stop_button = ttk.Button(
            controls_frame,
            text="Detener Adquisición",
            command=self.stop_acquisition,
            state=tk.DISABLED,
        )
        self.stop_button.grid(row=0, column=1, padx=10, pady=5)
        self.add_button_hover_effect(self.stop_button)

        self.save_button = ttk.Button(
            controls_frame,
            text="Guardar Datos",
            command=self.save_data,
            state=tk.DISABLED,
        )
        self.save_button.grid(row=0, column=2, padx=10, pady=5)
        self.add_button_hover_effect(self.save_button)

        self.plot_button = ttk.Button(
            controls_frame,
            text="Graficar Datos",
            command=self.plot_data,
            state=tk.DISABLED,
        )
        self.plot_button.grid(row=0, column=3, padx=10, pady=5)
        self.add_button_hover_effect(self.plot_button)

        self.progress_bar = ttk.Progressbar(
            self.master, orient="horizontal", length=200, mode="indeterminate"
        )
        self.progress_bar.pack(pady=5, padx=10, fill="x")

        self.log_frame = ttk.LabelFrame(self.master, text="Mensajes del Sistema")
        self.log_frame.pack(pady=10, padx=10, fill="both", expand=True)

        self.log_text = tk.Text(
            self.log_frame, height=10, state="disabled", wrap="word"
        )
        self.log_text.pack(fill="both", expand=True, padx=5, pady=5)
        self.log_scrollbar = ttk.Scrollbar(self.log_frame, command=self.log_text.yview)
        self.log_scrollbar.pack(side="right", fill="y")
        self.log_text.config(yscrollcommand=self.log_scrollbar.set)

        self.update_log("Bienvenido a la interfaz de adquisición de datos STM32.")

    def add_button_hover_effect(self, button):
        """Agrega un efecto de cambio de color al pasar el ratón sobre el botón."""
        original_bg = self.style.lookup(
            button.winfo_class(), "background", default="SystemButtonFace"
        )
        hover_bg = "#d0d0d0"

        def on_enter(event):
            if button["state"] == tk.NORMAL:
                button.config(style="Active.TButton")
                button.config(background=hover_bg)

        def on_leave(event):
            if button["state"] == tk.NORMAL:
                button.config(style="TButton")
                button.config(background=original_bg)

        button.bind("<Enter>", on_enter)
        button.bind("<Leave>", on_leave)

        def on_click(event):
            if button["state"] == tk.NORMAL:
                button.config(background="#a0a0a0")
                self.master.after(100, lambda: button.config(background=hover_bg))

        button.bind("<Button-1>", on_click)

    def update_log(self, message):
        """Actualiza el área de texto de los mensajes."""
        self.log_text.config(state="normal")
        self.log_text.insert(
            tk.END, f"[{datetime.now().strftime('%H:%M:%S')}] {message}\n"
        )
        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")

    def get_available_ports(self):
        """Retorna una lista de puertos seriales disponibles."""
        ports = serial.tools.list_ports.comports()
        return [p.device for p in ports]

    def refresh_ports(self):
        """Refresca la lista de puertos en el combobox."""
        current_selection = self.selected_port.get()
        new_ports = self.get_available_ports()
        self.port_combobox["values"] = new_ports
        if new_ports:
            if current_selection in new_ports:
                self.port_combobox.set(current_selection)
            else:
                self.port_combobox.set(new_ports[0])
        else:
            self.port_combobox.set("")
        self.update_log("Lista de puertos actualizada.")

    def connect_device(self):
        """Intenta conectar con la placa STM32."""
        if self.ser and self.ser.is_open:
            self.update_log("Ya hay una conexión activa. Desconecta primero.")
            return

        port = self.selected_port.get()
        try:
            baudrate = int(self.selected_baudrate.get())
        except ValueError:
            messagebox.showerror(
                "Error de Baudrate", "El baudrate debe ser un número entero válido."
            )
            return

        if not port:
            messagebox.showwarning(
                "Advertencia", "Por favor, selecciona un puerto serial."
            )
            return

        self.update_log(f"Intentando conectar a {port} @ {baudrate}...")
        try:
            self.ser = serial.Serial(port, baudrate, timeout=1)

            time.sleep(2)

            if self.ser.is_open:
                self.update_log(f"Conectado al puerto {port}.")
                self.ser.write(b"1")
                response = self.ser.read_until(b"2")
                if b"2" in response:
                    self.update_log("STM32 está encendido y listo.")
                    self.connect_button.config(
                        text="Desconectar", command=self.disconnect_device
                    )
                    self.start_button.config(state=tk.NORMAL)
                    self.port_combobox.config(state="disabled")
                    self.baudrate_entry.config(state="disabled")
                    self.refresh_button.config(state=tk.DISABLED)
                    self.adc_delay_entry.config(state="normal")
                    self.pwm_step_entry.config(state="normal")
                else:
                    self.update_log(
                        "STM32 no respondió al comando de verificación ('2'). Cerrando conexión."
                    )
                    self.ser.close()
                    self.ser = None
                    messagebox.showwarning(
                        "Conexión Fallida",
                        "STM32 no respondió adecuadamente. Verifica la conexión y el código del microcontrolador.",
                    )
            else:
                self.update_log(f"No se pudo abrir el puerto {port}.")
                messagebox.showerror(
                    "Error de Conexión", f"No se pudo abrir el puerto {port}."
                )
        except serial.SerialException as e:
            self.update_log(f"Error al conectar: {e}")
            messagebox.showerror("Error de Conexión", f"Error al conectar: {e}")
        except Exception as e:
            self.update_log(f"Ocurrió un error inesperado al conectar: {e}")
            messagebox.showerror("Error", f"Error inesperado: {e}")

    def disconnect_device(self):
        """Desconecta el dispositivo serial."""
        if self.ser and self.ser.is_open:
            if self.acquisition_active:
                self.stop_acquisition()
            self.ser.close()
            self.ser = None
            self.update_log("Conexión serial cerrada.")
            self.connect_button.config(text="Conectar", command=self.connect_device)
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.DISABLED)
            self.save_button.config(state=tk.DISABLED)
            self.plot_button.config(state=tk.DISABLED)
            self.port_combobox.config(state="readonly")
            self.baudrate_entry.config(state="normal")
            self.refresh_button.config(state=tk.NORMAL)
            self.adc_delay_entry.config(state="normal")
            self.pwm_step_entry.config(state="normal")
        else:
            self.update_log("No hay conexión activa para desconectar.")

    def send_parameter(self, prefix, value):
        """Sends a parameter to STM32 and waits for ACK."""
        command = f"{prefix}{value}\n".encode("utf-8")
        self.ser.write(command)
        self.update_log(f"Enviado: {command.decode().strip()}")
        response = self.ser.readline().decode("utf-8").strip()
        self.update_log(f"Respuesta STM32: {response}")
        return response == f"{prefix}_OK"

    def start_acquisition(self):
        """Inicia el proceso de adquisición de datos en el STM32."""
        if not self.ser or not self.ser.is_open:
            messagebox.showwarning(
                "Advertencia", "No hay conexión con el STM32. Conéctate primero."
            )
            return
        if self.acquisition_active:
            self.update_log("La adquisición ya está en curso.")
            return

        try:
            delay = int(self.adc_read_delay.get())
            step = int(self.pwm_step.get())
            if delay < 0 or step <= 0:
                messagebox.showerror(
                    "Error de Parámetro", "Retardo ADC y Paso PWM deben ser positivos."
                )
                return
        except ValueError:
            messagebox.showerror(
                "Error de Parámetro",
                "Retardo ADC y Paso PWM deben ser números enteros válidos.",
            )
            return

        self.update_log("Enviando parámetros al STM32...")
        if not self.send_parameter("D", delay):
            messagebox.showerror(
                "Error de Comunicación", "Fallo al configurar ADC Read Delay."
            )
            self.update_log("Fallo al configurar ADC Read Delay.")
            return
        if not self.send_parameter("P", step):
            messagebox.showerror(
                "Error de Comunicación", "Fallo al configurar PWM Step."
            )
            self.update_log("Fallo al configurar PWM Step.")
            return

        self.update_log("Parámetros configurados correctamente en STM32.")

        self.data_store = []
        self.acquisition_active = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.save_button.config(state=tk.DISABLED)
        self.plot_button.config(state=tk.DISABLED)
        self.adc_delay_entry.config(state="disabled")
        self.pwm_step_entry.config(state="disabled")

        self.progress_bar.start(10)
        self.update_log("Enviando comando para iniciar adquisición de datos...")
        self.ser.write(b"3")

        self.master.after(100, self.read_serial_data)

    def stop_acquisition(self):
        """Detiene la adquisición de datos."""
        if self.acquisition_active:
            self.acquisition_active = False
            self.update_log("Adquisición de datos detenida por el usuario.")
            # Considerar enviar un comando 'X' al STM32 para que detenga su ciclo si es necesario
            # self.ser.write(b'X')
            self.finish_acquisition_process()
        else:
            self.update_log("La adquisición no está activa.")

    def read_serial_data(self):
        """Lee datos del puerto serial de forma no bloqueante."""
        if not self.acquisition_active:
            return

        try:
            while self.ser.in_waiting > 0:
                line = self.ser.readline().decode("utf-8").strip()
                print(f"DEBUG - Raw line (repr): {repr(line)}")  # Muy útil para depurar

                if line:  # Asegurarse de que la línea no esté vacía después de strip
                    if line == "4":
                        self.update_log("STM32 ha terminado de procesar los datos.")
                        self.acquisition_active = False
                        self.finish_acquisition_process()
                        return  # Salir del bucle y de la función
                    elif line == "Adquisicion Iniciada":
                        self.update_log(f"Mensaje del STM32: '{line}'")
                        continue  # Continuar leyendo la siguiente línea
                    else:
                        self.parse_and_store_data(line)
        except serial.SerialException as e:
            self.update_log(f"Error de lectura serial: {e}")
            self.acquisition_active = False
            self.finish_acquisition_process()
        except Exception as e:
            self.update_log(f"Error inesperado durante la lectura: {e}")
            self.acquisition_active = False
            self.finish_acquisition_process()

        if self.acquisition_active:
            # Planifica la siguiente llamada a read_serial_data
            self.master.after(100, self.read_serial_data)

    def parse_and_store_data(self, line):
        """
        Parses a data line where values are prefixed with their names (e.g., "V_IN:X.XX,...").
        It expects specific keys to be present for storage.
        """
        cleaned_line = line.replace("\x00", "").replace("\r", "")
        data_dict = {}

        # Divide la línea por comas para obtener los pares clave:valor
        parts = cleaned_line.split(",")

        for part in parts:
            # Divide cada parte por el primer ':'
            if ":" in part:
                key, value_str = part.split(":", 1)
                try:
                    # Intenta convertir el valor a float
                    data_dict[key.strip()] = float(value_str.strip())
                except ValueError:
                    self.update_log(
                        f"Advertencia: No se pudo convertir '{value_str}' a número para la clave '{key}'."
                    )
                    return  # No procesar esta línea si hay un error de conversión
            else:
                self.update_log(
                    f"Advertencia: Formato de par clave:valor incorrecto en '{part}'."
                )
                return  # No procesar esta línea si el formato es incorrecto

        # Asegurarse de que todas las claves esperadas estén presentes
        # Y que V_IN y I_IN existan para calcular la potencia
        if (
            all(key in data_dict for key in self.expected_keys)
            and "V_IN" in data_dict
            and "I_IN" in data_dict
        ):
            try:
                v_in = data_dict["V_IN"]
                i_in = data_dict["I_IN"]
                radiation = data_dict["V_OUT"]  # Mapeado de V_OUT a Radiación
                temperature = data_dict["I_OUT"]  # Mapeado de I_OUT a Temperatura

                power = v_in * i_in  # Potencia de entrada

                # Almacenar en el orden de las columnas esperadas
                # Asegúrate de que el orden aquí coincide con self.df_columns
                self.data_store.append((v_in, i_in, radiation, temperature, power))

            except KeyError as e:
                self.update_log(
                    f"Error: Falta la clave esperada '{e}' en los datos recibidos: '{cleaned_line}'"
                )
            except Exception as e:
                self.update_log(
                    f"Error inesperado al procesar datos: '{cleaned_line}' - {e}"
                )
        else:
            self.update_log(
                f"Formato de datos no reconocido o incompleto: '{cleaned_line}' (Faltan claves esperadas)"
            )

    def finish_acquisition_process(self):
        """Llamado cuando la adquisición ha terminado (ya sea por STM32 o por usuario)."""
        self.progress_bar.stop()
        self.update_log("Proceso de adquisición finalizado.")
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.adc_delay_entry.config(state="normal")
        self.pwm_step_entry.config(state="normal")

        if self.data_store:
            self.save_button.config(state=tk.NORMAL)
            self.plot_button.config(state=tk.NORMAL)
            # --- NUEVO: Mostrar el MPPT al finalizar la adquisición ---
            self.display_mppt_results()
        else:
            self.update_log("No se adquirieron datos durante esta sesión.")

    def save_data(self):
        """Guarda los datos en un archivo CSV."""
        if not self.data_store:
            messagebox.showwarning("Advertencia", "No hay datos para guardar.")
            return

        df = pd.DataFrame(
            self.data_store,
            columns=self.df_columns,  # Usa las columnas definidas en __init__
        )
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Archivos CSV", "*.csv"), ("Todos los archivos", "*.*")],
            initialfile=f"datos_adquisicion_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        )
        if filename:
            try:
                df.to_csv(filename, index=False)
                self.update_log(f"Datos guardados exitosamente en {filename}")
                messagebox.showinfo(
                    "Guardar Datos", f"Datos guardados exitosamente en {filename}"
                )
            except Exception as e:
                self.update_log(f"Error al guardar los datos: {e}")
                messagebox.showerror(
                    "Error al Guardar", f"Error al guardar los datos: {e}"
                )

    def plot_data(self, df=None):
        """Grafica los datos de tensión, corriente, radiación y potencia."""
        if df is None:
            if not self.data_store:
                messagebox.showwarning("Advertencia", "No hay datos para graficar.")
                return
            df = pd.DataFrame(
                self.data_store,
                columns=self.df_columns,  # Usa las columnas definidas en __init__
            )

        if df.empty:
            messagebox.showwarning(
                "Advertencia", "El DataFrame está vacío, no hay datos para graficar."
            )
            return

        plt.figure(figsize=(10, 12))  # Aumenta el tamaño de la figura para 5 subplots

        # Tensión Entrada
        plt.subplot(5, 1, 1)  # Cambia a 5 subplots
        plt.plot(
            df.index,
            df["Tensión Entrada (V)"],
            label="Tensión Entrada (V)",
            color="blue",
            linewidth=1.5,
        )
        plt.title("Tensión de Entrada Adquirida", fontsize=14)
        plt.xlabel("Muestra", fontsize=10)
        plt.ylabel("Tensión (V)", fontsize=10)
        plt.grid(True, linestyle="--", alpha=0.7)
        plt.legend()
        plt.xticks(fontsize=8)
        plt.yticks(fontsize=8)

        # Corriente Entrada
        plt.subplot(5, 1, 2)  # Cambia a 5 subplots
        plt.plot(
            df.index,
            df["Corriente Entrada (A)"],
            label="Corriente Entrada (A)",
            color="red",
            linewidth=1.5,
        )
        plt.title("Corriente de Entrada Adquirida", fontsize=14)
        plt.xlabel("Muestra", fontsize=10)
        plt.ylabel("Corriente (A)", fontsize=10)
        plt.grid(True, linestyle="--", alpha=0.7)
        plt.legend()
        plt.xticks(fontsize=8)
        plt.yticks(fontsize=8)

        # Radiación (mapeado de V_OUT)
        plt.subplot(5, 1, 3)
        plt.plot(
            df.index,
            df["Radiación (W/m²)"],
            label="Radiación (W/m²)",
            color="purple",
            linewidth=1.5,
        )
        plt.title("Radiación Adquirida (V_OUT)", fontsize=14)
        plt.xlabel("Muestra", fontsize=10)
        plt.ylabel("Radiación (W/m²)", fontsize=10)
        plt.grid(True, linestyle="--", alpha=0.7)
        plt.legend()
        plt.xticks(fontsize=8)
        plt.yticks(fontsize=8)

        # Temperatura (mapeado de I_OUT)
        plt.subplot(5, 1, 4)
        plt.plot(
            df.index,
            df["Temperatura (°C)"],
            label="Temperatura (°C)",
            color="orange",
            linewidth=1.5,
        )
        plt.title("Temperatura Adquirida (I_OUT)", fontsize=14)
        plt.xlabel("Muestra", fontsize=10)
        plt.ylabel("Temperatura (°C)", fontsize=10)
        plt.grid(True, linestyle="--", alpha=0.7)
        plt.legend()
        plt.xticks(fontsize=8)
        plt.yticks(fontsize=8)

        # Potencia (calculada de V_IN * I_IN)
        plt.subplot(5, 1, 5)
        plt.plot(
            df.index,
            df["Potencia (W)"],
            label="Potencia (W)",
            color="green",
            linewidth=1.5,
        )
        plt.title("Potencia de Entrada Calculada", fontsize=14)
        plt.xlabel("Muestra", fontsize=10)
        plt.ylabel("Potencia (W)", fontsize=10)
        plt.grid(True, linestyle="--", alpha=0.7)
        plt.legend()
        plt.xticks(fontsize=8)
        plt.yticks(fontsize=8)

        plt.tight_layout(pad=3.0)
        plt.show()

    def display_mppt_results(self):
        """
        Calcula y muestra la Máxima Potencia (MPPT) y sus valores de V/I/R/T
        en una ventana emergente.
        """
        if not self.data_store:
            self.update_log("No hay datos para calcular el MPPT.")
            return

        df = pd.DataFrame(
            self.data_store,
            columns=self.df_columns,  # Usa las columnas definidas en __init__
        )

        # Encuentra la fila con la máxima potencia
        mppt_row = df.loc[df["Potencia (W)"].idxmax()]

        max_power = mppt_row["Potencia (W)"]
        voltage_at_mppt = mppt_row["Tensión Entrada (V)"]
        current_at_mppt = mppt_row["Corriente Entrada (A)"]
        radiation_at_mppt = mppt_row["Radiación (W/m²)"]
        temperature_at_mppt = mppt_row["Temperatura (°C)"]

        # Crear una nueva ventana Toplevel
        mppt_window = tk.Toplevel(self.master)
        mppt_window.title("⚡ MPPT Encontrado ⚡")
        mppt_window.geometry("500x400")  # Aumenta el tamaño para la temperatura
        mppt_window.resizable(False, False)
        mppt_window.grab_set()  # Hacer que esta ventana sea modal

        # Frame principal para centrar contenido
        main_frame = ttk.Frame(mppt_window, padding="20 20 20 20")
        main_frame.pack(expand=True, fill="both")
        main_frame.grid_rowconfigure(0, weight=1)
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_rowconfigure(2, weight=1)
        main_frame.grid_rowconfigure(3, weight=1)
        main_frame.grid_rowconfigure(4, weight=1)
        main_frame.grid_rowconfigure(5, weight=1)  # Nueva fila para temperatura
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=1)

        ttk.Label(
            main_frame, text="Valor MPPT de ensayo", style="MPPT.Header.TLabel"
        ).grid(row=0, column=0, columnspan=2, pady=10)

        # Potencia Máxima
        ttk.Label(main_frame, text="Potencia Máxima:", style="MPPT.TLabel").grid(
            row=1, column=0, sticky="e", padx=5, pady=5
        )
        ttk.Label(
            main_frame, text=f"{max_power:.2f} W", style="MPPT.Value.TLabel"
        ).grid(row=1, column=1, sticky="w", padx=15, pady=5)

        # Tensión en MPPT
        ttk.Label(
            main_frame, text="Tensión Entrada (V) en MPPT:", style="MPPT.TLabel"
        ).grid(row=2, column=0, sticky="e", padx=5, pady=5)
        ttk.Label(
            main_frame, text=f"{voltage_at_mppt:.2f} V", style="MPPT.Value.TLabel"
        ).grid(row=2, column=1, sticky="w", padx=15, pady=5)

        # Corriente en MPPT
        ttk.Label(
            main_frame, text="Corriente Entrada (A) en MPPT:", style="MPPT.TLabel"
        ).grid(row=3, column=0, sticky="e", padx=5, pady=5)
        ttk.Label(
            main_frame, text=f"{current_at_mppt:.2f} A", style="MPPT.Value.TLabel"
        ).grid(row=3, column=1, sticky="w", padx=15, pady=5)

        # Radiación en MPPT
        ttk.Label(
            main_frame, text="Radiación (W/m²) en MPPT:", style="MPPT.TLabel"
        ).grid(row=4, column=0, sticky="e", padx=5, pady=5)
        ttk.Label(
            main_frame, text=f"{radiation_at_mppt:.2f} W/m²", style="MPPT.Value.TLabel"
        ).grid(row=4, column=1, sticky="w", padx=15, pady=5)

        # Temperatura en MPPT (Nueva etiqueta)
        ttk.Label(
            main_frame, text="Temperatura (°C) en MPPT:", style="MPPT.TLabel"
        ).grid(row=5, column=0, sticky="e", padx=5, pady=5)
        ttk.Label(
            main_frame, text=f"{temperature_at_mppt:.2f} °C", style="MPPT.Value.TLabel"
        ).grid(row=5, column=1, sticky="w", padx=15, pady=5)

        # Botón para cerrar
        close_button = ttk.Button(
            main_frame, text="Aceptar", command=mppt_window.destroy
        )
        close_button.grid(row=6, column=0, columnspan=2, pady=15)  # Ajusta la fila
        self.add_button_hover_effect(close_button)  # Agrega el efecto hover al botón

        self.update_log(
            f"MPPT encontrado: Pmax={max_power:.2f}W, V_in_MPPT={voltage_at_mppt:.2f}V, I_in_MPPT={current_at_mppt:.2f}A, Rad_MPPT={radiation_at_mppt:.2f}W/m², Temp_MPPT={temperature_at_mppt:.2f}°C"
        )

    def on_closing(self):
        """Maneja el evento de cierre de la ventana."""
        if messagebox.askokcancel("Salir", "¿Deseas cerrar la aplicación?"):
            self.disconnect_device()
            self.master.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = STM32GUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
