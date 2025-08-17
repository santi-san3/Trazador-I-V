import serial


def leer_puerto_serie():
    # Configura el puerto y la velocidad de transmisión
    puerto = "COM3"  # Cambia esto al puerto correcto en tu sistema (por ejemplo, "COM1" en Windows)
    baudrate = 9600  # Ajusta la velocidad según tus necesidades

    try:
        ser = serial.Serial(port=puerto, baudrate=baudrate)
        print(f"Conexión establecida con {ser.name}")

        # Envía un comando simple al dispositivo (por ejemplo, "p\r\n")
        ser.write(b"p\r\n")

        # Espera un segundo (ajusta según tus necesidades)
        import time

        time.sleep(1)

        # Lee la respuesta del dispositivo
        respuesta_bytes = (
            ser.read()
        )  # Puedes especificar la cantidad de bytes recibidos si lo sabes
        respuesta_string = respuesta_bytes.decode("utf-8")
        print(f"Respuesta recibida: {respuesta_string}")

        # Cierra la conexión
        ser.close()

    except serial.SerialException as e:
        print(f"Error al abrir el puerto: {e}")


if __name__ == "__main__":
    leer_puerto_serie()
