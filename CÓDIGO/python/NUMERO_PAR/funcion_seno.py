import numpy as np
import matplotlib.pyplot as plt

# Genera valores de x desde 0 hasta 2*pi
x = np.linspace(0, 2 * np.pi, 1000)

# Calcula los valores de y para la función seno
y = np.sin(x)

# Crea la gráfica
plt.figure(figsize=(8, 6))
plt.plot(x, y, label="sin(x)")
plt.title("Gráfica de la función seno")
plt.xlabel("x")
plt.ylabel("y")
plt.grid(True)
plt.legend()
plt.show()
