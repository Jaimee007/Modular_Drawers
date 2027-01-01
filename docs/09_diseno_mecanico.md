# Diseño mecánico: armazón y cajón 1×1

Versión 1.3 · 27 de diciembre de 2026 · **Sin imprimir ni probar**

> **Alcance.** Medidas, unión entre módulos, impresión y puntos pendientes de las piezas 3D. Los archivos están en [`Mecanica/cajon_1x1/`](../Mecanica/cajon_1x1/). El modelo interactivo, con la demostración y los pasos de montaje, está en <https://claude.ai/artifact/WQjw7T1dooidhn3Hcb5AZd> (privado del autor).

---

## 1. Medidas principales

| Elemento | Medida |
|---|---|
| Retícula | 50 mm |
| Armazón | 50 × 50 × 135 mm (52,2 con las lengüetas) |
| Zona trasera | 25 mm, **provisional** (§6) |
| Interior del cajón | ≈ 39,6 × 96 × 36 mm (ancho × fondo × alto), menos un poste de unos 6 × 4 mm en cada esquina delantera |
| Holgura al deslizar | 0,2 mm |
| Resalte del clip | 0,6 mm |
| Agujero para inserto M2 | 3,2 mm (insertos de 3,2 a 3,5 mm de diámetro exterior) |

## 2. Unión entre armazones

Objetivo: que encajen entre sí, no se muevan y se suelten con facilidad.

- **Colas de milano** en las cuatro caras: lengüetas a la derecha y arriba, ranuras a la izquierda y abajo. El módulo se desliza desde el frente.
- **Dos zonas ajustadas** por lengüeta, que solo aprietan en la posición final y deberían quitar el juego.
- **Clip** que encaja al final del recorrido. Con el cajón metido, el clip no debería poder doblarse.

**Pasos de cable.** En los últimos 15 mm del fondo, cada cara tiene una muesca de 25 mm (de 8,5 a 33,5 mm desde la esquina), abierta por detrás. Ahí se corta parte de la cola de milano, pero las zonas ajustadas acaban antes. El cable plano cruza de frente a los lados; entre módulos de arriba y abajo va algo inclinado, porque J3 y J4 están desplazados 4,5 mm.

**Para encajar un módulo**, el cajón tiene que estar fuera. **Para soltarlo:** desenchufa sus cables, saca su cajón y los de los vecinos de la derecha y de arriba, y tira del módulo hacia delante.

## 3. Piezas que aloja

**LED RGB de 5 mm, difuso, ánodo común.** Va fijo en la tira de luz, no en el cajón, para que el cable no se mueva al abrir. Entra desde atrás en un agujero de 5,2 mm, inclinado 18° hacia abajo: es lo máximo que cabe entre el cajón y el techo del armazón. La tira tiene una ventana en su cara inferior para que la luz llegue al tirador translúcido y al interior del cajón.

**Frente del cajón.** Una cara lisa, sin etiqueta, del mismo color que el cajón. Es una pieza aparte. Baja por dos ranuras en cola de milano del cuerpo del cajón (0,2 mm de holgura por lado) y hace clic abajo. Con el cajón cerrado no puede salirse, porque la tira de luz queda 0,5 mm por encima. Para quitarlo, saca el cajón y empuja el frente hacia arriba.

**Tirador.** Pieza de PETG translúcido de 25,6 × 8 mm que sobresale 10 mm del frente, con un uñero por debajo. Entra desde detrás del frente (0,2 mm de holgura por lado) y su pestaña queda atrapada entre el frente y los postes del cajón: no lleva pegamento. La luz del LED entra por la pestaña, que mira al interior del cajón.

**Placa `modulo_cajon` (V2).** 40 × 40 × 1,6 mm. Coordenadas en mm desde la esquina superior izquierda, vista por la cara de componentes, con Y hacia abajo.

| Elemento | Centro (X, Y) |
|---|---|
| Taladros M2, Ø2,2 | (2,65, 2,58) y (37,35, 37,53) |
| J1, izquierda | (4,90, 18,34) |
| J2, derecha | (35,13, 20,12) |
| J3, arriba | (20,00, 4,88) |
| J4, abajo | (24,46, 34,85) |
| J5, programación | (26,37, 14,28) |
| J6, LED | (3,55, 32,30) |
| J7, final de carrera | (7,95, 4,12) |

**Final de carrera DM1-01P-30-3** ([plano de Multicomp](https://www.farnell.com/datasheets/2945636.pdf)). Las alturas se miden desde la base del cuerpo.

| Elemento | Medida |
|---|---|
| Cuerpo | 12,8 × 6,5 × 5,8 mm |
| Taladros | 2 de Ø2,2, separados 6,5 mm, a 1,5 mm de la base |
| Patillas | COM, NO, NC, cada 5,08 mm |
| Palanca libre / al conmutar | 10,4 ±0,8 / 8,8 ±0,8 mm |

## 4. Impresión

Todo en PETG, con boquilla de 0,4 mm (supuesta). Los STL ya están orientados sobre la cama y, según el modelo, no necesitan soportes.

| Pieza | Por módulo | Sobre la cama | Perímetros | Relleno |
|---|---|---|---|---|
| `armazon` | 1 | El frente | 4 | 25 % |
| `cajon` (cuerpo) | 1 | Su base | 3 | 15 % |
| `frente` | 1 | Boca abajo, con la cara lisa en la cama. Copia la textura de la cama | 3 | 100 % |
| `tirador` | 1 | Su pestaña plana, en PETG translúcido | 2 | 100 % |
| `luz` | 1 | Su cara inferior, en PETG translúcido | 2 | 100 % |
| `soporte` (del final de carrera) | 1 | Su cara plana más grande | 4 | 50 % |

La guía del cajón deja bajo su suelo un puente de unos 17 mm. Ya existía, pero ahora queda abierto por delante y PrusaSlicer avisa de sus apoyos: revisa esa zona en el primer cajón. Imprime **un** cajón, **un** frente, **un** tirador y **una** tira de luz antes de hacer el resto, para comprobar el clic del frente, la sujeción del tirador y el brillo real.

### Antes de imprimir un armazón entero

Los tramos de prueba ya están cortados a 35 mm en [`prueba_union/`](../Mecanica/cajon_1x1/prueba_union/). Cada archivo 3MF trae dos piezas iguales, con el frente sobre la cama y el valor de «Apriete de la unión» grabado en el costado. Contienen el clip y la primera zona ajustada.

1. Abre `dos_tramos_apriete_-0.10.3mf`, el valor actual del modelo. Usa el perfil de la impresora con boquilla de 0,4 mm, capa de 0,2 mm, PETG, 4 perímetros, 25 % de relleno y **sin soportes**. Son unos 38 g.
2. Deja un tramo quieto con el frente hacia ti. Mete el otro desde delante, con su ranura izquierda sobre la lengüeta derecha del primero, hasta el clic. Deben entrar a mano y quedar sin juego. Prueba también la unión de arriba.
3. Si bailan, imprime el archivo siguiente hacia arriba (-0,05; 0,00; +0,05). Si se atascan, el siguiente hacia abajo (-0,15; -0,20).
4. Encaja y suelta el clip varias veces.
5. Pon el valor elegido en el modelo y reexporta `armazon` antes de imprimirlo entero.

| Apriete | Holgura por flanco en el modelo |
|---|---|
| -0,20 | 0,20 mm |
| -0,15 | 0,15 mm |
| **-0,10** (actual) | 0,10 mm |
| -0,05 | 0,05 mm |
| 0,00 | 0 |
| +0,05 | Interferencia de 0,05 mm |

**Resultado del 28 de diciembre.** Jaime imprimió los tramos (se recomendó el de -0,10): encajan bien, pero bailan un poco. Calculado con el modelo, apretar solo la cola de milano no basta: entre las caras de dos armazones quedan 0,2 mm y el vecino pivota sobre la lengüeta. Vaivén en la esquina lejana del vecino, moviéndolo arriba y abajo, con dos zonas ajustadas (armazón entero) y las medidas exactas del modelo:

| Unión | Apriete -0,10 | Apriete -0,05 | Apriete 0,00 |
|---|---|---|---|
| Actual, un raíl | 1,7 mm | 1,3 mm | 0,9 mm |
| Dos raíles por lado | 1,0 mm | 0,7 mm | 0,5 mm |
| Un raíl con apoyos en las caras | 0,9 mm | 0,45 mm | 0 |

Los **apoyos** son resaltes de 0,1 mm con rampas, a los dos lados de cada cola de milano y a la altura de la zona ajustada. Cierran los 0,2 mm entre caras y solo tocan en la posición final. No afectan a los pasos de cable, al clip ni al cajón. Están en los archivos `dos_tramos_apriete_*_con_apoyos.3mf`: **empieza por -0,05**. Si entra forzado, pasa al de -0,10; si aún baila, al de 0,00. Aún no están en el modelo: se añadirán cuando la prueba los confirme.

**Para gastar menos plástico**, usa `prueba_minima_*.3mf`: solo los dos costados que se unen, con el mismo perfil, clip y apoyos. Son unos 11 g frente a 38 g, y unos 45 min frente a 2 h 15 min o 2 h 30 min (estimado con PrusaSlicer, no con Bambu Studio). Son altas y estrechas: ponles un borde (*brim*) de 5 mm. Solo prueban la unión lateral; la de arriba usa el mismo perfil. Se pueden ver en 3D en <https://claude.ai/artifact/FzDwdtuaoA9NxvYpZboqiD> (privado del autor).

**Resultado del 1 de enero de 2027.** Con 0,05 mm (archivo sin confirmar) sigue bailando mucho y Jaime pide 0,02. Son milímetros por flanco: 0,05 en cada lado de la lengüeta, 0,10 entre los dos. Los apoyos quedan a 0 en el modelo. Vaivén calculado en el borde de la prueba mínima, subiendo y bajando, según lo que la impresión salga más suelta que el modelo:

| La impresión sale | Holgura 0,05 | Holgura 0,02 | Apriete +0,03 |
|---|---|---|---|
| Exacta | 0,9 mm | 0,4 mm | 0 |
| 0,03 mm más suelta por cara | 1,4 mm | 1,2 mm | 0,3 mm |
| 0,05 mm más suelta por cara | 1,5 mm | 1,5 mm | 0,85 mm |

`prueba_minima_-0.02.3mf` lleva la pareja con 0,02. `prueba_minima_-0.02_y_+0.03.3mf` añade una segunda lengüeta que, con la misma ranura, aprieta 0,03 mm por flanco. El apriete de una pareja es la media de los de sus dos piezas. Son unos 11 y 17 g con borde.

El segundo raíl se descarta de momento: quita menos juego, añade rozamiento y el de abajo obligaría a subir otra franja del suelo del cajón.

El plástico engorda algo al imprimir, así que la holgura real será menor. Usa el mismo filamento y perfil que en los armazones. El armazón entero tiene dos zonas ajustadas por lengüeta y el tramo solo una: costará más de deslizar. El tramo tampoco prueba el bloqueo del clip por el cajón.

### Material adicional por módulo

- 4 tornillos **M2×8** y 4 insertos M2. Los M2×6 de `bom_5_cajones.md` son cortos para el final de carrera, que mide 5,8 mm de grueso.
- Cable del LED de **250 mm**: el recorrido hasta J6 es de unos 210 mm.
- Latiguillos de **70 mm**: los conectores vecinos quedan a unos 20 mm entre centros y el recorrido dibujado mide unos 45 mm. Puede que baste con menos: prueba uno antes de hacer más.

> ⚠️ **El latiguillo lleva medio giro.** Los conectores de dos placas vecinas quedan girados 180° entre sí. El hilo rojo va al pin 1 en los **dos** extremos. Un cable plano montado sin ese medio giro uniría el pin 1 (GND) con el pin 6 (+5 V): un cortocircuito. Compruébalo con el multímetro antes de enchufarlo.

## 5. Qué se ha comprobado (solo por cálculo)

| Comprobación | Resultado |
|---|---|
| Piezas en reposo | Sin choques, también con el frente, el tirador y el LED |
| Abrir el cajón de 0 a 84 mm | Sin choques, salvo el tope de cierre, que debe rozar |
| Bajar el frente por sus ranuras | Libre hasta el clic; los resaltes aprietan unos 0,3 mm |
| Tirador montado | Entra libre por detrás; 0,1 mm de juego hacia delante y hacia atrás |
| Deslizar y encajar un módulo (simulado) | Entra hasta el final, con un pico aproximado de 19 N |
| Paso del cable plano, recto entre conectores | Sin tocar paredes, con 0,5 mm de sobra por lado |
| Clip con 5 N de empuje | Margen 2,35 (mínimo exigido, 2) |
| Clip con 8 N de empuje | Margen 1,43: **no llegaba** al mínimo de 1,5. Se bajó la carga porque 8 N lo doblaba 1,52 mm, el doble de lo necesario |
| Clip mal impreso | Podría romperse hacia 0,8 veces la carga de prueba de 5 N |
| Movimiento completo | **Marca contacto** entre armazones y con el cajón. Se atribuye al clip y al tope del cajón, que deben rozar; sin confirmar |

Sin comprobar: el brillo a través del tirador, si el tirador traquetea, la fuerza del clic del frente, la fuerza que aguanta el clip al tirar del módulo, el bloqueo del clip por el cajón y el desgaste con el uso.

## 6. Pendiente

| # | Asunto | Qué hace falta |
|---|---|---|
| 1 | **J1 y J2 quedan en espejo.** La placa mira hacia atrás: vista de frente, J1 (izquierda) está a la derecha. Sin corregirlo, el mapa de posiciones sale invertido | Decidir si se intercambian izquierda y derecha en el firmware. Girar la placa invertiría arriba y abajo |
| 2 | Zona trasera de 25 mm | Medir el conector con el cable enchufado y doblado: hay unos 11 mm libres detrás de los conectores de la placa |
| 3 | Holguras de la unión | Imprimir y probar los tramos de `prueba_union/` (§4) |
| 4 | Módulo base | La placa `base_perforada` actual (50 × 36 mm) no cabe en los 46 mm interiores. Faltan también las medidas de la plaquita USB-C |

## 7. Diferencias con el documento 02

El `02_diseno_hardware.md` §11 no se ha modificado. Si se aprueba este diseño, hay que actualizarlo:

| Asunto | Documento 02 | Este diseño |
|---|---|---|
| Profundidad | 130 mm | 135 mm |
| Zona trasera | 20 mm | 25 mm |
| Armazón en la cama | Sobre la cara trasera | Sobre el frente (al revés necesitaría soportes) |
| Tope de la unión | Ranura cerrada en los últimos 3 mm | Ranura abierta en los dos extremos, con clip |

El `03_diseno_pcb.md` habla además de una placa de ~30 × 30 mm con la muesca de los conectores hacia el centro. La V2 mide 40 × 40 mm y las muescas miran hacia el borde.
