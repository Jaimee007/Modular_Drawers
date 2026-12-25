#!/usr/bin/env python3
"""Genera los tramos de prueba de la unión a partir de step/armazon.step.

Corta el armazón a 35 mm desde el frente, rehace la zona ajustada con cada
valor de «Apriete de la unión» y graba ese valor en el costado izquierdo.

    pip install build123d
    python generar_tramos.py

El modelo de 3D Builds sigue siendo el original. Si cambia la unión allí,
reexporta armazon.step y revisa las constantes de abajo.
"""

from pathlib import Path

from build123d import (
    Align, Box, BuildSketch, FontStyle, Mesher, Plane,
    Polygon, Pos, Rot, Text, extrude, import_step, loft,
)

AQUI = Path(__file__).resolve().parent
ARMAZON = AQUI.parent / "step" / "armazon.step"

LARGO = 35.0
APRIETE_MODELO = -0.10  # con el que se exportó armazon.step
APRIETES = (-0.20, -0.15, -0.10, -0.05, 0.00, 0.05)

# Mismos valores que fuente/armazon.part.txt
U = 50.0
POS = 35.0
HOLGURA = 0.2
TL = 2.5 - HOLGURA
TR = 2.5 + HOLGURA
ZONA = (16.0, 21.0, 27.0, 32.0)  # empieza a subir, justa, justa, holgada


def ancho(x, g):
    return 4 + 0.6 * x + 1.166 * g


def perfil(y, x0, x1, base, g, cara):
    """Trapecio de la cola de milano en el plano Y = y."""
    a, b = ancho(x0, g), ancho(x1, g)
    puntos = [(base + x0, POS - a), (base + x1, POS - b),
              (base + x1, POS + b), (base + x0, POS + a)]
    if cara == "z":
        puntos = [(z, x) for x, z in puntos]
    # XZ mira hacia -Y; así las coordenadas locales son (x, z)
    with BuildSketch(Plane.XZ.offset(-y)) as s:
        Polygon(*puntos, align=None)
    return s.sketch


def zona_ajustada(x0, x1, base, g_holgado, g_justo, cara):
    """Rampa, tramo justo y rampa, entre Y = 16 y Y = 32."""
    g = (g_holgado, g_justo, g_justo, g_holgado)
    planos = [perfil(y, x0, x1, base, gi, cara) for y, gi in zip(ZONA, g)]
    return loft(planos, ruled=True)


def caja(x, y, z):
    return Pos(x[0], y[0], z[0]) * Box(
        x[1] - x[0], y[1] - y[0], z[1] - z[0], align=(Align.MIN,) * 3)


def cambia_apriete(pieza, apriete):
    y = (ZONA[0], ZONA[-1])
    ancha = (POS - 8, POS + 8)

    # Lenguas: se quitan en la zona ajustada y se ponen las nuevas
    pieza -= caja((U - 0.1, U + 5), y, ancha)
    pieza -= caja(ancha, y, (U - 0.1, U + 5))
    for cara in "xz":
        pieza += zona_ajustada(-1, TL, U, -HOLGURA, apriete / 2, cara)

    # Ranuras: se rellenan dentro de la costilla y se cortan las nuevas
    pieza += caja((0.1, 3.5), y, ancha)
    pieza += caja(ancha, y, (0.1, 3.5))
    for cara in "xz":
        pieza -= zona_ajustada(-1, TR, 0, HOLGURA, -apriete / 2, cara)
    return pieza


def texto(apriete):
    return "0,00" if apriete == 0 else f"{apriete:+.2f}".replace(".", ",")


def graba(pieza, apriete):
    costado = Plane(origin=(0.1, 20, 13.5), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    with BuildSketch(costado) as s:
        Text(texto(apriete), font_size=7, font="DejaVu Sans", font_style=FontStyle.BOLD)
    return pieza - extrude(s.sketch, amount=-0.4)


def tramo(apriete, grabado=True):
    """Tramo en la posición del modelo: frente en Y = 0."""
    armazon = import_step(str(ARMAZON)).solids()[0]
    pieza = armazon & caja((-5, 60), (-5, LARGO), (-5, 60))
    # Con el valor del modelo se deja el corte exacto, sin rehacer nada
    if abs(apriete - APRIETE_MODELO) > 1e-9:
        pieza = cambia_apriete(pieza, apriete)
    if grabado:
        pieza = graba(pieza, apriete)
    solidos = pieza.solids()
    if len(solidos) != 1 or not solidos[0].is_valid:
        raise RuntimeError(f"Tramo {texto(apriete)}: {len(solidos)} sólidos o geometría no válida")
    return solidos[0]


def para_imprimir(pieza):
    """El frente sobre la cama, centrado."""
    return Pos(-U / 2, U / 2, 0) * Rot(90, 0, 0) * pieza


def main():
    for apriete in APRIETES:
        nombre = f"dos_tramos_apriete_{texto(apriete).replace(',', '.')}"
        pieza = para_imprimir(tramo(apriete))
        # Dos copias iguales, separadas, en el centro de la cama de 256 mm
        placa = Mesher()
        for i, x in enumerate((128 - 35, 128 + 35), start=1):
            copia = Pos(x, 128, 0) * pieza
            copia.label = f"Tramo {i} · apriete {texto(apriete)}"
            placa.add_shape(copia, linear_deflection=0.005, angular_deflection=0.1)
        placa.write(str(AQUI / f"{nombre}.3mf"))
        print(nombre)


if __name__ == "__main__":
    main()
