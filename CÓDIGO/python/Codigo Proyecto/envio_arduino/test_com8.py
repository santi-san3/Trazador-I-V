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
        master.geometry("800x700")  # Aumenta el tamaño inicial para más espacio
        master.resizable(True, True)
        master.configure(bg="#F0F0F0")  # Color de fondo general de la ventana

        self.ser = None
        self.data_store = []
        self.acquisition_active = False

        self.expected_keys = {
            "V_IN": "Tensión Entrada (V)",
            "I_IN": "Corriente Entrada (A)",
            "V_OUT": "Radiación (W/m²)",
            "I_OUT": "Temperatura (°C)",
        }
        self.df_columns = list(self.expected_keys.values()) + ["Potencia (W)"]

        self.selected_port = tk.StringVar()
        self.selected_baudrate = tk.StringVar(
            value="9600"
        )  # Baudrate más común para velocidad

        self.adc_read_delay = tk.StringVar(value="1000")  # Reducir retardo por defecto
        self.pwm_step = tk.StringVar(value="5")

        # --- Paleta de Colores Mejorada ---
        self.colors = {
            "primary": "#4CAF50",  # Verde vibrante (para acciones principales)
            "secondary": "#2196F3",  # Azul (para elementos secundarios)
            "background": "#F5F5F5",  # Gris muy claro
            "surface": "#FFFFFF",  # Blanco puro (para frames/paneles)
            "text_dark": "#333333",  # Texto oscuro casi negro
            "text_light": "#FFFFFF",  # Texto blanco
            "accent": "#FFC107",  # Amarillo anaranjado (para resaltado)
            "error": "#F44336",  # Rojo (para errores)
            "success": "#8BC34A",  # Verde claro (para éxito)
            "info": "#03A9F4",  # Azul cielo (para información)
            "mppt_header": "#3F51B5",  # Azul índigo para encabezado MPPT
            "mppt_label": "#607D8B",  # Gris azulado para etiquetas MPPT
            "mppt_value": "#4CAF50",  # Verde primario para valores MPPT
        }

        self.setup_styles()
        self.setup_ui()

    def setup_styles(self):
        """Configura y mejora los estilos de los widgets ttk."""
        self.style = ttk.Style()

        # Establecer el tema base (si tu sistema lo soporta, puede variar)
        # Puedes probar 'clam', 'alt', 'default', 'classic', 'vista', 'xpnative'
        # 'clam' suele ser un buen punto de partida para personalización.
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            print("El tema 'clam' no está disponible. Usando el tema por defecto.")
            self.style.theme_use("default")

        # --- Estilos Globales para Frames y Labels ---
        self.style.configure(
            "TFrame", background=self.colors["surface"], borderwidth=1, relief="flat"
        )
        self.style.configure(
            "TLabelFrame",
            background=self.colors["surface"],
            foreground=self.colors["text_dark"],
            font=("Segoe UI", 12, "bold"),
            padding=[10, 5, 10, 10],  # Relleno superior, derecho, inferior, izquierdo
            relief="flat",
        )
        self.style.configure(
            "TLabel",
            background=self.colors["surface"],
            foreground=self.colors["text_dark"],
            font=("Segoe UI", 10),
        )

        # --- Botones ---
        self.style.configure(
            "TButton",
            font=("Segoe UI", 10, "bold"),
            background=self.colors["primary"],
            foreground=self.colors["text_light"],
            padding=8,
            relief="flat",  # Borde plano
            borderwidth=0,  # Sin borde visual por defecto
            focusthickness=0,  # Sin borde de foco
        )
        # Mapeo de estados para los botones
        self.style.map(
            "TButton",
            background=[
                (
                    "active",
                    self.colors["success"],
                ),  # Color al pasar el ratón (más claro)
                ("disabled", "#CCCCCC"),  # Gris para deshabilitado
                ("!disabled", self.colors["primary"]),
            ],
            foreground=[
                ("active", self.colors["text_light"]),
                ("disabled", "#888888"),
                ("!disabled", self.colors["text_light"]),
            ],
            relief=[
                ("pressed", "sunken"),
                ("!pressed", "flat"),
            ],  # Efecto de hundimiento al presionar
        )

        # --- Entradas de Texto (Entry) y ComboBox ---
        self.style.configure(
            "TEntry",
            font=("Segoe UI", 10),
            fieldbackground=self.colors["background"],
            foreground=self.colors["text_dark"],
            borderwidth=1,
            relief="solid",  # Borde sólido sutil
            padding=5,
        )
        self.style.configure(
            "TCombobox",
            font=("Segoe UI", 10),
            fieldbackground=self.colors["background"],
            foreground=self.colors["text_dark"],
            borderwidth=1,
            relief="solid",
            padding=5,
        )
        # Fondo del dropdown del combobox
        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", self.colors["background"])],
            selectbackground=[("readonly", self.colors["background"])],
            selectforeground=[("readonly", self.colors["text_dark"])],
        )

        # --- Barras de Progreso ---
        self.style.configure(
            "Horizontal.TProgressbar",
            background=self.colors["primary"],
            troughcolor=self.colors["background"],
            thickness=15,  # Un poco más gruesa
            borderwidth=0,
            relief="flat",
        )

        # --- Área de Log (Text Widget) ---
        self.master.option_add("*Text.background", self.colors["background"])
        self.master.option_add("*Text.foreground", self.colors["text_dark"])
        self.master.option_add(
            "*Text.font", "Consolas 9"
        )  # Fuente monoespaciada para logs

        # --- Estilos Específicos para MPPT ---
        self.style.configure(
            "MPPT.Header.TLabel",
            font=("Segoe UI", 22, "bold"),  # Más grande y audaz
            foreground=self.colors["mppt_header"],  # Azul índigo
            background=self.colors["surface"],
            padding=[0, 10, 0, 10],
        )
        self.style.configure(
            "MPPT.TLabel",
            font=("Segoe UI", 14, "bold"),  # Menos grande, pero audaz
            foreground=self.colors["mppt_label"],  # Gris azulado
            background=self.colors["surface"],
            padding=[0, 5, 0, 5],
        )
        self.style.configure(
            "MPPT.Value.TLabel",
            font=("Segoe UI", 16, "bold"),  # Un poco más grande que la etiqueta
            foreground=self.colors["mppt_value"],  # Verde primario
            background=self.colors["surface"],
            padding=[0, 5, 0, 5],
        )

    def setup_ui(self):
        # Usamos ttk.Frame para aprovechar los estilos
        main_frame = ttk.Frame(self.master, padding="15 15 15 15")
        main_frame.pack(expand=True, fill="both")

        connection_frame = ttk.LabelFrame(main_frame, text="Configuración de Conexión")
        connection_frame.pack(pady=10, padx=10, fill="x")
        connection_frame.grid_columnconfigure(
            1, weight=1
        )  # Permite que el combobox se expanda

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

        self.refresh_button = ttk.Button(
            connection_frame, text="Refrescar Puertos", command=self.refresh_ports
        )
        self.refresh_button.grid(row=0, column=2, padx=5, pady=5)
        # El efecto hover ya está manejado por el mapeo de estilos TButton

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

        parameters_frame = ttk.LabelFrame(main_frame, text="Parámetros de Adquisición")
        parameters_frame.pack(pady=5, padx=10, fill="x")
        parameters_frame.grid_columnconfigure(1, weight=1)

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

        controls_frame = ttk.LabelFrame(main_frame, text="Control de Adquisición")
        controls_frame.pack(pady=10, padx=10, fill="x")
        # Asegurarse de que los botones se distribuyan uniformemente
        controls_frame.grid_columnconfigure(0, weight=1)
        controls_frame.grid_columnconfigure(1, weight=1)
        controls_frame.grid_columnconfigure(2, weight=1)
        controls_frame.grid_columnconfigure(3, weight=1)

        self.start_button = ttk.Button(
            controls_frame,
            text="Iniciar Adquisición",
            command=self.start_acquisition,
            state=tk.DISABLED,
        )
        self.start_button.grid(row=0, column=0, padx=5, pady=5, sticky="ew")

        self.stop_button = ttk.Button(
            controls_frame,
            text="Detener Adquisición",
            command=self.stop_acquisition,
            state=tk.DISABLED,
        )
        self.stop_button.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        self.save_button = ttk.Button(
            controls_frame,
            text="Guardar Datos",
            command=self.save_data,
            state=tk.DISABLED,
        )
        self.save_button.grid(row=0, column=2, padx=5, pady=5, sticky="ew")

        self.plot_button = ttk.Button(
            controls_frame,
            text="Graficar Datos",
            command=self.plot_data,
            state=tk.DISABLED,
        )
        self.plot_button.grid(row=0, column=3, padx=5, pady=5, sticky="ew")

        self.progress_bar = ttk.Progressbar(
            main_frame, orient="horizontal", length=200, mode="indeterminate"
        )
        self.progress_bar.pack(pady=5, padx=10, fill="x")

        self.log_frame = ttk.LabelFrame(main_frame, text="Mensajes del Sistema")
        self.log_frame.pack(pady=10, padx=10, fill="both", expand=True)

        # El widget Text no es ttk, por lo que su estilo se establece con master.option_add
        self.log_text = tk.Text(
            self.log_frame,
            height=8,
            state="disabled",
            wrap="word",
            bg=self.colors["background"],
            fg=self.colors["text_dark"],
            font=("Consolas", 9),
            relief="flat",
            borderwidth=0,
        )
        self.log_text.pack(fill="both", expand=True, padx=5, pady=5)
        self.log_scrollbar = ttk.Scrollbar(self.log_frame, command=self.log_text.yview)
        self.log_scrollbar.pack(side="right", fill="y")
        self.log_text.config(yscrollcommand=self.log_scrollbar.set)

        self.update_log("Bienvenido a la interfaz de adquisición de datos STM32.")

    # --- Métodos de la clase (mantienen su lógica, solo el estilo de la UI es afectado) ---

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
                # Send '1' to STM32 to signal GUI is ready
                self.ser.write(b"1")
                # Wait for '2' from STM32 as acknowledgment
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
                self.stop_acquisition()  # Ensure acquisition is stopped before closing serial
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

        plt.style.use("seaborn-v0_8-darkgrid")  # Un estilo de matplotlib moderno
        fig, axes = plt.subplots(
            nrows=5, ncols=1, figsize=(10, 15), sharex=True
        )  # Usa subplots para mejor control
        fig.suptitle("Adquisición de Datos del Sistema", fontsize=16, weight="bold")

        # Colores para las líneas de los gráficos
        plot_colors = {
            "Tensión Entrada (V)": "#007BFF",  # Azul
            "Corriente Entrada (A)": "#DC3545",  # Rojo
            "Radiación (W/m²)": "#6F42C1",  # Púrpura
            "Temperatura (°C)": "#FD7E14",  # Naranja
            "Potencia (W)": "#28A745",  # Verde
        }

        # Iterar sobre cada gráfico
        for i, col_name in enumerate(self.df_columns):
            if col_name == "Potencia (W)":  # La potencia es la última
                ax = axes[4]  # Usar el último subplot
            elif col_name == "Tensión Entrada (V)":
                ax = axes[0]
            elif col_name == "Corriente Entrada (A)":
                ax = axes[1]
            elif col_name == "Radiación (W/m²)":
                ax = axes[2]
            elif col_name == "Temperatura (°C)":
                ax = axes[3]
            else:
                continue  # Saltar si hay alguna columna no esperada

            ax.plot(
                df.index,
                df[col_name],
                label=col_name,
                color=plot_colors.get(col_name, "gray"),
                linewidth=1.8,
            )
            ax.set_title(
                col_name, fontsize=12, loc="left", color=self.colors["text_dark"]
            )  # Título a la izquierda
            ax.set_ylabel(
                col_name.split("(")[-1].replace(")", ""), fontsize=10
            )  # Solo la unidad
            ax.grid(True, linestyle=":", alpha=0.6)
            ax.legend(loc="upper right", fontsize=9)
            ax.tick_params(axis="both", which="major", labelsize=9)

        axes[-1].set_xlabel(
            "Muestra de Dato", fontsize=11
        )  # Eje X solo en el último subplot

        plt.tight_layout(
            rect=[0, 0.03, 1, 0.96]
        )  # Ajusta el layout para el título general
        plt.show()

    def display_mppt_results(self):
        """
        Calcula y muestra la Máxima Potencia (MPPT) y sus valores de V/I/R/T
        en una ventana emergente con estilos mejorados.
        """
        if not self.data_store:
            self.update_log("No hay datos para calcular el MPPT.")
            return

        df = pd.DataFrame(
            self.data_store,
            columns=self.df_columns,
        )

        mppt_row = df.loc[df["Potencia (W)"].idxmax()]

        max_power = mppt_row["Potencia (W)"]
        voltage_at_mppt = mppt_row["Tensión Entrada (V)"]
        current_at_mppt = mppt_row["Corriente Entrada (A)"]
        radiation_at_mppt = mppt_row["Radiación (W/m²)"]
        temperature_at_mppt = mppt_row["Temperatura (°C)"]

        mppt_window = tk.Toplevel(self.master)
        mppt_window.title("⚡ MPPT Encontrado ⚡")
        mppt_window.geometry("550x450")  # Un poco más grande para espacio y padding
        mppt_window.resizable(False, False)
        mppt_window.grab_set()
        mppt_window.configure(bg=self.colors["surface"])  # Fondo de la ventana

        # Frame principal con padding y fondo
        main_frame = ttk.Frame(mppt_window, padding="25 25 25 25", style="TFrame")
        main_frame.pack(expand=True, fill="both")

        # Configurar grid para centrado y espaciado uniforme
        for i in range(7):  # 6 filas de contenido + 1 para el botón
            main_frame.grid_rowconfigure(i, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=1)

        # Encabezado con estilo "MPPT.Header.TLabel"
        ttk.Label(main_frame, text="RESULTADOS MPPT", style="MPPT.Header.TLabel").grid(
            row=0, column=0, columnspan=2, pady=(0, 20)
        )  # Más padding inferior

        # Labels de resultados con estilos mejorados
        data_labels = [
            ("Potencia Máxima:", f"{max_power:.2f} W"),
            ("Tensión Entrada (V) en MPPT:", f"{voltage_at_mppt:.2f} V"),
            ("Corriente Entrada (A) en MPPT:", f"{current_at_mppt:.2f} A"),
            ("Radiación (W/m²) en MPPT:", f"{radiation_at_mppt:.2f} W/m²"),
            ("Temperatura (°C) en MPPT:", f"{temperature_at_mppt:.2f} °C"),
        ]

        for i, (label_text, value_text) in enumerate(data_labels):
            ttk.Label(main_frame, text=label_text, style="MPPT.TLabel").grid(
                row=i + 1, column=0, sticky="e", padx=15, pady=5  # Aumentar padx
            )
            ttk.Label(main_frame, text=value_text, style="MPPT.Value.TLabel").grid(
                row=i + 1, column=1, sticky="w", padx=15, pady=5  # Aumentar padx
            )

        # Botón para cerrar
        close_button = ttk.Button(
            main_frame, text="Cerrar", command=mppt_window.destroy
        )
        close_button.grid(
            row=6, column=0, columnspan=2, pady=(25, 0), sticky="ew", padx=50
        )  # Más padding y ancho completo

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
