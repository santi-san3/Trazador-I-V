import serial
import serial.tools.list_ports as port_list

ports = list(port_list.comports())

if len(ports) > 0:
    # Si hay puertos disponibles, accede al primer elemento
    port = ports[0].device
    print(f"El primer puerto disponible es: {port}")
else:
    print("No se encontraron puertos COM disponibles.")

port = ports[0].device
print(ports[0].device)
baudrate = 9600
serialPort = serial.Serial(
    port=port, baudrate=baudrate, bytesize=8, timeout=1, stopbits=serial.STOPBITS_ONE
)
