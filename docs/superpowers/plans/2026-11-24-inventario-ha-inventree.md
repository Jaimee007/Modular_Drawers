# Inventario: Home Assistant ↔ InvenTree y panel — plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que Home Assistant busque y descuente piezas en InvenTree, sincronice las ubicaciones A1, B3… y muestre la cajonera en un panel propio, todo contra **cajones simulados** mientras no exista el firmware del controlador.

**Architecture:** Una integración propia de HA (`custom_components/cajonera`) con dos capas. La capa `logic/` es Python puro, sin importar `homeassistant`: cliente de InvenTree, búsqueda, retirada, sincronización, existencias bajas y un simulador de cajones. Se prueba con pytest. La capa de pegamento registra los servicios `cajonera.*` y dos sensores. Un archivo JavaScript de Lovelace (`cajonera-card`) dibuja el panel y llama a esos servicios.

**Tech Stack:** Python 3.13, aiohttp (viene con HA), pytest + pytest-asyncio + aioresponses; JavaScript ES2022 sin dependencias, probado con `node --test` (Node 24).

**Spec:** [docs/09_gestion_inventario.md](../../09_gestion_inventario.md)

## Global Constraints

- InvenTree es la única fuente del inventario. HA no persiste existencias, solo cachés recalculables (§2.1).
- La ubicación de InvenTree se ata al cajón por `metadata.cajonera.direccion` (entero, base = `0`), nunca por el nombre (§2.1, §5.1).
- Nombre de cajón: `letra(y) + (x + 1)`, con la base en `(0,0)` = `A1` y las filas creciendo hacia arriba (§3.1). Un cajón doble toma el nombre de su módulo principal (izquierda/abajo).
- Ubicación padre en InvenTree: **`Cajonera`**.
- Cajón sin posición o desconectado: la ubicación se renombra a **`Cajón NN (sin posición)`**, con NN la dirección (§5.2). Nunca se borra.
- Renombrados en dos pasos, pasando por el nombre temporal **`_dirNN`** (§5.2).
- Ante cualquier ambigüedad en una retirada por texto, **no se escribe** en InvenTree (§4.3).
- Máximo **10** cajones encendidos a la vez. La búsqueda dura **30 s**. El contexto de "he cogido…" dura **2 min**. Las existencias bajas se sondean cada **5 min** (§4, §6).
- Una pieza está baja si `minimum_stock > 0` y `existencia total < minimum_stock` (§6).
- Cada petición de HA a InvenTree tiene un timeout de **3 s**. La respuesta de un servicio debe llegar en menos de 4 s, que es lo que espera la Lambda (§4.4).
- Los puntos de entrada son los servicios **`cajonera.inventario_buscar`** y **`cajonera.inventario_retirar`** (decisión del constructor, permitida por §12: sustituyen a "los scripts `inventario_*`").
- Idioma: los documentos de `docs/` en **español**, como el resto del repo. Los identificadores y comentarios de código, y los mensajes de commit, en **inglés**, como `firmware/`. Las frases que dice el sistema, en español y **exactamente** como en este plan.
- Commits: el usuario aprueba este plan con sus pasos de commit. Cada commit va en su tarea y **nunca se hace push**.

## Review Focus

1. **Cantidades decimales de InvenTree** (`"40.00000"`): las frases dicen `40`, no `40.0`. Con decimales se usa coma (`2,5`). → Tarea 4.
2. **Existencias fuera de la cajonera** (sin ubicación o en una ubicación que no cuelga de `Cajonera`): ni se encienden ni rompen la frase. → Tarea 4.
3. **InvenTree caído o lento:** los servicios devuelven la frase `"No puedo consultar el inventario ahora mismo."` en vez de lanzar una excepción, y lo hacen dentro del timeout. → Tareas 4 y 5.
4. **Cantidad no válida por voz** (0, negativa, ausente): `"Dime cuántas has cogido."`, sin escribir nada. → Tarea 5.
5. **Texto de búsqueda vacío o solo espacios:** `"¿Qué quieres buscar?"`, sin llamar a InvenTree. → Tarea 4.

---

## Estructura de archivos

```
homeassistant/
├── pyproject.toml                         ← config de pytest (asyncio_mode = auto)
├── requirements-dev.txt                   ← pytest, pytest-asyncio, aiohttp, aioresponses
├── custom_components/cajonera/
│   ├── manifest.json
│   ├── __init__.py                        ← setup YAML, servicios, sondeo (pegamento HA)
│   ├── sensor.py                          ← sensor.cajonera_mapa, sensor.cajonera_existencias_bajas
│   ├── services.yaml                      ← descripción de los servicios en la UI de HA
│   └── logic/                             ← Python puro, NO importa homeassistant
│       ├── __init__.py
│       ├── models.py                      ← dataclasses compartidas
│       ├── naming.py                      ← nombre de cajón
│       ├── phrases.py                     ← formato de cantidades y listas en español
│       ├── inventree.py                   ← cliente REST de InvenTree
│       ├── search.py                      ← búsqueda y contenido de un cajón
│       ├── withdraw.py                    ← retirada por texto y por existencia
│       ├── sync.py                        ← sincronización de ubicaciones
│       ├── low_stock.py                   ← informe de existencias bajas
│       └── simulator.py                   ← cajones simulados (hace de controlador)
├── tests/
│   ├── conftest.py                        ← añade custom_components/cajonera al sys.path
│   ├── fakes.py                           ← FakeInventory en memoria
│   └── test_*.py
├── www/
│   ├── cajonera-layout.js                 ← funciones puras del panel
│   ├── cajonera-card.js                   ← la tarjeta de Lovelace
│   └── tests/cajonera-layout.test.mjs
└── configuration.example.yaml             ← ejemplo de configuración para copiar a HA
```

Los tests importan con `from logic.naming import drawer_name`, porque `conftest.py` añade `homeassistant/custom_components/cajonera` al `sys.path`. Así nunca se ejecuta `cajonera/__init__.py`, que importa `homeassistant`. Dentro de `logic/`, los módulos se importan entre sí con imports relativos (`from .models import Part`).

Todos los comandos de Python se ejecutan desde `homeassistant/`: `python -m pytest -q`.

---

### Task 1: Actualizar la documentación existente (§11 de la spec)

**Files:**
- Modify: `docs/01_especificacion_funcional.md` (§2.1 F4/F5, §2.3 R6, §4.1, §6, §7, §8 A9, requisitos I1–I7)
- Modify: `docs/02_diseno_hardware.md` (§1 dibujo, §7.5 punto 2, §8.3 `SET_LED`)
- Modify: `docs/04_diseno_software.md` (§2 estructura, §4.2 error nuevo, §5.1, §5.2)
- Modify: `docs/09_gestion_inventario.md` (§12: anotar las decisiones de este plan)
- Modify: `README.md` (índice)

- [ ] **Paso 1: `01`.**
  - F4: "El contenido de cada cajón (piezas y existencias) está en InvenTree". F5: la búsqueda consulta InvenTree.
  - Añadir una subsección §2.4 "De inventario" con I1–I7 copiados de `09` §1.1.
  - §4.1: añadir las filas S1–S4 de `09` §7.2.
  - §6: sustituir "Texto de contenido" por "Nombre en la matriz (A1, B3…)".
  - §7: quitar la fila "Contar unidades o avisar de existencias bajas".
  - R6 y A9: "las existencias y ubicaciones sobreviven porque viven en InvenTree".
  - Cada cambio enlaza a `09_gestion_inventario.md`.
- [ ] **Paso 2: `02`.**
  - §7.5, punto 2: "La base va en la **esquina inferior izquierda** (cajón A1), lo exige la matriz de nombres (`09` §3.1). Se acepta más caída de tensión en el cajón más lejano; la mitigación es el punto 1".
  - §1: redibujar el ASCII con BASE abajo a la izquierda.
  - §8.3 `SET_LED`: añadir los efectos "alternar dos colores" y "N destellos y volver al estado anterior".
- [ ] **Paso 3: `04`.**
  - §5.1: quitar `text.cajon_NN_contenido` y añadir "nombre en la matriz, calculado por el controlador".
  - §5.2: remitir a los servicios `cajonera.inventario_*` de `09`.
  - §4.2: añadir la fila "Módulo con x < 0 o y < 0 → error de montaje *fuera de la retícula*".
  - §2: añadir `homeassistant/custom_components/cajonera/` y `homeassistant/www/` al árbol.
- [ ] **Paso 4: `09` §12.** Añadir una línea que diga que los puntos de entrada son los servicios `cajonera.inventario_buscar` / `cajonera.inventario_retirar` de la integración propia, y que el panel es la tarjeta `cajonera-card`.
- [ ] **Paso 5: `README.md`.** Añadir a la tabla "Qué es y cómo está diseñado" la fila `| 09 | [gestión de inventario](docs/09_gestion_inventario.md) | **¿Cómo se integra con InvenTree, HA y Alexa?** Búsqueda, existencias, matriz A1/B3, señalización | …cambia la integración |`. Añadir `homeassistant/` a "Código y herramientas".
- [ ] **Paso 6: comprobar.** Ejecutar `grep -n "text.cajon_NN_contenido\|en el centro" docs/*.md`. Esperado: solo coincidencias dentro de `09` (que lo cita como cambio) o del archivo histórico.
- [ ] **Paso 7: commit.**

```bash
git add README.md docs/01_especificacion_funcional.md docs/02_diseno_hardware.md docs/04_diseno_software.md docs/09_gestion_inventario.md docs/superpowers/plans/
git commit -m "Document inventory management with InvenTree and update specs"
```

---

### Task 2: Andamiaje, modelos y nombre de cajón

**Files:**
- Create: `homeassistant/pyproject.toml`, `homeassistant/requirements-dev.txt`, `homeassistant/tests/conftest.py`
- Create: `homeassistant/custom_components/cajonera/logic/__init__.py` (vacío), `logic/models.py`, `logic/naming.py`, `logic/phrases.py`
- Test: `homeassistant/tests/test_naming.py`, `homeassistant/tests/test_phrases.py`

**Interfaces:**
- Produces, en `logic/models.py` (todas `@dataclass(frozen=True)`):
  - `Drawer(address: int, x: int | None, y: int | None, width: int = 1, height: int = 1, error: str | None = None)`. `x`/`y` a `None` significa "sin posición". `error` toma los valores `"duplicada"`, `"fuera_reticula"`, `"pareja"` o `None`.
  - `Location(pk: int, name: str, address: int | None)`. `address` sale de `metadata.cajonera.direccion`.
  - `Part(pk: int, name: str, minimum_stock: float, total_stock: float)` con la propiedad `is_low -> bool`.
  - `StockItem(pk: int, part_pk: int, part_name: str, quantity: float, location_pk: int | None)`.
- Produces, en `logic/naming.py`:
  - `drawer_name(x: int, y: int) -> str | None`: `None` si `x < 0` o `y < 0`.
  - `unplaced_name(address: int) -> str`: `"Cajón 17 (sin posición)"`.
  - `temp_name(address: int) -> str`: `"_dir17"`.
  - `ROOT_LOCATION = "Cajonera"`.
- Produces, en `logic/phrases.py`:
  - `fmt_qty(q: float) -> str`: `40.0 → "40"`, `2.5 → "2,5"`.
  - `join_es(items: list[str]) -> str`: `["a"] → "a"`, `["a","b"] → "a y b"`, `["a","b","c"] → "a, b y c"`.

- [ ] **Paso 1: andamiaje.**
  - `requirements-dev.txt`: `pytest`, `pytest-asyncio`, `aiohttp`, `aioresponses`.
  - `pyproject.toml`: `[tool.pytest.ini_options] asyncio_mode = "auto"`, `testpaths = ["tests"]`.
  - `conftest.py`: `sys.path.insert(0, str(Path(__file__).parents[1] / "custom_components" / "cajonera"))`.
  - Ejecutar `pip install -r requirements-dev.txt`.
- [ ] **Paso 2: tests que fallan.**

```python
# test_naming.py
@pytest.mark.parametrize("x,y,name", [(0,0,"A1"), (3,0,"A4"), (1,2,"C2"), (0,25,"Z1"), (0,26,"AA1")])
def test_drawer_name(x, y, name): assert drawer_name(x, y) == name
@pytest.mark.parametrize("x,y", [(-1,0), (0,-1)])
def test_outside_grid_has_no_name(x, y): assert drawer_name(x, y) is None
def test_unplaced_name(): assert unplaced_name(17) == "Cajón 17 (sin posición)"
def test_temp_name(): assert temp_name(17) == "_dir17"
def test_part_is_low():
    assert Part(1, "M3", minimum_stock=20, total_stock=17).is_low
    assert not Part(1, "M3", minimum_stock=20, total_stock=20).is_low
    assert not Part(1, "M3", minimum_stock=0, total_stock=0).is_low

# test_phrases.py
@pytest.mark.parametrize("q,s", [(40.0,"40"), (40,"40"), (2.5,"2,5"), (0.0,"0")])
def test_fmt_qty(q, s): assert fmt_qty(q) == s
def test_join_es():
    assert join_es(["el B3"]) == "el B3"
    assert join_es(["el B3", "el C1"]) == "el B3 y el C1"
    assert join_es(["a", "b", "c"]) == "a, b y c"
```

- [ ] **Paso 3:** ejecutar `python -m pytest -q`. Esperado: FAIL (ModuleNotFoundError).
- [ ] **Paso 4: implementar** `models.py`, `naming.py` y `phrases.py` con las firmas de *Interfaces*. Las letras van al estilo de hoja de cálculo (base 26 biyectiva: Z, AA, AB…).
- [ ] **Paso 5:** ejecutar `python -m pytest -q`. Esperado: PASS.
- [ ] **Paso 6: commit.** Mensaje: `Add drawer naming and shared models for the HA integration`.

---

### Task 3: Cliente de InvenTree y doble en memoria

**Files:**
- Create: `homeassistant/custom_components/cajonera/logic/inventree.py`
- Create: `homeassistant/tests/fakes.py`
- Test: `homeassistant/tests/test_inventree.py`

**Interfaces:**
- Consumes: `Part`, `StockItem`, `Location` (Tarea 2).
- Produces: `class InvenTreeError(Exception)` y `class InvenTreeClient(session: aiohttp.ClientSession, base_url: str, token: str, timeout: float = 3.0)`, con estos métodos `async`:
  - `search_parts(text: str, limit: int = 10) -> list[Part]` → `GET /api/part/?search=<text>&limit=<limit>&active=true`.
  - `get_part(pk: int) -> Part` → `GET /api/part/<pk>/`.
  - `stock_for_part(part_pk: int) -> list[StockItem]` → `GET /api/stock/?part=<pk>&part_detail=true`.
  - `stock_in_location(location_pk: int) -> list[StockItem]` → `GET /api/stock/?location=<pk>&cascade=false&part_detail=true`.
  - `get_stock(pk: int) -> StockItem` → `GET /api/stock/<pk>/?part_detail=true`.
  - `remove_stock(stock_pk: int, quantity: float, notes: str) -> None` → `POST /api/stock/remove/`, cuerpo `{"items":[{"pk":..,"quantity":..}],"notes":..}`.
  - `ensure_root() -> int`: busca `GET /api/stock/location/?name=Cajonera&parent=null` (o `structural`). Si no existe, la crea con `POST /api/stock/location/`. Devuelve su `pk`.
  - `child_locations(parent_pk: int) -> list[Location]`: el listado más `GET /api/stock/location/<pk>/metadata/` de cada una, de donde sale `address`.
  - `create_location(parent_pk: int, name: str, address: int) -> Location`: `POST` seguido de `PATCH .../metadata/` con `{"metadata":{"cajonera":{"direccion":address}}}`.
  - `rename_location(pk: int, name: str) -> None` → `PATCH /api/stock/location/<pk>/`.
  - `low_stock_parts() -> list[Part]` → `GET /api/part/?low_stock=true`.
- Mapeo de campos:
  - `Part.total_stock` sale de `total_in_stock`, y si no está, de `in_stock`.
  - `Part.minimum_stock` sale de `minimum_stock`.
  - `StockItem.part_name` sale de `part_detail.name`.
  - Las cantidades llegan como cadena o como número: se convierten a `float`.
  - Las respuestas pueden ser una lista o `{"results": [...]}`: se aceptan las dos.
- Cabecera: `Authorization: Token <token>`. Cualquier error HTTP, `asyncio.TimeoutError` o `aiohttp.ClientError` se convierte en `InvenTreeError`.
- Produces, en `tests/fakes.py`: `FakeInventory`, con los mismos métodos y firmas sobre diccionarios en memoria, más:
  - el constructor `FakeInventory(parts: list[Part], stock: list[StockItem], locations: list[Location])`;
  - `fail: bool = False`, que hace que todo lance `InvenTreeError`;
  - `removed: list[tuple[int, float]]`, `renamed: list[tuple[int, str]]` y `created: list[Location]`, para las aserciones.
  - `remove_stock` descuenta del `StockItem` y recalcula el `total_stock` del `Part`.
  - `search_parts` hace una búsqueda de subcadena sin distinguir mayúsculas.

- [ ] **Paso 1: tests que fallan** (con `aioresponses`):

```python
async def test_search_parts_maps_fields_and_decimal_strings(): # devuelve {"results":[{"pk":5,"name":"Tornillo M3x8","minimum_stock":"20.00000","total_in_stock":"40.00000"}]}
    ... assert parts == [Part(5, "Tornillo M3x8", 20.0, 40.0)]
async def test_search_parts_accepts_plain_list_response(): ...
async def test_sends_token_header(): ... assert request.headers["Authorization"] == "Token abc"
async def test_remove_stock_posts_items_and_notes(): ... assert json == {"items":[{"pk":9,"quantity":3}],"notes":"cajonera: voz"}
async def test_child_locations_reads_address_from_metadata(): ... assert locs == [Location(11, "B3", 17), Location(12, "Otro", None)]
async def test_http_500_raises_inventree_error(): ...
async def test_timeout_raises_inventree_error(): # aioresponses con exception=asyncio.TimeoutError()
```

- [ ] **Paso 2:** ejecutar `python -m pytest tests/test_inventree.py -q`. Esperado: FAIL.
- [ ] **Paso 3: implementar** `InvenTreeClient` y `FakeInventory`.
- [ ] **Paso 4:** ejecutar `python -m pytest -q`. Esperado: PASS.
- [ ] **Paso 5: commit.** Mensaje: `Add InvenTree REST client with in-memory fake`.

> Antes de dar por buenos los nombres de campo (`total_in_stock`, `low_stock`, el filtro `parent=null`), compruébalos en `<url de InvenTree>/api-doc/` de la versión instalada. Si alguno no existe, cambia **solo** el mapeo dentro de `inventree.py`.

---

### Task 4: Búsqueda y contenido de un cajón

**Files:**
- Create: `homeassistant/custom_components/cajonera/logic/search.py`
- Test: `homeassistant/tests/test_search.py`

**Interfaces:**
- Consumes: `InvenTreeClient` o `FakeInventory` (Tarea 3), `fmt_qty` y `join_es` (Tarea 2), `MAX_LIT = 10`.
- Produces:
  - `Hit(part: Part, stock: StockItem, location: Location)`.
  - `SearchResult(phrase: str, hits: list[Hit], addresses: list[int], part_pks: list[int])`. `addresses` son los cajones que hay que encender (como mucho 10, sin repetir, en el orden de los resultados).
  - `async search(api, text: str, locations: dict[int, Location]) -> SearchResult`. `locations` va de `pk` de ubicación a `Location` y contiene **solo** las hijas de `Cajonera`. Una ubicación sin posición se reconoce porque su nombre empieza por `"Cajón "`.
  - `async drawer_contents(api, location: Location) -> list[Hit]`.
- Frases exactas (de la spec §4.2):

| Caso | `phrase` |
|---|---|
| Texto vacío | `¿Qué quieres buscar?` |
| Ninguna pieza | `No encuentro nada con ese nombre.` |
| Piezas, pero ninguna existencia en la cajonera | `Hay 40 de Tornillo M3x8, pero no está en ningún cajón.` |
| Una pieza, un cajón | `Están en el B3. Quedan 40.` |
| Una pieza, varios cajones | `Hay en el B3 y en el C1, 55 en total.` |
| Varias piezas | `Tornillo M3x8 en el B3, Tornillo M3x12 en el B4 y Tornillo M3x20 en el C1.` (las 3 primeras, cada una con su primer cajón) |
| Pieza baja (se añade, solo con una pieza) | ` Ojo, quedan pocos: 5, y el mínimo es 20.` |
| Existencia a 0 | `Tenías Tornillo M3x8 en el B3, pero no queda ninguno.` (el cajón se enciende igual) |
| Más de 10 cajones (se añade) | ` Hay 14 cajones; enciendo los 10 primeros.` |
| Ubicación sin posición | `Está en el cajón 17, que ahora no está conectado.` (sin encender) |
| `InvenTreeError` | `No puedo consultar el inventario ahora mismo.` |

- [ ] **Paso 1: tests que fallan**, uno por fila de la tabla, con `FakeInventory`. Algunos tests concretos:

```python
async def test_one_part_one_drawer():   # Part(5,"Tornillo M3x8",20,40), StockItem(9,5,"Tornillo M3x8",40.0,11), Location(11,"B3",17)
    r = await search(fake, "m3", locs)
    assert r.phrase == "Están en el B3. Quedan 40."
    assert r.addresses == [17]
async def test_stock_outside_cajonera_is_ignored():  # una existencia con location_pk=None y otra con location_pk=99 (no está en locs)
    assert r.phrase == "Hay 40 de Tornillo M3x8, pero no está en ningún cajón." and r.addresses == []
async def test_blank_text_does_not_call_inventree(): # fake.fail=True; "   " → "¿Qué quieres buscar?"
async def test_inventree_down():                     # fake.fail=True; "m3" → "No puedo consultar el inventario ahora mismo."
async def test_caps_lit_drawers_at_10():             # 14 cajones → len(addresses)==10 y la frase termina en "Hay 14 cajones; enciendo los 10 primeros."
async def test_drawer_contents_lists_hits():
```

- [ ] **Paso 2:** ejecutar `python -m pytest tests/test_search.py -q`. Esperado: FAIL.
- [ ] **Paso 3: implementar.** Las existencias de cada pieza se piden en paralelo con `asyncio.gather`.
- [ ] **Paso 4:** ejecutar `python -m pytest -q`. Esperado: PASS.
- [ ] **Paso 5: commit.** Mensaje: `Add inventory search with spoken answer rules`.

---

### Task 5: Retirada de existencias

**Files:**
- Create: `homeassistant/custom_components/cajonera/logic/withdraw.py`
- Test: `homeassistant/tests/test_withdraw.py`

**Interfaces:**
- Consumes: `search()` y `Hit` (Tarea 4) para resolver el texto, y el cliente (Tarea 3).
- Produces:
  - `Context(part_pk: int, location_pk: int, at: datetime)` y `CONTEXT_TTL = timedelta(minutes=2)`.
  - `WithdrawResult(phrase: str, done: bool, address: int | None, low: bool, context: Context | None)`.
  - `async withdraw_by_text(api, text: str | None, quantity: float | None, drawer: str | None, context: Context | None, now: datetime, locations: dict[int, Location]) -> WithdrawResult`, para la voz.
  - `async withdraw_by_stock(api, stock_pk: int, quantity: float, now: datetime, locations: dict[int, Location]) -> WithdrawResult`, para el panel.
  - `notes` de InvenTree: `"cajonera: voz"` o `"cajonera: panel"`.
- Orden de las reglas (spec §4.3). La primera que encaja gana:
  1. `quantity` vacía o ≤ 0 → `Dime cuántas has cogido.`
  2. Sin `text` y con contexto caducado o ausente → `¿Qué has cogido?`. Sin `text` y con contexto vigente → se usa la pieza y la ubicación del contexto.
  3. El texto coincide con varias piezas → `Hay varias piezas con ese nombre: A, B y C. ¿Cuál?`. Se nombran las 3 primeras con `join_es`.
  4. Ninguna pieza → `No encuentro nada con ese nombre.`
  5. La pieza está en varios cajones: si `drawer` coincide con el nombre de uno, se usa ese. Si no, el del contexto, si es de esa pieza. Si no → `Hay en el B3 y en el C1, ¿de cuál?`
  6. `quantity` mayor que la existencia → `Solo quedan 2 en el B3.`
  7. Se descuenta, se vuelve a pedir la pieza con `get_part` y se responde:
     - Pieza en un solo cajón: `Hecho. Quedan 17.`, o `Hecho. Quedan 17, por debajo del mínimo de 20.` si está baja.
     - Pieza en varios cajones: `Hecho. Quedan 17 en el B3, 30 en total.`, o `Hecho. Quedan 17 en el B3, 30 en total, por debajo del mínimo de 40.`
  - `InvenTreeError` en cualquier paso → `No puedo consultar el inventario ahora mismo.`, con `done=False`.
  - Si `done=True`, `context` es el nuevo contexto (pieza y ubicación) con `at=now`.

- [ ] **Paso 1: tests que fallan**, uno por regla. Además:

```python
async def test_zero_or_negative_quantity_writes_nothing(): # quantity 0, -2, None → "Dime cuántas has cogido." y fake.removed == []
async def test_uses_context_within_two_minutes():           # text=None, context de hace 90 s → descuenta
async def test_expired_context_asks():                      # context de hace 121 s → "¿Qué has cogido?"
async def test_ambiguous_drawer_writes_nothing():           # dos cajones sin contexto → "Hay en el B3 y en el C1, ¿de cuál?" y removed == []
async def test_drawer_name_resolves_ambiguity():            # drawer="b3" (sin distinguir mayúsculas) → descuenta del B3
async def test_low_after_withdraw():                        # 20 → retirar 3, mínimo 20 → "Hecho. Quedan 17, por debajo del mínimo de 20." y low=True
async def test_withdraw_by_stock_never_asks():              # withdraw_by_stock(stock_pk=9, quantity=3) → "Hecho. Quedan 37."
async def test_inventree_down_on_withdraw():
```

- [ ] **Paso 2:** ejecutar `python -m pytest tests/test_withdraw.py -q`. Esperado: FAIL.
- [ ] **Paso 3: implementar.**
- [ ] **Paso 4:** ejecutar `python -m pytest -q`. Esperado: PASS.
- [ ] **Paso 5: commit.** Mensaje: `Add stock withdrawal with ambiguity guard`.

---

### Task 6: Sincronización de ubicaciones

**Files:**
- Create: `homeassistant/custom_components/cajonera/logic/sync.py`
- Test: `homeassistant/tests/test_sync.py`

**Interfaces:**
- Consumes: `Drawer`, `Location`, `drawer_name`, `unplaced_name`, `temp_name` (Tarea 2); `create_location`, `rename_location` (Tarea 3).
- Produces:
  - `Create(name: str, address: int)` y `Rename(pk: int, name: str)`.
  - `SyncPlan(actions: list[Create | Rename], notices: list[str])`.
  - `plan_sync(drawers: list[Drawer], locations: list[Location]) -> SyncPlan`: función pura.
  - `async apply_sync(api, root_pk: int, plan: SyncPlan) -> None`: aplica las acciones en orden.
- Reglas (spec §5.2):
  - Los cajones con `error` no se sincronizan. Aviso: `Cajón 17: error de montaje (duplicada), no se sincroniza.`
  - Un cajón con `x/y` fuera de la retícula (`drawer_name` devuelve `None`) se trata igual, con el error `fuera_reticula`.
  - Nombre deseado: `drawer_name(x, y)`, o `unplaced_name(address)` si `x` es `None`.
  - Una ubicación con dirección que no aparece entre los cajones → nombre deseado `unplaced_name`. Aviso: `Cajón 17 desconectado: su ubicación pasa a «Cajón 17 (sin posición)».`
  - Las ubicaciones con `address=None` se ignoran.
  - Un cajón sin ubicación → `Create`. Aviso: `Cajón 17 añadido como B3.`
  - Todos los renombrados van **primero** a `temp_name`, y después, en una segunda tanda, al nombre definitivo. Aviso: `Cajón 17: B3 → C1.`
  - Si ya está todo bien → `SyncPlan([], [])`.

- [ ] **Paso 1: tests que fallan.**

```python
def test_new_drawer_creates_location(): # Drawer(17,2,1) y ninguna ubicación → [Create("C3",17)]
def test_already_in_sync_is_noop():
def test_swap_uses_temp_names_first():  # Drawer(17,0,1), Drawer(18,0,2); Location(1,"B1",18), Location(2,"C1",17)
    assert plan.actions == [Rename(1,"_dir18"), Rename(2,"_dir17"), Rename(1,"C1"), Rename(2,"B1")]
def test_missing_drawer_becomes_unplaced(): # Location(1,"B3",17) sin Drawer 17 → [Rename(1,"_dir17"), Rename(1,"Cajón 17 (sin posición)")]
def test_drawer_without_position_becomes_unplaced():
def test_error_drawer_is_skipped_with_notice():
def test_outside_grid_is_skipped():         # Drawer(5,-1,0)
def test_location_without_address_is_ignored():
async def test_apply_sync_calls_api_in_order(): # con FakeInventory: comprueba fake.renamed y fake.created
```

- [ ] **Paso 2:** ejecutar `python -m pytest tests/test_sync.py -q`. Esperado: FAIL.
- [ ] **Paso 3: implementar.**
- [ ] **Paso 4:** ejecutar `python -m pytest -q`. Esperado: PASS.
- [ ] **Paso 5: commit.** Mensaje: `Add InvenTree location sync keyed by drawer address`.

---

### Task 7: Informe de existencias bajas

**Files:**
- Create: `homeassistant/custom_components/cajonera/logic/low_stock.py`
- Test: `homeassistant/tests/test_low_stock.py`

**Interfaces:**
- Consumes: `low_stock_parts`, `stock_for_part` (Tarea 3).
- Produces:
  - `LowPart(part: Part, drawers: list[str])`.
  - `LowStockReport(parts: list[LowPart], addresses: set[int])`.
  - `async low_stock_report(api, locations: dict[int, Location]) -> LowStockReport`. Solo cuentan las piezas con `is_low`, aunque la API devuelva otras. `addresses` son los cajones (de la cajonera) que contienen alguna pieza baja.

- [ ] **Paso 1: tests que fallan.**
  - `test_report_lists_low_parts_with_their_drawers`.
  - `test_part_outside_cajonera_is_listed_without_drawers`: aparece en `parts` con `drawers == []` y no añade nada a `addresses`.
  - `test_ignores_parts_that_are_not_low`.
- [ ] **Paso 2:** ejecutar `python -m pytest tests/test_low_stock.py -q`. Esperado: FAIL.
- [ ] **Paso 3: implementar.**
- [ ] **Paso 4:** ejecutar `python -m pytest -q`. Esperado: PASS.
- [ ] **Paso 5: commit.** Mensaje: `Add low-stock report per drawer`.

---

### Task 8: Simulador de cajones

Hace el papel del controlador mientras no haya firmware: guarda el estado del LED de cada cajón y es dueño del temporizador de búsqueda (spec §7.5).

**Files:**
- Create: `homeassistant/custom_components/cajonera/logic/simulator.py`
- Test: `homeassistant/tests/test_simulator.py`

**Interfaces:**
- Consumes: `Drawer`, `drawer_name` (Tarea 2).
- Produces:
  - `DrawerState(drawer: Drawer, name: str | None, mode: str, rgb: tuple[int, int, int], open: bool)`. Los valores de `mode` son `"reposo"`, `"buscado"`, `"buscado_bajo"`, `"encontrado"`, `"abierto"`, `"confirmar_ok"`, `"confirmar_bajo"` e `"identificar"`.
  - `class DrawerSimulator(drawers: list[Drawer], search_seconds: float = 30, found_seconds: float = 2, flash_seconds: float = 1, identify_seconds: float = 3)`, con estos métodos:
    - `drawers() -> list[Drawer]`
    - `states() -> list[DrawerState]`
    - `add_listener(cb: Callable[[], None]) -> None`
    - `search(addresses: list[int], low: set[int]) -> None`: sustituye la búsqueda anterior.
    - `confirm(address: int, low: bool) -> None`
    - `identify(address: int) -> None`
    - `set_open(address: int, is_open: bool) -> None`
  - Colores (de los "colores reservados" de la spec §7.2):

| Modo | `rgb` |
|---|---|
| `reposo` | `(0, 0, 0)` |
| `buscado` | `(0, 0, 255)` |
| `buscado_bajo` | `(255, 120, 0)`; en el panel se muestra como alterno |
| `encontrado`, `confirmar_ok` | `(0, 255, 0)` |
| `confirmar_bajo` | `(255, 120, 0)` |
| `abierto` | `(255, 255, 255)` |
| `identificar` | `(255, 0, 255)` |

  - Prioridad (spec §7.3):
    - `abierto` gana a todo lo demás.
    - Abrir un cajón buscado → `encontrado` durante `found_seconds`, luego `abierto`, y **la búsqueda entera se cancela**: los demás cajones pasan a `reposo`.
    - `confirm` dura `flash_seconds` y luego vuelve al modo anterior.
    - A los `search_seconds`, los cajones buscados pasan a `reposo`.
  - Un cajón doble (`width=2`) es una sola entrada. Su dirección es la del módulo principal.

- [ ] **Paso 1: tests que fallan.** Se usan tiempos cortos (`search_seconds=0.05`, etc.) y `await asyncio.sleep`:
  - `test_search_lights_blue_then_times_out`
  - `test_new_search_replaces_old`
  - `test_low_drawer_uses_low_mode`
  - `test_opening_searched_drawer_shows_found_then_white_and_cancels_others`
  - `test_open_beats_search`
  - `test_confirm_returns_to_previous_mode`
  - `test_listener_called_on_change`
- [ ] **Paso 2:** ejecutar `python -m pytest tests/test_simulator.py -q`. Esperado: FAIL.
- [ ] **Paso 3: implementar** con `asyncio.get_running_loop().call_later`. Hay que cancelar el temporizador previo en cada cambio.
- [ ] **Paso 4:** ejecutar `python -m pytest -q`. Esperado: PASS.
- [ ] **Paso 5: commit.** Mensaje: `Add drawer simulator standing in for the controller`.

---

### Task 9: Integración de HA: servicios y sensores

Pegamento sin lógica propia. No tiene tests automáticos: la comprobación es la prueba manual del paso 4. Toda la lógica está ya probada en `logic/`.

**Files:**
- Create: `homeassistant/custom_components/cajonera/manifest.json`, `__init__.py`, `sensor.py`, `services.yaml`
- Create: `homeassistant/configuration.example.yaml`

**Interfaces:**
- Consumes: todo `logic/`.
- Produces:
  - **Configuración YAML** (`configuration.example.yaml`):
    ```yaml
    cajonera:
      inventree_url: http://192.168.1.10:8000
      inventree_token: !secret inventree_token
      simulated_drawers:            # quitar cuando exista el controlador real
        - {address: 0,  x: 0, y: 0}
        - {address: 3,  x: 1, y: 0}
        - {address: 4,  x: 2, y: 0}
        - {address: 17, x: 0, y: 1, width: 2}
        - {address: 21, x: 2, y: 1}
    ```
  - **`manifest.json`**: `domain: cajonera`, `name: Cajonera`, `version: 0.1.0`, `iot_class: local_polling`, `requirements: []`, `codeowners: []`.
  - **Clase `CajoneraHub`** en `__init__.py`. Guarda en `hass.data["cajonera"]`:
    - el cliente de InvenTree (sesión `async_get_clientsession(hass)`);
    - `root_pk`;
    - `locations: dict[int, Location]`;
    - `context: Context | None`;
    - `low: LowStockReport`;
    - el `DrawerSimulator`.
  - **Al arrancar:** `ensure_root`, después una sincronización y después el primer informe de existencias bajas. Luego, `async_track_time_interval` cada 5 min para el informe.
  - **Servicios** (todos devuelven respuesta, con `SupportsResponse.ONLY` u `OPTIONAL`):

| Servicio | Campos | Respuesta |
|---|---|---|
| `cajonera.inventario_buscar` | `texto: str`, `origen: "alexa"\|"panel"` | `{frase, resultados: [{stock, pieza, cajon, direccion, cantidad, bajo}]}`. Enciende `addresses` con `simulator.search(addresses, low.addresses)` y guarda el contexto si hay un solo resultado |
| `cajonera.inventario_retirar` | `texto?`, `cantidad?`, `cajon?`, `stock?`, `origen` | `{frase, hecho}`. Con `stock`, usa `withdraw_by_stock`; si no, `withdraw_by_text`. Si `hecho`: `simulator.confirm(address, low)` y actualiza el contexto y el informe |
| `cajonera.contenido_cajon` | `direccion: int` | `{cajon, piezas: [{stock, pieza, cantidad, bajo}]}` |
| `cajonera.identificar` | `direccion: int` | — |
| `cajonera.sincronizar_ubicaciones` | — | `{avisos: [...]}`. Cada aviso se publica también como `persistent_notification` |
| `cajonera.redescubrir` | — | Con el simulador, igual que `sincronizar_ubicaciones` |
| `cajonera.simular_apertura` | `direccion: int`, `abierto: bool` | — |

  - **`sensor.cajonera_mapa`**:
    - Estado: el número de cajones.
    - Atributo `cajones`: `[{direccion, nombre, x, y, ancho, alto, modo, rgb, abierto, bajo, error}]`.
    - Se actualiza con el listener del simulador y con cada informe.
  - **`sensor.cajonera_existencias_bajas`**:
    - Estado: el número de piezas bajas.
    - Atributo `piezas`: `[{pieza, total, minimo, cajones}]`.

- [ ] **Paso 1:** escribir `manifest.json`, `services.yaml` (con un `fields` por servicio) y `configuration.example.yaml`.
- [ ] **Paso 2:** escribir `__init__.py` y `sensor.py` según *Interfaces*. Los sensores se cargan con `async_load_platform`.
- [ ] **Paso 3:** comprobar que `logic/` no importa HA. Ejecutar `python -m pytest -q` y `grep -rn "homeassistant" custom_components/cajonera/logic/`. Esperado: PASS y ninguna coincidencia.
- [ ] **Paso 4: prueba manual contra tu HA y tu InvenTree.**
  1. Copiar `custom_components/cajonera` a `<config de HA>/custom_components/`.
  2. Añadir el bloque YAML y `inventree_token` en `secrets.yaml`.
  3. Reiniciar HA.
  4. En **Herramientas de desarrollo → Acciones**, ejecutar en orden:
     - `cajonera.sincronizar_ubicaciones`. Esperado: en InvenTree aparecen `Cajonera/A1, A2, A3, B1, B3` (B1 es el doble), cada una con su dirección en los metadatos.
     - Crear a mano en InvenTree la pieza "Tornillo M3x8", con mínimo 20 y 40 unidades en B1.
     - `cajonera.inventario_buscar` con `texto: m3`. Esperado: `frase: "Están en el B1. Quedan 40."` y en `sensor.cajonera_mapa` el cajón 17 en `buscado`, que vuelve a `reposo` a los 30 s.
     - `cajonera.inventario_retirar` con `cantidad: 25`, sin texto, antes de 2 min. Esperado: `"Hecho. Quedan 15, por debajo del mínimo de 20."` y el cajón 17 con `bajo: true`.
     - Cambiar en el YAML la posición del 17 a `x: 0, y: 2` y reiniciar. Esperado: aviso `Cajón 17: B1 → C1.`, y la ubicación en InvenTree conserva las 15 unidades.
- [ ] **Paso 5: commit.** Mensaje: `Add cajonera Home Assistant integration with simulated drawers`.

---

### Task 10: Tarjeta del panel (`cajonera-card`)

**Files:**
- Create: `homeassistant/www/cajonera-layout.js`, `homeassistant/www/cajonera-card.js`
- Test: `homeassistant/www/tests/cajonera-layout.test.mjs`

**Interfaces:**
- Consumes: los atributos de `sensor.cajonera_mapa` y `sensor.cajonera_existencias_bajas`, y los servicios de la Tarea 9, llamados con `hass.callWS({type: "call_service", domain: "cajonera", service, service_data, return_response: true})`.
- Produces, en `cajonera-layout.js` (módulo ES, sin dependencias):
  - `gridCells(cajones) -> {cols, rows, cells: [{direccion, nombre, col, row, colSpan, rowSpan, rgb, bajo, error}]}`.
    - `col = x + 1` y `row = rows - y - (alto - 1)`, con `rows = max(y + alto)`, para que la fila A quede **abajo**.
    - Los cajones sin posición van a una lista aparte, `unplaced`.
  - `rowLabel(y) -> "A"…`, con la misma regla que `drawer_name`.
  - `fmtQty(q) -> "40" | "2,5"`.
- La tarjeta (`customElements.define("cajonera-card", …)`, sin Lit ni dependencias) sigue el boceto de la spec §8:
  - un buscador con resultados; cada fila lleva un selector de cantidad (1–10 y "otra…") y un botón **Retirar**, que pasa `stock` y `cantidad`;
  - la cuadrícula, con el color de `rgb`, un borde rojo si `bajo` y un borde discontinuo si hay `error`;
  - al tocar una celda: `contenido_cajon` + `identificar`, y se despliega el contenido con su **Retirar**;
  - la lista de existencias bajas;
  - los botones **Redescubrir** y **Sincronizar ubicaciones**.
- La `frase` de cada respuesta se muestra como aviso, con `this.dispatchEvent(new CustomEvent("hass-notification", {detail: {message: frase}, bubbles: true, composed: true}))`.

- [ ] **Paso 1: tests que fallan** (`node:test`):

```js
test("base is bottom-left A1", () => { const g = gridCells([{direccion:0,nombre:"A1",x:0,y:0,ancho:1,alto:1},{direccion:9,nombre:"B1",x:0,y:1,ancho:1,alto:1}]);
  assert.deepEqual(g.cells.find(c=>c.nombre==="A1").row, 2); assert.deepEqual(g.cells.find(c=>c.nombre==="B1").row, 1); });
test("double drawer spans two columns", ...)     // ancho:2 → colSpan 2
test("unplaced drawers are listed apart", ...)   // x:null
test("rowLabel spreadsheet style", ...)          // 0→"A", 25→"Z", 26→"AA"
test("fmtQty", ...)                              // 40→"40", 2.5→"2,5"
```

- [ ] **Paso 2:** ejecutar `node --test homeassistant/www/tests/cajonera-layout.test.mjs`. Esperado: FAIL.
- [ ] **Paso 3:** implementar `cajonera-layout.js`.
- [ ] **Paso 4:** ejecutar `node --test homeassistant/www/tests/cajonera-layout.test.mjs`. Esperado: PASS.
- [ ] **Paso 5:** implementar `cajonera-card.js`, que importa `./cajonera-layout.js`. Se vuelve a pintar cuando cambia el `last_updated` de alguno de los dos sensores, no en cada cambio de `hass`.
- [ ] **Paso 6: prueba manual.**
  1. Copiar `www/*.js` a `<config de HA>/www/`.
  2. En **Ajustes → Paneles → Recursos**, añadir `/local/cajonera-card.js` como *JavaScript module*.
  3. Crear un panel con `type: custom:cajonera-card`.
  4. Comprobar:
     - la cuadrícula coincide con el YAML (A abajo, B1 doble);
     - buscar "m3" pinta el B1 de azul y lo lista;
     - **Retirar 1** muestra "Hecho. Quedan 14…";
     - tocar el B1 muestra su contenido;
     - `cajonera.simular_apertura` con el 17 lo pinta de verde y después de blanco.
  5. Probar con el móvil (app de HA) a lo ancho de un teléfono.
- [ ] **Paso 7: commit.** Mensaje: `Add cajonera Lovelace card with search, grid and withdraw`.

---

## Fuera de este plan (planes siguientes)

1. **Alexa:**
   - cambiar la Lambda (Python) para que llame a los servicios con respuesta de HA;
   - añadir el respaldo de solo lectura hacia InvenTree (spec §4.4);
   - poner Cloudflare Access en el túnel de InvenTree, con *service token* (spec §2.3).
2. **Controlador real:**
   - sustituir `DrawerSimulator` por un *backend* que lea y mande las entidades de ESPHome (fase 7 de `plan_firmware.md`);
   - añadir los efectos nuevos de `SET_LED` en el firmware.
3. **Señalización que depende del firmware:** S3 (un color por resultado) y S4 (cuenta atrás). El simulador solo representa los modos que necesita el panel.
4. **Versión 2 de la señalización:** S5–S8 y la lista de la compra.
