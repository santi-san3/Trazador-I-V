import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import serial
import serial.tools.list_ports
import time
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import re  # <-- Asegúrate de que esta línea esté presente al inicio de tu archivo


class STM32GUI:
    def __init__(self, master):
        self.master = master
        master.title("Adquisición de Datos STM32")
        master.geometry("600x450")  # Ajustamos el tamaño para más espacio
        master.resizable(True, True)  # Permitir redimensionar la ventana

        self.ser = None
        self.data_store = []
        self.acquisition_active = False  # Bandera para controlar la adquisición

        # --- Variables de control ---
        self.selected_port = tk.StringVar()
        self.selected_baudrate = tk.StringVar(value="9600")  # Valor por defecto

        # --- Modificación: Nuevas variables para ADC_READ_DELAY y PWM_STEP ---
        self.adc_read_delay = tk.StringVar(value="1000")  # Default to 1000 ms
        self.pwm_step = tk.StringVar(value="5")  # Default to 5

        # --- Estilos para los botones animados ---
        self.style = ttk.Style()
        self.style.configure("TButton", font=("Helvetica", 10), padding=8)
        self.style.map(
            "TButton",
            background=[
                ("active", "#e0e0e0"),
                ("!disabled", "#f0f0f0"),
            ],  # Cambio de color al pasar el ratón
            foreground=[("active", "black"), ("!disabled", "black")],
        )

        # --- Configuración de la Interfaz ---
        self.setup_ui()

    def setup_ui(self):
        # Frame para la selección de puerto y baudrate
        connection_frame = ttk.LabelFrame(self.master, text="Configuración de Conexión")
        connection_frame.pack(pady=10, padx=10, fill="x")

        # Puerto Serial
        ttk.Label(connection_frame, text="Puerto Serial:").grid(
            row=0, column=0, padx=5, pady=5, sticky="w"
        )
        self.port_combobox = ttk.Combobox(
            connection_frame, textvariable=self.selected_port, state="readonly"
        )
        self.port_combobox.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        self.port_combobox["values"] = self.get_available_ports()
        if self.port_combobox["values"]:
            self.port_combobox.set(
                self.port_combobox["values"][0]
            )  # Seleccionar el primer puerto por defecto
        connection_frame.grid_columnconfigure(
            1, weight=1
        )  # Permite que el combobox se expanda

        # Botón para refrescar puertos
        self.refresh_button = ttk.Button(
            connection_frame, text="Refrescar Puertos", command=self.refresh_ports
        )
        self.refresh_button.grid(row=0, column=2, padx=5, pady=5)
        self.add_button_hover_effect(self.refresh_button)  # Agregamos efecto hover

        # Baudrate
        ttk.Label(connection_frame, text="Baudrate:").grid(
            row=1, column=0, padx=5, pady=5, sticky="w"
        )
        self.baudrate_entry = ttk.Entry(
            connection_frame, textvariable=self.selected_baudrate
        )
        self.baudrate_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        # Botón Conectar
        self.connect_button = ttk.Button(
            connection_frame, text="Conectar", command=self.connect_device
        )
        self.connect_button.grid(row=2, column=0, columnspan=3, pady=10)
        self.add_button_hover_effect(self.connect_button)  # Agregamos efecto hover

        # --- Modificación: Frame para los nuevos parámetros ---
        parameters_frame = ttk.LabelFrame(self.master, text="Parámetros de Adquisición")
        parameters_frame.pack(pady=5, padx=10, fill="x")

        # ADC Read Delay
        ttk.Label(parameters_frame, text="Retardo ADC (ms):").grid(
            row=0, column=0, padx=5, pady=5, sticky="w"
        )
        self.adc_delay_entry = ttk.Entry(
            parameters_frame, textvariable=self.adc_read_delay
        )
        self.adc_delay_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        # PWM Step
        ttk.Label(parameters_frame, text="Paso PWM:").grid(
            row=1, column=0, padx=5, pady=5, sticky="w"
        )
        self.pwm_step_entry = ttk.Entry(parameters_frame, textvariable=self.pwm_step)
        self.pwm_step_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        parameters_frame.grid_columnconfigure(1, weight=1)  # Makes entry fields expand

        # Frame para los controles de adquisición
        controls_frame = ttk.LabelFrame(self.master, text="Control de Adquisición")
        controls_frame.pack(pady=10, padx=10, fill="x")

        # Botón Iniciar Adquisición
        self.start_button = ttk.Button(
            controls_frame,
            text="Iniciar Adquisición",
            command=self.start_acquisition,
            state=tk.DISABLED,
        )
        self.start_button.grid(row=0, column=0, padx=10, pady=5)
        self.add_button_hover_effect(self.start_button)

        # Botón Detener Adquisición
        self.stop_button = ttk.Button(
            controls_frame,
            text="Detener Adquisición",
            command=self.stop_acquisition,
            state=tk.DISABLED,
        )
        self.stop_button.grid(row=0, column=1, padx=10, pady=5)
        self.add_button_hover_effect(self.stop_button)

        # Botón Guardar Datos
        self.save_button = ttk.Button(
            controls_frame,
            text="Guardar Datos",
            command=self.save_data,
            state=tk.DISABLED,
        )
        self.save_button.grid(row=0, column=2, padx=10, pady=5)
        self.add_button_hover_effect(self.save_button)

        # Botón Graficar Datos
        self.plot_button = ttk.Button(
            controls_frame,
            text="Graficar Datos",
            command=self.plot_data,
            state=tk.DISABLED,
        )
        self.plot_button.grid(row=0, column=3, padx=10, pady=5)
        self.add_button_hover_effect(self.plot_button)

        # Barra de progreso (indeterminada para adquisición continua)
        self.progress_bar = ttk.Progressbar(
            self.master, orient="horizontal", length=200, mode="indeterminate"
        )
        self.progress_bar.pack(pady=5, padx=10, fill="x")

        # Área de mensajes (Log)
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
        hover_bg = "#d0d0d0"  # Un gris un poco más oscuro

        def on_enter(event):
            if button["state"] == tk.NORMAL:
                button.config(
                    style="Active.TButton"
                )  # Usar un estilo con estado activo
                button.config(background=hover_bg)

        def on_leave(event):
            if button["state"] == tk.NORMAL:
                button.config(style="TButton")  # Volver al estilo normal
                button.config(background=original_bg)

        button.bind("<Enter>", on_enter)
        button.bind("<Leave>", on_leave)

        # Efecto visual al hacer clic (simple cambio de color breve)
        def on_click(event):
            if button["state"] == tk.NORMAL:
                button.config(background="#a0a0a0")  # Color más oscuro al hacer clic
                self.master.after(
                    100, lambda: button.config(background=hover_bg)
                )  # Volver al color de hover rápidamente

        button.bind("<Button-1>", on_click)  # <Button-1> es el clic izquierdo

    def update_log(self, message):
        """Actualiza el área de texto de los mensajes."""
        self.log_text.config(state="normal")
        self.log_text.insert(
            tk.END, f"[{datetime.now().strftime('%H:%M:%S')}] {message}\n"
        )
        self.log_text.see(tk.END)  # Auto-scroll al final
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
                self.port_combobox.set(
                    current_selection
                )  # Mantener selección si sigue disponible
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

            time.sleep(2)  # Esperar a que la conexión se establezca

            if self.ser.is_open:
                self.update_log(f"Conectado al puerto {port}.")
                self.ser.write(b"1")  # Enviar comando de verificación
                response = self.ser.read_until(b"2")
                if b"2" in response:
                    self.update_log("STM32 está encendido y listo.")
                    self.connect_button.config(
                        text="Desconectar", command=self.disconnect_device
                    )
                    self.start_button.config(state=tk.NORMAL)
                    self.port_combobox.config(state="disabled")
                    self.baudrate_entry.config(state="disabled")
                    self.refresh_button.config(
                        state=tk.DISABLED
                    )  # Deshabilitar el refresh mientras conectado
                    # Deshabilitar la edición de parámetros mientras conectado
                    self.adc_delay_entry.config(
                        state="normal"
                    )  # Enable for initial setting if needed, but disable during acquisition
                    self.pwm_step_entry.config(state="normal")  # Same as above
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
                self.stop_acquisition()  # Asegúrate de detener la adquisición antes de desconectar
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
            self.refresh_button.config(state=tk.NORMAL)  # Re-habilitar el refresh
            # Re-habilitar la edición de parámetros
            self.adc_delay_entry.config(state="normal")
            self.pwm_step_entry.config(state="normal")
        else:
            self.update_log("No hay conexión activa para desconectar.")

    def send_parameter(self, prefix, value):
        """Sends a parameter to STM32 and waits for ACK."""
        command = f"{prefix}{value}\n".encode("utf-8")
        self.ser.write(command)
        self.update_log(f"Enviado: {command.decode().strip()}")
        response = self.ser.readline().decode("utf-8").strip()  # Read until newline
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

        # --- Modificación: Validar y enviar parámetros ---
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
        # Enviar ADC_READ_DELAY
        if not self.send_parameter("D", delay):
            messagebox.showerror(
                "Error de Comunicación", "Fallo al configurar ADC Read Delay."
            )
            self.update_log("Fallo al configurar ADC Read Delay.")
            return
        # Enviar PWM_STEP
        if not self.send_parameter("P", step):
            messagebox.showerror(
                "Error de Comunicación", "Fallo al configurar PWM Step."
            )
            self.update_log("Fallo al configurar PWM Step.")
            return

        self.update_log("Parámetros configurados correctamente en STM32.")
        # --- Fin de Modificación de parámetros ---

        self.data_store = []  # Limpiar datos anteriores
        self.acquisition_active = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.save_button.config(
            state=tk.DISABLED
        )  # Deshabilitar guardar/graficar durante la adquisición
        self.plot_button.config(state=tk.DISABLED)
        # Disable parameter entry during acquisition
        self.adc_delay_entry.config(state="disabled")
        self.pwm_step_entry.config(state="disabled")

        self.progress_bar.start(
            10
        )  # Iniciar la animación de la barra de progreso (10ms entre actualizaciones)
        self.update_log("Enviando comando para iniciar adquisición de datos...")
        self.ser.write(b"3")  # Enviar comando de inicio

        # Usar after para leer datos en un bucle no bloqueante
        self.master.after(100, self.read_serial_data)

    def stop_acquisition(self):
        """Detiene la adquisición de datos."""
        if self.acquisition_active:
            self.acquisition_active = False
            self.update_log("Adquisición de datos detenida por el usuario.")
            # Opcional: Podrías enviar un comando al STM32 para que también detenga su proceso
            # self.ser.write(b'X') # Asumiendo 'X' es el comando de detener la adquisición en STM32
            self.finish_acquisition_process()
        else:
            self.update_log("La adquisición no está activa.")

    def read_serial_data(self):
        """Lee datos del puerto serial de forma no bloqueante."""
        if not self.acquisition_active:
            return

        try:
            # Leer todas las líneas disponibles en el buffer
            while self.ser.in_waiting > 0:
                line = self.ser.readline().decode("utf-8").strip()
                print(
                    f"DEBUG - Raw line (repr): {repr(line)}"
                )  # Línea de depuración clave

                if line:
                    # Si la línea es un comando de fin de adquisición desde STM32
                    if line == "4":
                        self.update_log("STM32 ha terminado de procesar los datos.")
                        self.acquisition_active = False
                        self.finish_acquisition_process()
                        return  # Salir del bucle de lectura
                    # Si la línea es el mensaje de inicio de adquisición
                    elif (
                        line == "Adquisicion Iniciada"
                    ):  # <-- Nuevo chequeo para el mensaje de estado
                        self.update_log(f"Mensaje del STM32: '{line}'")
                        continue  # Salta el parseo y continúa con la siguiente línea
                    # Si no es un comando conocido, intenta parsear como datos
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

        # Continuar llamándose a sí mismo si la adquisición sigue activa
        if self.acquisition_active:
            self.master.after(100, self.read_serial_data)

    def parse_and_store_data(self, line):
        """
        Parsea una línea de datos esperada en el formato "V<tensión>C<corriente>"
        y la almacena. Utiliza expresiones regulares para mayor robustez.
        """
        # Limpieza adicional: elimina caracteres nulos o retorno de carro si persisten
        cleaned_line = line.replace("\x00", "").replace("\r", "")

        # Patrón de expresión regular para encontrar "V" seguido de un número
        # y luego "C" seguido de otro número.
        # \d+ : uno o más dígitos
        # \.? : un punto opcional
        # \d* : cero o más dígitos
        # Capturamos los números con paréntesis ()
        match = re.search(r"V(\d+\.?\d*)C(\d+\.?\d*)", cleaned_line)

        if match:
            try:
                voltage_str = match.group(
                    1
                )  # Captura el primer grupo (valor de tensión)
                current_str = match.group(
                    2
                )  # Captura el segundo grupo (valor de corriente)

                voltage = float(voltage_str)
                current = float(current_str)

                power = voltage * current
                self.data_store.append((voltage, current, power))
                # Considera añadir un update_log si los datos se actualizan en tiempo real en la GUI
                # o si quieres ver un mensaje de éxito ocasional
                # self.update_log(f"Dato procesado: V={voltage:.2f}V, C={current:.2f}A, P={power:.2f}W")
            except ValueError as e:
                self.update_log(
                    f"Error al convertir datos numéricos de '{cleaned_line}': {e}"
                )
            except Exception as e:
                self.update_log(f"Error inesperado al parsear '{cleaned_line}': {e}")
        else:
            self.update_log(
                f"Formato de datos no reconocido o incompleto: '{cleaned_line}' (Original: '{line}')"
            )

    def finish_acquisition_process(self):
        """Llamado cuando la adquisición ha terminado (ya sea por STM32 o por usuario)."""
        self.progress_bar.stop()  # Detener la animación de la barra de progreso
        self.update_log("Proceso de adquisición finalizado.")
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.adc_delay_entry.config(state="normal")  # Re-enable parameter entry
        self.pwm_step_entry.config(state="normal")  # Re-enable parameter entry

        if self.data_store:  # Solo habilitar si hay datos
            self.save_button.config(state=tk.NORMAL)
            self.plot_button.config(state=tk.NORMAL)
        else:
            self.update_log("No se adquirieron datos durante esta sesión.")

    def save_data(self):
        """Guarda los datos en un archivo CSV."""
        if not self.data_store:
            messagebox.showwarning("Advertencia", "No hay datos para guardar.")
            return

        df = pd.DataFrame(
            self.data_store, columns=["Tensión (V)", "Corriente (A)", "Potencia (W)"]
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

    def plot_data(self, df=None):  # Ahora puede recibir un DataFrame directamente
        """Grafica los datos de tensión, corriente y potencia."""
        if df is None:
            if not self.data_store:
                messagebox.showwarning("Advertencia", "No hay datos para graficar.")
                return
            df = pd.DataFrame(
                self.data_store,
                columns=["Tensión (V)", "Corriente (A)", "Potencia (W)"],
            )

        if df.empty:
            messagebox.showwarning(
                "Advertencia", "El DataFrame está vacío, no hay datos para graficar."
            )
            return

        plt.figure(figsize=(10, 8))  # Ajustamos el tamaño de la figura

        plt.subplot(3, 1, 1)
        plt.plot(
            df.index,
            df["Tensión (V)"],
            label="Tensión (V)",
            color="blue",
            linewidth=1.5,
        )
        plt.title("Tensión Adquirida", fontsize=14)
        plt.xlabel("Muestra", fontsize=10)
        plt.ylabel("Tensión (V)", fontsize=10)
        plt.grid(True, linestyle="--", alpha=0.7)
        plt.legend()
        plt.xticks(fontsize=8)
        plt.yticks(fontsize=8)

        plt.subplot(3, 1, 2)
        plt.plot(
            df.index,
            df["Corriente (A)"],
            label="Corriente (A)",
            color="red",
            linewidth=1.5,
        )
        plt.title("Corriente Adquirida", fontsize=14)
        plt.xlabel("Muestra", fontsize=10)
        plt.ylabel("Corriente (A)", fontsize=10)
        plt.grid(True, linestyle="--", alpha=0.7)
        plt.legend()
        plt.xticks(fontsize=8)
        plt.yticks(fontsize=8)

        plt.subplot(3, 1, 3)
        plt.plot(
            df.index,
            df["Potencia (W)"],
            label="Potencia (W)",
            color="green",
            linewidth=1.5,
        )
        plt.title("Potencia Calculada", fontsize=14)
        plt.xlabel("Muestra", fontsize=10)
        plt.ylabel("Potencia (W)", fontsize=10)
        plt.grid(True, linestyle="--", alpha=0.7)
        plt.legend()
        plt.xticks(fontsize=8)
        plt.yticks(fontsize=8)

        plt.tight_layout(pad=3.0)  # Ajustar el espaciado entre subplots
        plt.show()

    def on_closing(self):
        """Maneja el evento de cierre de la ventana."""
        if messagebox.askokcancel("Salir", "¿Deseas cerrar la aplicación?"):
            self.disconnect_device()  # Asegurarse de cerrar la conexión serial
            self.master.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = STM32GUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)  # Manejar cierre de ventana
    root.mainloop()
