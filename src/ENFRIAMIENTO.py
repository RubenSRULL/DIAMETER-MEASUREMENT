import numpy as np
import matplotlib.pyplot as plt

#PROPIEDADES EXTRUSIÓN
Tambiente = 20
Tsuperfice = 200
Tpelicula = (Tambiente + Tsuperfice) / 2
velocidadExtrusion = 0.011
diametroFilamento = 1.75 / 1000

#PROPIEDADES AIRE
densidadAire = 0.9458
viscosidadAire = 0.00002181
Kaire = 0.03095
Cpaire = 1009

#PROPIEDADES PLA
densidadPLA_T0 = 1250
coeficienteExpansionLineal = 0.000068
densidadPLA = densidadPLA_T0 * (1 - 3 * (coeficienteExpansionLineal * (Tsuperfice - Tambiente)))
KPLA = 0.18
CpPLA = 1800

#CÁLCULOS VENT 1
diametroVentilador1 = float(input("Introduzca el diametro del ventialdor 1 (cm) -> " )) / 100

areaVentilador1 = (np.pi * (diametroVentilador1 ** 2)) / 4

CFM1 = float(input("Introduzca del CFM del ventilador 1 -> "))

caudalAire1 = CFM1 * 0.0004719474432

velocidadAire1 = caudalAire1 / areaVentilador1

numeroReynolds1 = (densidadAire * velocidadAire1 * diametroFilamento) / viscosidadAire

numeroPrandtl1 = 0.7111

numeroNusselt1 = 0.683 * (numeroReynolds1 ** 0.466) * (numeroPrandtl1 ** (1 / 3))

coeficienteConveccion1 = (numeroNusselt1 * Kaire) / diametroFilamento

coeficienteConveccionNatural = 1.31 * (((Tsuperfice - Tambiente) / diametroFilamento) ** (1 / 4))

#CÁLCULOS VENT2
diametroVentilador2 = float(input("Introduzca el diametro del ventialdor 2 (cm) -> " )) / 100

areaVentilador2 = (np.pi * (diametroVentilador2 ** 2)) / 4

CFM2 = float(input("Introduzca del CFM del ventilador 1 -> "))

caudalAire2 = CFM2 * 0.0004719474432

velocidadAire2 = caudalAire2 / areaVentilador2

numeroReynolds2 = (densidadAire * velocidadAire2 * diametroFilamento) / viscosidadAire

numeroPrandtl2 = 0.7111

numeroNusselt2 = 0.683 * (numeroReynolds2 ** 0.466) * (numeroPrandtl2 ** (1 / 3))

coeficienteConveccion2 = (numeroNusselt2 * Kaire) / diametroFilamento


print("\n--- PARÁMETROS CALCULADOS ---\n")
print(f"Diámetro 1: {diametroVentilador1} m")
print(f"Área del ventilador 1: {areaVentilador1:.6f} m²")
print(f"Caudal de aire 1: {caudalAire1:.6f} m³/s")
print(f"Velocidad del aire 1: {velocidadAire1:.2f} m/s")
print(f"Número de Reynolds 1: {numeroReynolds1:.2f}")
print(f"Número de Nusselt 1: {numeroNusselt1:.2f}")
print(f"Coeficiente de convección forazada h 1: {coeficienteConveccion1:.2f} W/m²·K")

print(f"Diámetro 2: {diametroVentilador2} m")
print(f"Área del ventilador 2: {areaVentilador2:.6f} m²")
print(f"Caudal de aire 2: {caudalAire2:.6f} m³/s")
print(f"Velocidad del aire 2: {velocidadAire2:.2f} m/s")
print(f"Número de Reynolds 2: {numeroReynolds2:.2f}")
print(f"Número de Nusselt 2: {numeroNusselt2:.2f}")
print(f"Coeficiente de convección forazada h 2: {coeficienteConveccion1:.2f} W/m²·K")
print(f"Coeficiente de convección natural h: {coeficienteConveccionNatural:.2f} W/m²·K\n")


xMax = 0.5
N = 100
dx = xMax / N
puntos = np.linspace(0, xMax, N)
temperaturas = []
Tactual = Tsuperfice

for i in puntos:
    temperaturas.append(Tactual)
    densidad = densidadPLA_T0 * (1 - 3 * coeficienteExpansionLineal * (Tactual - Tambiente))

    if i <= diametroVentilador1:
        cte = (4 * coeficienteConveccion1) / (densidad * velocidadExtrusion * diametroFilamento * CpPLA)
        
    
    elif ((i > diametroVentilador1) and (i <= (diametroVentilador1 + diametroVentilador2))):
        cte = (4 * coeficienteConveccion2) / (densidad * velocidadExtrusion * diametroFilamento * CpPLA)

    else:
        densidad = densidadPLA_T0 * (1 - 3 * coeficienteExpansionLineal * (Tactual - Tambiente))
        cte = (4 * coeficienteConveccionNatural) / (densidad * velocidadExtrusion * diametroFilamento * CpPLA)
    
    f = - cte * (Tactual - Tambiente)
    Tproxima = Tactual + dx * f
    Tactual = Tproxima


plt.plot(puntos * 100, temperaturas)
plt.xlabel("Distance (cm)")
plt.ylabel("Temperature (°C)")
plt.title("Temperature profile")
plt.grid(True)
plt.show()


exit()