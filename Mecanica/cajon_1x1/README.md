# Archivos 3D del módulo 1×1

Medidas, impresión y pendientes: [`docs/09_diseno_mecanico.md`](../../docs/09_diseno_mecanico.md). **Imprime primero la pieza de prueba que se explica allí.**

| Carpeta | Contenido |
|---|---|
| `stl/` | Las seis piezas de un módulo, en mm y orientadas para imprimir |
| `step/` | Las mismas piezas y `conjunto.step` (dos módulos unidos), para FreeCAD, Fusion, etc. |
| `prueba_union/` | Dos tramos frontales de 35 mm por archivo, uno por cada valor de apriete, con y sin apoyos en las caras; la prueba mínima, con solo los dos costados, y el script que genera todo |
| `fuente/` | Archivos originales del modelo paramétrico de 3D Builds (versión `1798387439-cc9d`) |

Los STL y STEP son una copia: si cambias el modelo, hay que volver a exportarlos. Los tramos salen de `step/armazon.step`: después, ejecuta también `prueba_union/generar_tramos.py`.
