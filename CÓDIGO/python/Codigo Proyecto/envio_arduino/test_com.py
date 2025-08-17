import serial
import tkinter as tk  # Para la GUI, asumo que ya lo tienes
import serial.tools.list_ports  # Para listar puertos

# --- Variables Globales (para la GUI y datos) ---
serialPort = None
# Variables para los datos de ADC (ajusta el tamaño del vector)
vecV = [0.0] * 100
vecI = [0.0] * 100
vecP = [0.0] * 100
cont = 0

# Estados de la máquina de estados de Python
STATE_DISCONNECTED = 0
STATE_CONNECTING = 1
STATE_WAIT_ACK = 2  # Esperando el '1' del STM32
STATE_REQUEST_DATA = 3  # Listo para pedir datos
STATE_RECEIVING_DATA = 4  # Recibiendo datos V:I
STATE_DATA_RECEIVED = 5  # Datos recibidos, listo para analizar/mostrar
STATE_ERROR = 6

current_python_state = STATE_DISCONNECTED


# --- Funciones de la GUI (simuladas) ---
def actualizar_interfaz():
    # Esta función se llamaría periódicamente para actualizar la GUI
    # Puedes usar ventana.after(ms, actualizar_interfaz) para esto
    pass


# --- Función para conectar (llamada desde un botón o similar) ---
def conectar_serial():
    global serialPort, current_python_state
    # ... (Tu código para obtener puerto_selec de lista_puertos) ...
    try:
        puerto_selec = "COM8"  # Reemplazar con el puerto seleccionado
        serialPort = serial.Serial(
            puerto_selec, 9600, timeout=1
        )  # Timeout de 1 segundo
        print(f"Conectado al puerto {puerto_selec}")
        current_python_state = STATE_CONNECTING  # Cambiar estado
        iniciar_comunicacion()  # Iniciar la lógica de comunicación
    except Exception as e:  # Mejor especificar la excepción
        print(f"No se pudo conectar: {e}")
        current_python_state = STATE_ERROR


# --- Función principal de comunicación (llamada después de conectar) ---
def iniciar_comunicacion():
    global current_python_state, cont, serialPort

    if serialPort is None or not serialPort.is_open:
        print("Puerto serial no conectado. Abortando comunicación.")
        current_python_state = STATE_ERROR
        return

    # Iniciar la máquina de estados
    # Puedes usar un bucle `while True` si es una aplicación de consola
    # Para una GUI, esto debería ejecutarse en un hilo separado o usando `ventana.after`
    # Aquí lo simulo con un bucle para mostrar la lógica:

    # En una GUI real, NO USAR UN BUCLE WHILE TRUE BLOQUEANTE aquí.
    # Se usaría `ventana.after` o un hilo para no congelar la GUI.
    # Por ahora, para la explicación, lo dejo lineal.

    print(f"Python: Iniciando comunicación, estado inicial: {current_python_state}")

    while (
        current_python_state != STATE_ERROR
    ):  # Y también podrías tener un estado de STOP
        if current_python_state == STATE_CONNECTING:
            # Enviar comando de inicio 'S'
            serialPort.write(b"S")  # Enviar byte 'S' (ASCII 83)
            print("Python: Enviado 'S'. Esperando ACK '1'.")
            current_python_state = STATE_WAIT_ACK

        elif current_python_state == STATE_WAIT_ACK:
            try:
                dato_rx = serialPort.readline().decode("utf-8").rstrip("\n")
                if dato_rx == "1":  # Si el STM32 responde "1"
                    print("Python: Recibido ACK '1'. Listo para pedir datos.")
                    current_python_state = STATE_REQUEST_DATA
                elif dato_rx:  # Si recibe algo pero no es "1"
                    print(f"Python: Recibido ACK inesperado: '{dato_rx}'")
                    # current_python_state = STATE_ERROR # O intentar de nuevo
            except Exception as e:
                print(f"Python: Error o Timeout esperando ACK: {e}")
                current_python_state = STATE_ERROR  # Considerar un error o reintentar

        elif current_python_state == STATE_REQUEST_DATA:
            # Enviar comando para que STM32 empiece a enviar datos (por ejemplo, 'C' de Continue)
            serialPort.write(b"C")
            print("Python: Enviado 'C'. Esperando datos V:I.")
            current_python_state = STATE_RECEIVING_DATA

        elif current_python_state == STATE_RECEIVING_DATA:
            try:
                datos = serialPort.readline().decode("utf-8").rstrip("\n")
                if datos:  # Si se recibió algo
                    print(f"Python: Recibido datos: '{datos}'")
                    # Lógica para detener la recepción, por ejemplo, un botón en la GUI
                    # O si STM32 envía una señal de fin, como "A"
                    if datos == "A":  # Si STM32 envía una señal de fin "A"
                        print("Python: Recibida señal de fin 'A'.")
                        current_python_state = (
                            STATE_DATA_RECEIVED  # Cambia a estado de finalización
                        )
                        # serialPort.write(b'X') # O puedes enviar 'X' para que STM32 pare
                    else:
                        # Procesar V:I
                        div1 = datos.split(":")
                        if len(div1) == 2:
                            try:
                                V = float(div1[0])
                                I = float(div1[1])
                                # Guardar en vectores (asegúrate de que los vectores existan y tengan el tamaño adecuado)
                                if cont < len(vecV):  # Evitar desbordamiento
                                    vecV[cont] = V
                                    vecI[cont] = I
                                    vecP[cont] = abs(V * I)
                                    potencia = f"{vecP[cont]:.2f}"
                                    print(f"V={V}, I={I}, P={potencia}, Count={cont}")
                                    # Actualizar GUI (si es una app con GUI)
                                    # porcentaje.config(text=f"Potencia: {potencia}")
                                    # ventana.update() # En GUI, usar `after` no `update` en bucles
                                    cont += 1
                                else:
                                    print("Buffer de datos lleno en Python.")
                                    # current_python_state = STATE_ERROR # O manejalo de otra forma
                            except ValueError:
                                print(f"Python: Error al convertir datos: '{datos}'")
                                # current_python_state = STATE_ERROR
                        else:
                            print(f"Python: Formato de datos inesperado: '{datos}'")
                            # current_python_state = STATE_ERROR
                # No hay `else` aquí, porque `readline` con timeout devolverá cadena vacía si no hay nada
            except Exception as e:
                print(f"Python: Error o Timeout recibiendo datos: {e}")
                current_python_state = STATE_ERROR

        elif current_python_state == STATE_DATA_RECEIVED:
            print("Python: Procesamiento de datos completado o detenido.")
            # Aquí podrías pedir a STM32 que pare completamente
            serialPort.write(b"X")  # Enviar comando 'X' a STM32 para detener su envío
            serialPort.close()
            print("Python: Conexión cerrada.")
            return  # Salir del bucle de comunicación

        # Pequeño retardo para no saturar el CPU si el loop es muy rápido
        # (Esto es más relevante si no usas `readline` con timeout)
        # time.sleep(0.01)


# --- Para una aplicación de GUI (Tkinter) ---
# Necesitarías una función que se ejecute periódicamente (e.g., usando `ventana.after`)
# para comprobar el estado y llamar a la lógica de comunicación,
# en lugar de un `while chek:` o `while current_python_state != STATE_ERROR:` bloqueante.

# Ejemplo de estructura para Tkinter (muy simplificado):
"""
import time
def comunicacion_loop_gui():
    global current_python_state
    if serialPort and serialPort.is_open:
        # Aquí iría la lógica de estados de Python (copiar de `iniciar_comunicacion`)
        # Asegúrate de que las lecturas de serialPort.readline() sean no bloqueantes
        # o que el timeout sea muy corto para no congelar la GUI.
        # Mejor aún, ejecutar la comunicación en un Thread separado.
        pass # Tu lógica de estados

    ventana.after(100, comunicacion_loop_gui) # Llama a esta función cada 100ms

# ... (Configuración de botones y ventana Tkinter) ...
# Botón "Conectar": command=conectar_serial
# Botón "Iniciar Adquisición": (ej. current_python_state = STATE_REQUEST_DATA)
# Botón "Detener Adquisición": (ej. serialPort.write(b'X'))

# Iniciar el loop de la GUI
# ventana.after(100, comunicacion_loop_gui) # Inicia el ciclo de comunicación
# ventana.mainloop()
"""
