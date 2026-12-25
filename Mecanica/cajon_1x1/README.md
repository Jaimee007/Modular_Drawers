# Archivos 3D del módulo 1×1

Medidas, impresión y pendientes: [`docs/09_diseno_mecanico.md`](../../docs/09_diseno_mecanico.md). **Imprime primero la pieza de prueba que se explica allí.**

| Carpeta | Contenido |
|---|---|
| `stl/` | Las cuatro piezas de un módulo, en mm y orientadas para imprimir |
| `step/` | Las mismas piezas y `conjunto.step` (dos módulos unidos), para FreeCAD, Fusion, etc. |
| `prueba_union/` | Dos tramos frontales de 35 mm por archivo, uno por cada valor de apriete, y el script que los genera |
| `fuente/` | Archivos originales del modelo paramétrico de 3D Builds (versión `1798200541-df1c`) |

Los STL y STEP son una copia: si cambias el modelo, hay que volver a exportarlos. Los tramos salen de `step/armazon.step`: después, ejecuta también `prueba_union/generar_tramos.py`.
