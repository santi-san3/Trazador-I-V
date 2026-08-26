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
        master.geometry("800x750")  # Aumentado un poco el alto
        master.resizable(True, True)
        master.configure(bg="#F0F0F0")

        self.ser = None
        self.data_store = []
        self.acquisition_active = False

        self.acquisition_start_time = None
        self.acquisition_end_time = None

        self.expected_keys = {
            "V_IN": "Tensión Entrada (V)",
            "I_IN": "Corriente Entrada (A)",
            "RAD": "Radiación (W/m²)",
            # "TEMP" ya no se espera obligatoriamente por serial
        }

        self.selected_port = tk.StringVar()
        self.selected_baudrate = tk.StringVar(value="9600")
        self.adc_read_delay = tk.StringVar(value="1000")
        self.pwm_step = tk.StringVar(value="5")

        # --- CAMBIO 1: Nueva variable para la temperatura editable ---
        self.user_temperature = tk.StringVar(value="25.0")

        self.radiation = None
        self.temperature = None
        self.radiation_logged = False
        self.temp_logged = False

        self.colors = {
            "primary": "#4CAF50",
            "secondary": "#2196F3",
            "background": "#F5F5F5",
            "surface": "#FFFFFF",
            "text_dark": "#333333",
            "text_light": "#FFFFFF",
            "accent": "#FFC107",
            "error": "#F44336",
            "success": "#8BC34A",
            "info": "#03A9F4",
            "mppt_header": "#3F51B5",
            "mppt_label": "#607D8B",
            "mppt_value": "#4CAF50",
        }

        self.setup_styles()
        self.setup_ui()

    def setup_styles(self):
        """Configura y mejora los estilos de los widgets ttk."""
        self.style = ttk.Style()

        try:
            self.style.theme_use("clam")
        except tk.TclError:
            print("El tema 'clam' no está disponible. Usando el tema por defecto.")
            self.style.theme_use("default")

        self.style.configure(
            "TFrame", background=self.colors["surface"], borderwidth=1, relief="flat"
        )
        self.style.configure(
            "TLabelFrame",
            background=self.colors["surface"],
            foreground=self.colors["text_dark"],
            font=("Segoe UI", 12, "bold"),
            padding=[10, 5, 10, 10],
            relief="flat",
        )
        self.style.configure(
            "TLabel",
            background=self.colors["surface"],
            foreground=self.colors["text_dark"],
            font=("Segoe UI", 10),
        )

        self.style.configure(
            "TButton",
            font=("Segoe UI", 10, "bold"),
            background=self.colors["primary"],
            foreground=self.colors["text_light"],
            padding=8,
            relief="flat",
            borderwidth=0,
            focusthickness=0,
        )

        self.style.map(
            "TButton",
            background=[
                ("active", self.colors["success"]),
                ("disabled", "#CCCCCC"),
                ("!disabled", self.colors["primary"]),
            ],
            foreground=[
                ("active", self.colors["text_light"]),
                ("disabled", "#888888"),
                ("!disabled", self.colors["text_light"]),
            ],
            relief=[("pressed", "sunken"), ("!pressed", "flat")],
        )

        self.style.configure(
            "TEntry",
            font=("Segoe UI", 10),
            fieldbackground=self.colors["background"],
            foreground=self.colors["text_dark"],
            borderwidth=1,
            relief="solid",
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
        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", self.colors["background"])],
            selectbackground=[("readonly", self.colors["background"])],
            selectforeground=[("readonly", self.colors["text_dark"])],
        )

        self.style.configure(
            "Horizontal.TProgressbar",
            background=self.colors["primary"],
            troughcolor=self.colors["background"],
            thickness=15,
            borderwidth=0,
            relief="flat",
        )

        self.master.option_add("*Text.background", self.colors["background"])
        self.master.option_add("*Text.foreground", self.colors["text_dark"])
        self.master.option_add("*Text.font", "Consolas 9")

        self.style.configure(
            "MPPT.Header.TLabel",
            font=("Segoe UI", 22, "bold"),
            foreground=self.colors["mppt_header"],
            background=self.colors["surface"],
            padding=[0, 10, 0, 10],
        )
        self.style.configure(
            "MPPT.TLabel",
            font=("Segoe UI", 14, "bold"),
            foreground=self.colors["mppt_label"],
            background=self.colors["surface"],
            padding=[0, 5, 0, 5],
        )
        self.style.configure(
            "MPPT.Value.TLabel",
            font=("Segoe UI", 16, "bold"),
            foreground=self.colors["mppt_value"],
            background=self.colors["surface"],
            padding=[0, 5, 0, 5],
        )

    def setup_ui(self):
        main_frame = ttk.Frame(self.master, padding="15 15 15 15")
        main_frame.pack(expand=True, fill="both")

        connection_frame = ttk.LabelFrame(main_frame, text="Configuración de Conexión")
        connection_frame.pack(pady=10, padx=10, fill="x")
        connection_frame.grid_columnconfigure(1, weight=1)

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
        parameters_frame.grid_columnconfigure(
            0, weight=1
        )  # Ajustar para etiquetas de radiación/temperatura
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

        # Labels para mostrar radiación y temperatura
        self.radiation_label = ttk.Label(parameters_frame, text="Radiación: N/A")
        self.radiation_label.grid(row=2, column=0, padx=5, pady=2, sticky="w")

        self.temperature_label = ttk.Label(parameters_frame, text="Temperatura: N/A")
        self.temperature_label.grid(row=2, column=1, padx=5, pady=2, sticky="w")

        controls_frame = ttk.LabelFrame(main_frame, text="Control de Adquisición")
        controls_frame.pack(pady=10, padx=10, fill="x")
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

    def parse_and_store_data(self, line):
        cleaned_line = line.replace("\x00", "").replace("\r", "")
        data_dict = {}
        parts = cleaned_line.split(",")

        for part in parts:
            if ":" in part:
                key, value_str = part.split(":", 1)
                try:
                    data_dict[key.strip()] = float(value_str.strip())
                except ValueError:
                    return

        # Solo procesamos Radiación si viene del STM32
        if "RAD" in data_dict and not self.radiation_logged:
            self.radiation = data_dict["RAD"]
            self.radiation_label.config(text=f"Radiación: {self.radiation:.2f} W/m²")
            self.radiation_logged = True

        # --- CAMBIO 3: Ignoramos 'TEMP' si viene por serial para usar el valor manual ---
        # Si quieres que el STM32 NO mande temperatura, lo ideal es modificar el código de C.
        # Aquí simplemente priorizaremos el campo de texto al guardar.

        if "V_IN" in data_dict and "I_IN" in data_dict:
            v_in = data_dict["V_IN"]
            i_in = data_dict["I_IN"]
            self.data_store.append((v_in, i_in, v_in * i_in))

    def save_data(self):
        """Modificado para capturar la temperatura del Entry."""
        if not self.data_store:
            messagebox.showwarning("Advertencia", "No hay datos.")
            return

        # Intentar validar la temperatura manual antes de guardar
        try:
            temp_final = float(self.user_temperature.get())
        except ValueError:
            messagebox.showerror("Error", "La temperatura debe ser un número válido.")
            return

        base_filename = f"adquisicion_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # 1. Guardar Curva
        df_curve = pd.DataFrame(
            self.data_store,
            columns=["Tensión Entrada (V)", "Corriente Entrada (A)", "Potencia (W)"],
        )
        curve_filename = filedialog.asksaveasfilename(
            defaultextension=".csv", initialfile=f"{base_filename}_curva.csv"
        )

        if curve_filename:
            df_curve.to_csv(curve_filename, index=False)

            # 2. Guardar Condiciones (Usando el valor manual)
            total_duration = "N/A"
            if self.acquisition_start_time and self.acquisition_end_time:
                total_duration = (
                    f"{self.acquisition_end_time - self.acquisition_start_time:.2f}"
                )

            data_unica = {
                "Fecha_Hora": [datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
                "Radiacion (W/m²)": [
                    self.radiation if self.radiation is not None else "N/A"
                ],
                "Temperatura (°C)": [temp_final],  # <-- Aquí usamos el valor del Entry
                "Retardo ADC (ms)": [self.adc_read_delay.get()],
                "Paso PWM": [self.pwm_step.get()],
                "Tiempo Total (s)": [total_duration],
            }
            df_unica = pd.DataFrame(data_unica)
            unica_filename = filedialog.asksaveasfilename(
                defaultextension=".csv", initialfile=f"{base_filename}_condiciones.csv"
            )

            if path_unica := unica_filename:
                df_unica.to_csv(path_unica, index=False)
                messagebox.showinfo("Éxito", "Datos guardados correctamente.")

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

            # Resetear datos de radiación y temperatura, y tiempos al desconectar
            self.radiation = None
            self.temperature = None
            self.radiation_logged = False
            self.temp_logged = False
            self.radiation_label.config(text="Radiación: N/A")
            self.temperature_label.config(text="Temperatura: N/A")
            self.acquisition_start_time = None
            self.acquisition_end_time = None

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

        # Resetear banderas de radiación/temperatura y registrar tiempo de inicio de adquisición
        self.radiation_logged = False
        self.temp_logged = False
        self.acquisition_start_time = time.time()
        self.acquisition_end_time = None  # Asegurar que se resetea

        self.progress_bar.start(10)
        self.update_log("Enviando comando para iniciar adquisición de datos...")
        self.ser.write(b"3")

        self.master.after(100, self.read_serial_data)

    def stop_acquisition(self):
        """Detiene la adquisición de datos."""
        if self.acquisition_active:
            self.acquisition_active = False
            self.update_log("Adquisición de datos detenida por el usuario.")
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
                print(f"DEBUG - Raw line (repr): {repr(line)}")

                if line:
                    if line == "Adquisicion Finalizada":
                        self.update_log("STM32 ha terminado de procesar los datos.")
                        self.acquisition_active = False
                        self.finish_acquisition_process()
                        return
                    elif line == "Adquisicion Iniciada":
                        self.update_log(f"Mensaje del STM32: '{line}'")
                        continue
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
            self.master.after(100, self.read_serial_data)

    def parse_and_store_data(self, line):
        """
        Analiza una línea de datos y almacena V/I y los datos de radiación/temperatura.
        """
        cleaned_line = line.replace("\x00", "").replace("\r", "")
        data_dict = {}

        parts = cleaned_line.split(",")

        for part in parts:
            if ":" in part:
                key, value_str = part.split(":", 1)
                try:
                    data_dict[key.strip()] = float(value_str.strip())
                except ValueError:
                    self.update_log(
                        f"Advertencia: No se pudo convertir '{value_str}' a número para la clave '{key}'."
                    )
                    return
            else:
                self.update_log(
                    f"Advertencia: Formato de par clave:valor incorrecto en '{part}'."
                )
                return

        # Registrar Radiación y Temperatura solo la primera vez si se reciben
        if "RAD" in data_dict and not self.radiation_logged:
            self.radiation = data_dict["RAD"]
            self.radiation_label.config(text=f"Radiación: {self.radiation:.2f} W/m²")
            self.radiation_logged = True

        if "TEMP" in data_dict and not self.temp_logged:
            self.temperature = data_dict["TEMP"]
            self.temperature_label.config(
                text=f"Temperatura: {self.temperature:.2f} °C"
            )
            self.temp_logged = True

        # Asegurarse de que las claves de tensión y corriente estén presentes para guardar en data_store
        if "V_IN" in data_dict and "I_IN" in data_dict:
            try:
                v_in = data_dict["V_IN"]
                i_in = data_dict["I_IN"]
                power = v_in * i_in

                self.data_store.append((v_in, i_in, power))

            except KeyError as e:
                self.update_log(
                    f"Error: Falta la clave esperada '{e}' en los datos recibidos: '{cleaned_line}'"
                )
                return
            except Exception as e:
                self.update_log(
                    f"Error inesperado al procesar datos: '{cleaned_line}' - {e}"
                )
        elif (
            "RAD" not in data_dict and "TEMP" not in data_dict
        ):  # Evitar log duplicado para RAD/TEMP
            self.update_log(
                f"Formato de datos no reconocido o incompleto: '{cleaned_line}' (Faltan claves esperadas V_IN/I_IN)"
            )

    def finish_acquisition_process(self):
        """Llamado cuando la adquisición ha terminado."""
        self.progress_bar.stop()
        self.update_log("Proceso de adquisición finalizado.")
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.adc_delay_entry.config(state="normal")
        self.pwm_step_entry.config(state="normal")

        # Registrar tiempo de finalización de adquisición
        self.acquisition_end_time = time.time()

        if self.data_store:
            self.save_button.config(state=tk.NORMAL)
            self.plot_button.config(state=tk.NORMAL)
            self.display_mppt_results()
        else:
            self.update_log("No se adquirieron datos durante esta sesión.")

    def plot_data(self, df=None):
        """Grafica las curvas I-V y P-V de los datos adquiridos."""
        if df is None:
            if not self.data_store:
                messagebox.showwarning("Advertencia", "No hay datos para graficar.")
                return
            df = pd.DataFrame(
                self.data_store,
                columns=[
                    "Tensión Entrada (V)",
                    "Corriente Entrada (A)",
                    "Potencia (W)",
                ],
            )

        if df.empty:
            messagebox.showwarning(
                "Advertencia", "El DataFrame está vacío, no hay datos para graficar."
            )
            return

        # Usar un estilo de matplotlib moderno
        plt.style.use("seaborn-v0_8-darkgrid")

        # Crear la figura y los dos subplots
        fig, axes = plt.subplots(nrows=2, ncols=1, figsize=(8, 10), sharex=False)
        fig.suptitle("Curvas I-V y P-V del Panel Solar", fontsize=16, weight="bold")

        # --- Gráfico 1: Corriente vs. Tensión (Curva I-V) ---
        ax1 = axes[0]
        ax1.plot(
            df["Tensión Entrada (V)"],
            df["Corriente Entrada (A)"],
            color="#007BFF",  # Azul
            linewidth=2.5,
            marker="o",
            markersize=5,
            label="Curva I-V",
        )
        ax1.set_title(
            "Curva Corriente vs. Tensión (I-V)",
            fontsize=14,
            loc="center",
            color=self.colors["text_dark"],
        )
        ax1.set_xlabel("Tensión (V)", fontsize=11)
        ax1.set_ylabel("Corriente (A)", fontsize=11)
        ax1.grid(True, linestyle=":", alpha=0.6)
        ax1.legend(loc="upper right", fontsize=10)
        ax1.tick_params(axis="both", which="major", labelsize=9)

        # --- Gráfico 2: Potencia vs. Tensión (Curva P-V) ---
        ax2 = axes[1]
        ax2.plot(
            df["Tensión Entrada (V)"],
            df["Potencia (W)"],
            color="#28A745",  # Verde
            linewidth=2.5,
            marker="o",
            markersize=5,
            label="Curva P-V",
        )
        ax2.set_title(
            "Curva Potencia vs. Tensión (P-V)",
            fontsize=14,
            loc="center",
            color=self.colors["text_dark"],
        )
        ax2.set_xlabel("Tensión (V)", fontsize=11)
        ax2.set_ylabel("Potencia (W)", fontsize=11)
        ax2.grid(True, linestyle=":", alpha=0.6)
        ax2.legend(loc="upper right", fontsize=10)
        ax2.tick_params(axis="both", which="major", labelsize=9)

        plt.tight_layout(rect=[0, 0.03, 1, 0.96])
        plt.show()

    def display_mppt_results(self):
        """
        Calcula y muestra la Máxima Potencia (MPPT) y sus valores de V/I
        en una ventana emergente.
        """
        if not self.data_store:
            self.update_log("No hay datos para calcular el MPPT.")
            return

        df = pd.DataFrame(
            self.data_store,
            columns=["Tensión Entrada (V)", "Corriente Entrada (A)", "Potencia (W)"],
        )

        mppt_row = df.loc[df["Potencia (W)"].idxmax()]

        max_power = mppt_row["Potencia (W)"]
        voltage_at_mppt = mppt_row["Tensión Entrada (V)"]
        current_at_mppt = mppt_row["Corriente Entrada (A)"]

        mppt_window = tk.Toplevel(self.master)
        mppt_window.title("⚡ MPPT Encontrado ⚡")
        mppt_window.geometry("550x350")
        mppt_window.resizable(False, False)
        mppt_window.grab_set()
        mppt_window.configure(bg=self.colors["surface"])

        main_frame = ttk.Frame(mppt_window, padding="25 25 25 25", style="TFrame")
        main_frame.pack(expand=True, fill="both")

        for i in range(5):
            main_frame.grid_rowconfigure(i, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=1)

        ttk.Label(main_frame, text="RESULTADOS MPPT", style="MPPT.Header.TLabel").grid(
            row=0, column=0, columnspan=2, pady=(0, 20)
        )

        data_labels = [
            ("Potencia Máxima:", f"{max_power:.2f} W"),
            ("Tensión Entrada (V) en MPPT:", f"{voltage_at_mppt:.2f} V"),
            ("Corriente Entrada (A) en MPPT:", f"{current_at_mppt:.2f} A"),
        ]

        for i, (label_text, value_text) in enumerate(data_labels):
            ttk.Label(main_frame, text=label_text, style="MPPT.TLabel").grid(
                row=i + 1, column=0, sticky="e", padx=15, pady=5
            )
            ttk.Label(main_frame, text=value_text, style="MPPT.Value.TLabel").grid(
                row=i + 1, column=1, sticky="w", padx=15, pady=5
            )

        close_button = ttk.Button(
            main_frame, text="Cerrar", command=mppt_window.destroy, width=20
        )
        close_button.grid(
            row=len(data_labels) + 1, column=0, columnspan=2, pady=(20, 0)
        )

        self.update_log("Resultados MPPT mostrados.")


# Para ejecutar:
if __name__ == "__main__":
    root = tk.Tk()
    app = STM32GUI(root)
    root.mainloop()
