# Módulo base

Versión 0.5 · 28 de diciembre de 2026 · **Sin imprimir. Imprimir primero el carro y probar la placa y el USB-C; el armazón, cuando se sepa qué apriete encaja en los tramos de prueba.**

Mide por fuera lo mismo que un módulo 1×1 (50 × 50 × 135 mm). Delante lleva un cajón corto; detrás, la placa perforada en horizontal, con el USB-C debajo para dejar libre el paso de los cables entre módulos. Va en la esquina inferior izquierda. Sustituye a la propuesta 2×1. Modelo editable: <https://claude.ai/artifact/HKSRLnvLZ5cxDw1wkDudzU> (privado del autor).

| Pieza | Archivo |
|---|---|
| Armazón | `stl/armazon_base.stl` |
| Cajón corto, ≈ 39,6 × 67 × 36 mm por dentro (el normal tiene 96 de fondo) | `stl/cajon_corto.stl` |
| Carro de la placa y del USB-C, sale por detrás | `stl/carro.stl` |
| Soporte del final de carrera | `stl/soporte.stl` |
| Frente, tirador luminoso y tira de luz | Los mismos del cajón normal: `Mecanica/cajon_1x1/stl/` en la rama `claude/project-thread-8jqhdp`, commit `098eae6` o posterior. En esta rama el frente es el antiguo, con marco de etiqueta: no usarlo |

## Medidas usadas

| Medida | Valor | Origen |
|---|---|---|
| Placa perforada | 60 × 40 mm | Medida |
| Grueso de la placa perforada | 1,6 mm | Supuesto. La pestaña trasera admite hasta unos 1,8 |
| Agujeros de la placa | 2 mm, a unos 2 mm de cada borde | Medida |
| Plaquita USB-C | 21,7 × 12,9 × 1,06 mm; el conector asoma 1,15 mm | Medida |
| Agujeros de la plaquita USB-C | 3,2 mm | Medidos, pero no se usan |
| Insertos M2 | Agujero de 3,2 mm, para insertos de 3,2 a 3,5 mm por fuera y 3 de largo | Sin confirmar |
| Conector con el cable doblado | 18 mm sobre la placa | Estimación previa, sin medir |

## Montaje

Hacen falta 7 tornillos M2 y 7 insertos M2: 3 para la placa, 1 para el carro y 1 para el soporte del final de carrera, todos M2×6; y 2 M2×8 para el final de carrera.

1. Atornilla el soporte del final de carrera antes que nada: después queda tapado.
2. Suelda los hilos de la plaquita USB-C. Baja la lengüeta del carro, desliza la plaquita por los carriles hasta que el conector entre en su boca y suelta: la lengüeta la bloquea. Va antes que la placa. No lleva brida ni tornillos.
3. Si un tornillo M2 no pasa por los agujeros de la placa, repásalos con una broca de 2,2 mm. Mete la esquina de la placa bajo el labio del carro y atornilla las otras tres. Mete el carro por detrás y fíjalo con su tornillo.
4. Enchufa los cables. Hilo rojo al pin 1 en los dos extremos.

Para programar por el USB-C de la SuperMini hay que sacar el carro: ese conector mira a la pared. Nunca los dos USB a la vez.

## Placa perforada (`placa/Base_Cajonera.json`)

Conexiones leídas del archivo y comparadas con `docs/05_montaje_base.md`:

| Punto | Resultado |
|---|---|
| Alimentación, DATA, pull-up, diodo de TX, TVS, electrolítico, LED y final de carrera | Coinciden |
| **C3, entre VBUS y +5 V** | Está puesto como condensador cerámico. Ahí va el **polyfuse 30R185UU**: con un condensador no pasa corriente continua |
| **J1 → GPIO1 y J2 → GPIO0** | El documento 05 asigna GPIO0 a izquierda, GPIO1 a derecha y GPIO3 a arriba. Con esta placa: J1 hacia arriba y J2 hacia el lado. Se resuelve en el programa del controlador, que aún no existe: GPIO1 = arriba, GPIO0 = lado |
| Transistores | Pines 1-2-3 = drenador-puerta-surtidor. Vale para el BS170; el 2N7000 los lleva al revés |
| Segundo cerámico de 100 nF | No está; el documento 05 pide dos |

El archivo no trae los valores de las resistencias.

## Comprobado, solo en el modelo

- Sin choques en reposo, ni con módulos 1×1 a la izquierda, a la derecha y encima.
- Comprobación rápida al abrir el cajón (55 mm) y sacar el carro (70 mm): solo roza el tope de cierre del cajón, como en el 1×1.
- El USB-C queda a 1,3 mm de la zona de soldaduras de la placa (supuesta de 2,5 mm de alto): recorta bien las patas y pon cinta aislante entre los dos.
- La boca trasera tiene un rebaje de 13,4 × 7,2 mm para el cuerpo del enchufe del cargador. El enchufe no está modelado.
- Ninguna pieza necesita soportes al imprimir.
- No se ha comprobado la resistencia de las piezas.

## Pendiente

1. Imprimir el carro y probarlo con la placa, la plaquita USB-C y un cargador.
2. En el programa del controlador: GPIO1 (J1) = arriba, GPIO0 (J2) = derecha.
3. Al aprobarla, actualizar `docs/05_montaje_base.md` y `docs/09_diseno_mecanico.md`.
