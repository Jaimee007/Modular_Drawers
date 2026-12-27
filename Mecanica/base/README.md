# Módulo base

Versión 0.2 · 27 de diciembre de 2026 · **Sin imprimir. Antes de imprimir, medir la placa y el adaptador USB-C.**

Mide por fuera lo mismo que un módulo 1×1 (50 × 50 × 135 mm). Delante lleva un cajón corto; detrás, la placa perforada en horizontal. Va en una esquina de la fila de abajo. Sustituye a la propuesta 2×1. Modelo editable: <https://claude.ai/artifact/HKSRLnvLZ5cxDw1wkDudzU> (privado del autor).

| Pieza | Archivo |
|---|---|
| Armazón | `stl/armazon_base.stl` |
| Cajón corto, ≈ 39,6 × 67 × 36 mm por dentro (el normal tiene 96 de fondo) | `stl/cajon_corto.stl` |
| Carro de la placa, sale por detrás | `stl/carro.stl` |
| Soporte del USB-C | `stl/soporte_usb.stl` |
| Soporte del final de carrera | `stl/soporte.stl` |
| Frente y tira de luz | Los de `../cajon_1x1/stl/`, sin cambios |

## Medidas supuestas

| Medida | Valor | Origen |
|---|---|---|
| Placa perforada | 60 × 40 × 1,6 mm | Jaime, de memoria; coincide con su dibujo |
| Taladros de la placa | A 2,4 mm de cada borde, para M2 | Leído de la captura del dibujo |
| Adaptador USB-C | 20 × 12 × 1,6 mm | Estimación. Solo afecta a `soporte_usb` |
| Conector con el cable doblado | 18 mm sobre la placa | Estimación previa, sin medir |

## Montaje

Hacen falta 10 tornillos M2 y 10 insertos M2: 4 para la placa, 1 para el carro, 2 para el soporte del USB-C y 1 para el soporte del final de carrera, todos M2×6; y 2 M2×8 para el final de carrera.

1. Atornilla el soporte del final de carrera antes que nada: después queda tapado.
2. Atornilla la placa al carro, mételo por detrás y fíjalo con su tornillo.
3. Sujeta el adaptador USB-C a su soporte con una brida y atornilla el soporte al techo.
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
- Los conectores enchufados quedan a 2,9 mm del soporte del USB-C.
- Ninguna pieza necesita soportes al imprimir.
- No se ha comprobado la resistencia de las piezas.

## Pendiente

1. Medir la placa, sus taladros y el adaptador USB-C.
2. Esquina: la carcasa sirve para las dos. A la izquierda, J2 va al vecino derecho; a la derecha, J1 va al vecino izquierdo y J2 hacia arriba.
3. Al aprobarla, actualizar `docs/05_montaje_base.md` y `docs/09_diseno_mecanico.md`.
