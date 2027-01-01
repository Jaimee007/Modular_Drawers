#!/usr/bin/env python3
"""Genera los tramos de prueba de la unión a partir de step/armazon.step.

Corta el armazón a 35 mm desde el frente, rehace la zona ajustada con cada
valor de «Apriete de la unión» y graba ese valor en el costado izquierdo.
Los archivos «con_apoyos» llevan además unos apoyos de 0,1 mm en las cuatro
caras, para que los armazones se toquen también lejos de la cola de milano.
Los archivos «prueba_minima» llevan lo mismo, pero solo los dos costados que
se unen: gastan mucho menos plástico y prueban la unión lateral.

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
APRIETES_CON_APOYOS = (-0.10, -0.05, 0.00)
APRIETES_MINIMOS = (-0.10, -0.05, -0.02, 0.00)

# Mismos valores que fuente/armazon.part.txt
U = 50.0
POS = 35.0
HOLGURA = 0.2
TL = 2.5 - HOLGURA
TR = 2.5 + HOLGURA
APOYO = 0.1  # cada cara queda a 0,1 de la retícula: dos apoyos cierran los 0,2
APOYO_Z = ((3.0, 14.0), (43.8, 48.0))  # a los dos lados de la cola de milano
LARGO_MINIMO = 33.0  # la zona ajustada acaba en 32
FONDO_CANAL = 6.5  # restos de techo y suelo que mantienen rígido cada costado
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


def pone_apoyos(pieza):
    """Resaltes con rampas en las cuatro caras, a la altura de la zona ajustada."""
    y0, y1, y2, y3 = ZONA
    for a, b in APOYO_Z:
        for cara, sentido in ((0.1, -1), (U - 0.1, 1)):
            fuera, dentro = cara + sentido * APOYO, cara - sentido * 0.5
            contorno = [(dentro, y0), (cara, y0), (fuera, y1), (fuera, y2), (cara, y3), (dentro, y3)]
            with BuildSketch(Plane.XY.offset(a)) as s:
                Polygon(*contorno, align=None)
            pieza += extrude(s.sketch, amount=b - a)
            with BuildSketch(Plane.YZ.offset(a)) as s:
                Polygon(*[(y, x) for x, y in contorno], align=None)
            pieza += extrude(s.sketch, amount=b - a)
    return pieza


def texto(apriete):
    return "0,00" if apriete == 0 else f"{apriete:+.2f}".replace(".", ",")


def graba(pieza, apriete, y=20):
    costado = Plane(origin=(0.1, y, 13.5), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    with BuildSketch(costado) as s:
        Text(texto(apriete), font_size=7, font="DejaVu Sans", font_style=FontStyle.BOLD)
    return pieza - extrude(s.sketch, amount=-0.4)


def tramo(apriete, grabado=True, apoyos=False):
    """Tramo en la posición del modelo: frente en Y = 0."""
    armazon = import_step(str(ARMAZON)).solids()[0]
    pieza = armazon & caja((-5, 60), (-5, LARGO), (-5, 60))
    # Con el valor del modelo se deja el corte exacto, sin rehacer nada
    if abs(apriete - APRIETE_MODELO) > 1e-9:
        pieza = cambia_apriete(pieza, apriete)
    if apoyos:
        pieza = pone_apoyos(pieza)
    if grabado:
        # Con apoyos, el número va más cerca del frente para no pisarlos
        pieza = graba(pieza, apriete, y=8 if apoyos else 20)
    solidos = pieza.solids()
    if len(solidos) != 1 or not solidos[0].is_valid:
        raise RuntimeError(f"Tramo {texto(apriete)}: {len(solidos)} sólidos o geometría no válida")
    return solidos[0]


def para_imprimir(pieza):
    """El frente sobre la cama, centrado."""
    return Pos(-U / 2, U / 2, 0) * Rot(90, 0, 0) * pieza


def escribe(apriete, apoyos):
    nombre = f"dos_tramos_apriete_{texto(apriete).replace(',', '.')}"
    if apoyos:
        nombre += "_con_apoyos"
    pieza = para_imprimir(tramo(apriete, apoyos=apoyos))
    # Dos copias iguales, separadas, en el centro de la cama de 256 mm
    placa = Mesher()
    for i, x in enumerate((128 - 35, 128 + 35), start=1):
        copia = Pos(x, 128, 0) * pieza
        copia.label = f"Tramo {i} · apriete {texto(apriete)}"
        placa.add_shape(copia, linear_deflection=0.005, angular_deflection=0.1)
    placa.write(str(AQUI / f"{nombre}.3mf"))
    print(nombre)


def tramo_minimo(apriete, etiqueta=None):
    """Los dos costados que se unen, en la posición del modelo: ranura y lengüeta."""
    pieza = tramo(apriete, grabado=False, apoyos=True)
    y, z = (-5, LARGO_MINIMO), (-1, U - 0.1)
    # El corte deja suelto el labio del canal del LED: se queda solo el costado
    ranura = (pieza & caja((-1, FONDO_CANAL), y, z)).solids().sort_by(lambda p: p.volume)[-1]
    lengua = pieza & caja((U - FONDO_CANAL, U + 5), y, z)
    # Las dos llevan por dentro un número en relieve
    numero = texto(apriete) if etiqueta is None else etiqueta
    for cara, sentido in ((2, 1), (U - 2, -1)):
        dentro = Plane(origin=(cara, 23, 15), x_dir=(0, 0, sentido), z_dir=(sentido, 0, 0))
        with BuildSketch(dentro) as s:
            Text(numero, font_size=6, font="DejaVu Sans", font_style=FontStyle.BOLD)
        relieve = extrude(s.sketch, amount=0.4)
        if sentido > 0:
            ranura += relieve
        else:
            lengua += relieve
    for p in (ranura, lengua):
        if len(p.solids()) != 1 or not p.solids()[0].is_valid:
            raise RuntimeError(f"Mínima {texto(apriete)}: {len(p.solids())} sólidos o geometría no válida")
    return ranura.solids()[0], lengua.solids()[0]


def escribe_minimo(apriete, otro=None):
    """Ranura y lengüeta con un apriete; con «otro», una segunda lengüeta.

    El apriete de una pareja es la media de los de sus dos piezas. La segunda
    lengüeta se hace para que, con esta ranura, la pareja tenga el valor «otro».
    """
    nombre = f"prueba_minima_{texto(apriete).replace(',', '.')}"
    ranura, lengua = tramo_minimo(apriete)
    piezas = [(f"Ranura · {texto(apriete)}", ranura), (f"Lengüeta · {texto(apriete)}", lengua)]
    if otro is not None:
        nombre += f"_y_{texto(otro).replace(',', '.')}"
        piezas.append((f"Lengüeta · {texto(otro)}", tramo_minimo(2 * otro - apriete, texto(otro))[1]))
    placa = Mesher()
    for i, (etiqueta, pieza) in enumerate(piezas):
        pieza = para_imprimir(pieza)
        c = pieza.bounding_box().center()
        x = 128 + 24 * (i - (len(piezas) - 1) / 2)
        copia = Pos(x - c.X, 128 - c.Y, 0) * pieza
        copia.label = etiqueta
        placa.add_shape(copia, linear_deflection=0.005, angular_deflection=0.1)
    placa.write(str(AQUI / f"{nombre}.3mf"))
    print(nombre)


def main():
    for apriete in APRIETES:
        escribe(apriete, apoyos=False)
    for apriete in APRIETES_CON_APOYOS:
        escribe(apriete, apoyos=True)
    for apriete in APRIETES_MINIMOS:
        escribe_minimo(apriete)
    escribe_minimo(-0.02, otro=0.03)


if __name__ == "__main__":
    main()
