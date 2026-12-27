# Módulo base 2×1 (propuesta)

Versión 0.1 · 27 de diciembre de 2026 · **Sin aprobar, sin imprimir. No imprimir todavía: faltan medidas reales.**

Ocupa dos celdas (100 × 50 × 135 mm). A la izquierda va un cajón 1×1 normal, con su LED y su final de carrera. A la derecha, una bandeja que sale por delante lleva la placa perforada en horizontal y el adaptador USB-C. Modelo editable: <https://claude.ai/artifact/HKSRLnvLZ5cxDw1wkDudzU> (privado del autor).

| Pieza | Archivo |
|---|---|
| Armazón base, con el tabique y las mismas uniones que el 1×1 | `stl/armazon_base.stl` |
| Bandeja de la placa | `stl/bandeja.stl` |
| Soporte del final de carrera | `stl/soporte.stl` (igual que el del 1×1) |
| Cajón, frente y tira de luz | Los de `../cajon_1x1/stl/`, sin cambios |

## Medidas supuestas

| Medida | Valor | Origen |
|---|---|---|
| Placa perforada | 50 × 36 × 1,6 mm | `Hardware/base_perforada`; falta medir la real |
| Adaptador USB-C | 20 × 12 mm | Estimación, sin medir |
| Altura de las piezas sueltas | Hasta 17 mm sobre la placa | Valores típicos |

La bandeja admite placas de hasta 42 × 70 mm (parámetros «Ancho» y «Largo de la placa perforada»). Una de 50 × 70 mm sin cortar no cabe.

## Montaje

- La placa entra bajo dos uñas por delante y se sujeta detrás con dos tornillos M2×6 con arandela, en insertos M2 que pisan el borde.
- El soporte del final de carrera lleva aquí un M2×6 en el armazón, no M2×8: no hay placa de módulo detrás.
- El adaptador USB-C se sujeta con una brida que pasa por el túnel de su banco. El cargador entra por detrás.
- Los conectores quedan, de atrás adelante: L, U y R. El cable de L va al vecino izquierdo visto de frente (GPIO0) y el de R al derecho (GPIO1).
- Los latiguillos de la base son más largos que los de 70 mm de los módulos: estimación de 180 mm para L y 100 mm para R y U. El hilo rojo va al pin 1 en los dos extremos.
- Desenchufa los cables antes de sacar la bandeja.

## Comprobado, solo en el modelo

- Sin choques en reposo, ni con módulos 1×1 a la izquierda, a la derecha y encima de las dos celdas.
- Sin choques en una comprobación rápida al sacar el cajón (84 mm) y la bandeja (104 mm).
- Ninguna pieza nueva necesita soportes al imprimir.

## Pendiente

1. Medir la placa perforada y el adaptador USB-C reales.
2. El dibujo de KiCad solo tiene tres conectores (L, U y R). Con GPIO10 sin conectar no puede haber módulos debajo de la base, aunque `docs/05_montaje_base.md` pide cuatro.
3. El mapa de posiciones supone una celda por módulo: el vecino derecho de la base está en `(2, 0)`, no en `(1, 0)`. Hay que contarlo en el programa del controlador.
4. Si se aprueba, actualizar `docs/09_diseno_mecanico.md`.
