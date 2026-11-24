# Gestión de inventario

Versión 0.1 (borrador) · Noviembre 2026 · **InvenTree, Home Assistant y Alexa: qué hay, cuánto hay y dónde está**

> **Alcance.** Cómo se integra la cajonera con un inventario real: dónde vive cada dato, quién habla con quién, cómo se busca, cómo se descuentan existencias y cómo se señaliza con el LED RGB. Amplía `01_especificacion_funcional.md` (sustituye su modelo de "descripción de contenido") y se apoya en el controlador de `04_diseno_software.md`.
>
> Los diagramas están en **Mermaid**. GitHub los dibuja directamente; en VS Code hace falta la extensión *Markdown Preview Mermaid Support*.

---

## 1. Qué se quiere conseguir

Preguntar **"Alexa, ¿dónde están los tornillos M3?"** o escribir "M3" en el panel de Home Assistant, y que:

1. el sistema diga **en qué cajón está** ("en el B3, quedan 40"),
2. ese cajón **se ilumine**,
3. y al decir **"he cogido 3 tornillos M3"** se descuenten del inventario y, si quedan pocos, **avise por voz y lo marque en rojo** en el panel.

El panel de Home Assistant muestra la cajonera **como es físicamente**, con cada cajón nombrado como en una hoja de cálculo (A1, A2… B1, B2…). Ese mismo nombre es la ubicación en InvenTree, así que lo que ves en el panel, lo que dice Alexa y lo que pone InvenTree coinciden siempre.

### 1.1 Objetivos

| # | Objetivo |
|---|---|
| **I1** | InvenTree es la **única** fuente del inventario: piezas, existencias, mínimos y ubicación |
| **I2** | Cada cajón es una ubicación de InvenTree, nombrada por su posición en la matriz (A1, B3…) |
| **I3** | Buscar por voz (Alexa) o por texto (panel de HA) da **el mismo resultado** y enciende el cajón |
| **I4** | Se pueden registrar retiradas por voz ("he cogido 3…") **y desde el panel de HA**, y se descuentan en InvenTree |
| **I5** | Una pieza por debajo de su mínimo se avisa por voz (si la operación vino de Alexa) y se marca en rojo en el panel |
| **I6** | Si un cajón cambia de sitio, su ubicación en InvenTree **se renombra sola**, conservando las existencias |
| **I7** | Si Home Assistant no responde, Alexa **todavía sabe decir dónde está algo** (sin encender nada) |

### 1.2 Lo que no se busca

| No | Por qué |
|---|---|
| Duplicar el inventario en Home Assistant | Dos inventarios acaban diciendo cosas distintas. HA solo guarda lo que necesita para pintar (estado de existencias bajas) y lo recalcula desde InvenTree |
| Gestionar compras, proveedores o precios desde HA o Alexa | Para eso está la interfaz web de InvenTree |
| Que la luz al abrir dependa de InvenTree | **R1** sigue intacto: abrir un cajón lo ilumina en blanco aunque todo lo demás esté caído |
| Más de una cajonera | Hay un solo controlador y una sola ubicación padre «Cajonera». Con una segunda cajonera, los nombres A1, B3… dejarían de ser únicos; sería un rediseño de §3 y §5 |

### 1.3 Punto de partida

| Pieza | Estado a noviembre de 2026 |
|---|---|
| InvenTree | Desplegado en Docker, **vacío**. No hay datos que migrar: la primera sincronización (§5) crea las ubicaciones y el usuario da de alta las piezas en ellas |
| Alexa | Skill propia con una Lambda **en Python** que **ya consulta InvenTree**. Esa consulta es la base del respaldo (§4.4); el resto de la Lambda pasa a llamar a HA. Se mantiene Python |
| Home Assistant | Ya enlazado con Alexa. Aún no hay controlador de la cajonera publicando entidades (fase 7 de `plan_firmware.md`) |
| Red | InvenTree y HA accesibles desde fuera, cada uno por un **túnel de Cloudflare**, **sin Cloudflare Access** todavía. Se añade a InvenTree como parte de este trabajo (§2.3) |

> **Orden de construcción.** La parte de InvenTree, la Lambda y los scripts de HA puede construirse y probarse **antes** de que exista el firmware del controlador, contra entidades de prueba en HA (luces y sensores *template*) que imitan los cajones. Los efectos nuevos del LED (§7.2) y el nombre de la matriz (§3) son trabajo del firmware y entran en las fases 6–8.

### 1.4 Qué sería un fracaso aunque "funcionara"

- Que Alexa y el panel den respuestas distintas a la misma pregunta.
- Que reordenar cajones haga que las existencias "se queden" en el sitio antiguo.
- Que una retirada se registre dos veces, o en la pieza equivocada, sin que el usuario se entere.

---

## 2. Arquitectura

### 2.1 Quién guarda qué

| Dato | Dónde vive | Quién lo cambia |
|---|---|---|
| Piezas, existencias, mínimos | **InvenTree** | El usuario (web de InvenTree) o HA (retiradas por voz/panel) |
| Ubicación de cada existencia (qué cajón) | **InvenTree** | El usuario, al guardar algo |
| Nombre de cada cajón (A1, B3…) | Lo calcula el **controlador** a partir de la posición; HA lo copia a InvenTree | Nadie a mano: sale de la posición física |
| Dirección del cajón (1–31) ↔ ubicación de InvenTree | **InvenTree**, en los metadatos de la ubicación | HA, al sincronizar (§5) |
| Estado del LED, abierto/cerrado, posición | **Controlador** (ESP32), publicado en HA | El propio sistema |
| "Qué cajones tienen algo por debajo del mínimo" | **HA**, como caché recalculada desde InvenTree | HA, por sondeo y tras cada operación |

> **Por qué la dirección y no el nombre ata el cajón a InvenTree.** El nombre cambia si mueves el cajón (deja de ser B3 y pasa a ser C1); la dirección de sus puentes de soldadura no. Atando por dirección, mover un cajón solo **renombra** su ubicación: las existencias le siguen.

### 2.2 Diagrama de conexiones

```mermaid
flowchart LR
    U(["Usuario"])

    subgraph Nube["Nube"]
        ECHO["Altavoz Echo"]
        SKILL["Skill de Alexa"]
        LAMBDA["AWS Lambda<br/>(puente)"]
        CF["Cloudflare<br/>(túneles)"]
    end

    subgraph Casa["Red de casa"]
        HA["Home Assistant<br/>(coordinador)"]
        INV[("InvenTree<br/>en Docker")]
        ESP["Controlador ESP32-C3<br/>(base, cajón A1)"]
        MOD["Módulos CH32V003<br/>(resto de cajones)"]
    end

    U -- voz --> ECHO --> SKILL --> LAMBDA
    U -- panel / buscador --> HA

    LAMBDA -- "1 · API de HA<br/>(token de larga duración)" --> CF
    CF --> HA
    LAMBDA -. "2 · respaldo, solo lectura<br/>(token de InvenTree)" .-> CF
    CF -.-> INV

    HA -- "API REST de InvenTree<br/>(red local)" --> INV
    HA <-- "ESPHome API<br/>(Wi-Fi)" --> ESP
    ESP <-- "bus DATA + SENSE<br/>(latiguillos IDC)" --> MOD
```

| Conexión | Protocolo | Credencial | Notas |
|---|---|---|---|
| Lambda → HA | HTTPS, API REST de HA, por el túnel | Token de larga duración de un usuario de HA dedicado | Camino normal |
| Lambda → InvenTree | HTTPS, API REST, por el túnel | **Service token de Cloudflare Access** + token de un usuario de InvenTree **de solo lectura** | Solo respaldo (§4.4) |
| HA → InvenTree | HTTP(S) por la **red local**, no por el túnel | Token de un usuario de InvenTree con permiso de escritura en existencias y ubicaciones | Menos latencia y no depende de internet |
| HA ↔ ESP32 | API nativa de ESPHome | Clave de cifrado de ESPHome | Ya prevista en `04_diseno_software.md` §5 |

### 2.3 Seguridad de los túneles

| Túnel | Protección | Por qué |
|---|---|---|
| **InvenTree** | **Cloudflare Access**: login por correo (código de un solo uso) para el navegador, y un **service token** para la Lambda | Fuera de casa solo lo usan dos clientes: tú desde el navegador y la Lambda en el respaldo. Access cierra la puerta a todo lo demás antes de que llegue a InvenTree, sin tocar nada en InvenTree. HA no pasa por aquí: habla con InvenTree por la red local |
| **Home Assistant** | **Sin Access.** Login propio de HA con **autenticación en dos pasos** activada, y el usuario de la Lambda sin permisos de administrador | Access rompería lo que ya funciona: la app móvil de HA no sabe pasar la pantalla de login de Access, y la vinculación de Alexa con HA la hacen los servidores de Amazon, que tampoco. Se podría abrir una excepción por rutas, pero las rutas que habría que dejar abiertas (`/api/…`) son justo las que se quieren proteger |

La Lambda manda el service token en dos cabeceras (`CF-Access-Client-Id` y `CF-Access-Client-Secret`), además del token de InvenTree. Los dos se guardan como **variables de entorno cifradas** de la Lambda, nunca en el código.

> **Si más adelante se quiere Access también en HA:** la salida limpia es dejar de exponer HA por túnel propio y usar **Nabu Casa** para la app y Alexa. Queda fuera de este documento.

### 2.4 Los tres papeles

| Pieza | Papel | Lo que **no** hace |
|---|---|---|
| **Lambda** | Traduce entre Alexa y HA: recibe el intent, llama a un script de HA y devuelve la frase que HA le da | No conoce cajones ni reglas de inventario (salvo en el respaldo) |
| **Home Assistant** | **Coordina todo**: consulta InvenTree, decide qué cajones encender, descuenta, comprueba mínimos, compone la frase de respuesta | No guarda inventario |
| **InvenTree** | Guarda el inventario y responde a búsquedas | No sabe nada de LED ni de posiciones físicas, solo nombres y metadatos |

---

## 3. La matriz de cajones

### 3.1 Cómo se nombra un cajón

La **base va en la esquina inferior izquierda** y es el cajón **A1**. Las filas se nombran con letras de abajo arriba; las columnas, con números de izquierda a derecha.

```
  C1   C2   C3
  B1   B2   B3   B4
 [A1]  A2   A3   A4        [A1] = base (ESP32)
```

A partir de la posición `(x, y)` que descubre el SENSE (base en `(0,0)`):

```
nombre = letra(y) + (x + 1)        letra(0) = "A", letra(1) = "B", …
```

| Posición | Nombre |
|---|---|
| (0,0) | A1 (base) |
| (3,0) | A4 |
| (1,2) | C2 |

**Propiedades que da la esquina:**

- **Añadir cajones nunca renombra los existentes.** La cajonera solo puede crecer hacia arriba y hacia la derecha, así que los nombres nuevos se suman.
- **Mover un cajón sí cambia su nombre**, porque cambia su posición. Las existencias le siguen (§5).
- La base solo necesita conectores en sus caras **derecha y superior**.

**Cajones dobles (2×1 o 1×2):** toman el nombre de su **módulo principal**, que es el de la izquierda (o el de abajo), porque los puentes JP7/JP8 apuntan siempre hacia la izquierda o hacia abajo. Un cajón doble que ocupa B2 y B3 se llama **B2**.

**Un módulo con `x < 0` o `y < 0`** (montado a la izquierda o por debajo de la base) no tiene nombre posible: es un **error de montaje** "fuera de la retícula". Se avisa en HA y no se sincroniza con InvenTree.

> **Decisión:** el nombre lo calcula **el controlador**, que ya tiene el mapa y hace las demás validaciones de montaje, y lo publica junto a la posición. HA y el panel lo leen; nadie más lo recalcula, así que no puede haber dos fórmulas distintas.

### 3.2 La base también es un cajón

La base tiene LED y final de carrera (`04_diseno_software.md` §4.4), así que es el cajón A1 a todos los efectos, incluida su ubicación en InvenTree. Como no tiene puentes de dirección, se le asigna la **dirección 0** en los metadatos.

---

## 4. Flujos de funcionamiento

### 4.1 Búsqueda desde Alexa

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant A as Alexa + Lambda
    participant HA as Home Assistant
    participant I as InvenTree
    participant C as Controlador ESP32

    U->>A: "Alexa, pregunta a cajonera dónde están los tornillos M3"
    A->>HA: script inventario_buscar(texto="tornillos M3", origen="alexa")
    HA->>I: buscar piezas "tornillos M3"
    I-->>HA: pieza "Tornillo M3x8"
    HA->>I: existencias de esa pieza, con ubicación
    I-->>HA: 40 uds en B3 (mínimo 20)
    HA->>C: B3 → modo "buscado" (azul, 30 s)
    HA-->>A: frase: "Están en el B3. Quedan 40."
    A-->>U: "Están en el B3. Quedan 40."
    Note over HA: Guarda el contexto: última pieza = Tornillo M3x8, cajón = B3 (2 min)
```

### 4.2 Búsqueda desde el panel de HA

Es **el mismo script** (`inventario_buscar`) con `origen = "panel"`. La única diferencia es dónde se muestra la respuesta: en el panel, como lista de resultados, en vez de en voz.

```mermaid
flowchart TD
    S(["Texto de búsqueda<br/>(voz o panel)"]) --> Q["HA busca piezas en InvenTree"]
    Q --> N{"¿Cuántas piezas<br/>coinciden?"}
    N -- ninguna --> R0["Respuesta: «No encuentro nada con ese nombre»<br/>No se enciende nada"]
    N -- "una o más" --> L["HA pide sus existencias con ubicación"]
    L --> G{"¿Tienen ubicación<br/>en un cajón?"}
    G -- no --> R1["Respuesta: «Hay X, pero no está en ningún cajón»"]
    G -- sí --> M{"¿Más de 10 cajones?"}
    M -- sí --> LIM["Se encienden los 10 primeros<br/>y se dice cuántos hay en total"]
    M -- no --> ON["Se encienden todos en modo «buscado»"]
    LIM --> FR
    ON --> FR["HA compone la respuesta:<br/>cajón(es), cantidad, aviso si está bajo el mínimo"]
    FR --> CTX["Guarda el contexto 2 min<br/>(para «he cogido…»)"]
    CTX --> OUT{"Origen"}
    OUT -- alexa --> V["Frase a la Lambda → voz"]
    OUT -- panel --> P["Lista de resultados en el panel"]
```

**Reglas de la respuesta:**

| Caso | Qué dice |
|---|---|
| Una pieza, un cajón | "Están en el B3. Quedan 40." |
| Una pieza en varios cajones | "Hay en el B3 y en el C1, 55 en total." |
| Varias piezas distintas | Las tres primeras: "Tornillo M3x8 en el B3, M3x12 en el B4 y M3x20 en el C1." Se encienden todas (hasta 10) |
| Pieza por debajo del mínimo | Se añade: "Ojo, quedan pocos: 5, y el mínimo es 20." |
| Pieza sin existencias | "Tenías Tornillo M3x8 en el B3, pero no queda ninguno." El cajón se enciende igual (es donde va) |

### 4.3 "He cogido…"

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant A as Alexa + Lambda
    participant HA as Home Assistant
    participant I as InvenTree
    participant C as Controlador ESP32

    U->>A: "Alexa, dile a cajonera que he cogido 3 tornillos M3"
    A->>HA: script inventario_retirar(texto="tornillos M3", cantidad=3, origen="alexa")
    HA->>HA: resolver la pieza y el cajón (ver tabla)
    HA->>I: retirar 3 uds de la existencia de B3
    I-->>HA: ok, quedan 17
    HA->>I: ¿17 < mínimo de la pieza (20)?
    alt por debajo del mínimo
        HA->>C: B3 → confirmación «bajo mínimo» (2 destellos naranja)
        HA->>HA: marca B3 en rojo en el panel
        HA-->>A: "Hecho. Quedan 17, por debajo del mínimo de 20."
    else por encima
        HA->>C: B3 → confirmación ok (2 destellos verdes)
        HA-->>A: "Hecho. Quedan 17."
    end
    A-->>U: (frase)
```

**Cómo se decide de qué existencia se descuenta:**

| Situación | Qué hace |
|---|---|
| La frase no nombra pieza ("he cogido 3") | Usa la **última pieza buscada**, si fue hace menos de 2 minutos. Si no hay contexto, pregunta qué |
| La pieza está en un solo cajón | Descuenta de ahí |
| La pieza está en varios cajones y uno fue el de la última búsqueda | Descuenta de ese |
| La pieza está en varios cajones y no hay contexto | **No descuenta.** Responde "Hay en el B3 y en el C1, ¿de cuál?" y el usuario repite con el cajón ("…del B3") |
| El texto coincide con varias piezas distintas | **No descuenta.** Pide que concrete |
| La cantidad es mayor que lo que hay | **No descuenta.** "Solo quedan 2 en el B3." |
| La frase nombra un cajón donde no está la pieza ("…del C2") | **No descuenta.** "No hay Tornillo M3x8 en el C2; hay en el B3." Un cajón mal oído nunca se sustituye por otro |
| El nombre dicho coincide exactamente con una pieza | Se usa esa pieza, aunque otras lo contengan ("M3x8" frente a "M3x80"). Las piezas que no están en ningún cajón no cuentan como ambigüedad |

**La ambigüedad se decide por cajón, no por existencia.** InvenTree guarda a menudo varias existencias de la misma pieza en la misma ubicación (lotes, entradas sin fusionar). Para el usuario son un solo cajón: la cantidad disponible es la suma, y la retirada se reparte entre ellas.

**Cada búsqueda sustituye el contexto.** Si la búsqueda no señala una sola pieza, el contexto se borra: un "he cogido 3" posterior pregunta qué, y nunca usa una pieza de una búsqueda anterior.

**Qué cantidad se dice y cuál se compara con el mínimo.** El mínimo se compara siempre con la **existencia total** de la pieza, esté donde esté (es la regla de InvenTree, §6). La respuesta dice lo que queda **en ese cajón** y, si hay más en otros sitios, añade el total: "Quedan 17 en el B3, 30 en total." En el ejemplo del diagrama, toda la pieza está en el B3, así que cajón y total coinciden.

**Desde el panel** no hay ambigüedad posible. Cada fila de resultados y cada línea del contenido de un cajón es **una existencia concreta** (pieza + cajón), y su botón «Retirar» pasa a `inventario_retirar` el identificador de esa existencia, no un texto. Las reglas de la tabla solo se aplican a la voz. La respuesta sale como aviso en pantalla ("Hecho. Quedan 17.") y el cajón hace la misma confirmación S2.

> **Regla de oro:** ante cualquier ambigüedad, **no se escribe nada** en InvenTree. Una retirada en la pieza equivocada es peor que tener que repetir la frase (§1.4).

### 4.4 Respaldo: Home Assistant no responde

```mermaid
flowchart TD
    I(["Intent de Alexa"]) --> T["Lambda llama al script de HA<br/>(timeout 4 s)"]
    T --> OK{"¿Responde?"}
    OK -- sí --> V["Dice la frase de HA"]
    OK -- "no / error" --> K{"¿Qué intent era?"}
    K -- buscar --> B["Lambda consulta InvenTree directamente<br/>(solo lectura, timeout 3 s)"]
    B --> R{"¿Responde?"}
    R -- sí --> F["«Están en el B3. Ahora no puedo encender el cajón.»"]
    R -- no --> X["«No puedo consultar el inventario ahora mismo.»"]
    K -- "he cogido" --> W["«No sé si se ha registrado.<br/>Pregúntame dónde están antes de repetirlo.»"]
```

> **Por qué "no sé si se ha registrado" y no "no he podido".** Si la Lambda se cansa de esperar, HA puede haber descontado ya en InvenTree aunque la respuesta no llegue a tiempo. Decir "vuelve a decírmelo" provocaría una retirada doble (§1.4). La búsqueda siguiente dice cuántos quedan, y con eso el usuario sabe si hace falta repetir. Se descarta que HA deduzca repeticiones por su cuenta, porque también se tragaría una retirada real repetida.

- En el respaldo **nunca se escribe**: la Lambda tiene un usuario de InvenTree de solo lectura. Así no hay dos caminos que descuenten existencias con reglas distintas.
- La respuesta del respaldo puede decir "B3" porque **el nombre del cajón está en InvenTree** (§3). Por eso merece la pena que la ubicación se llame igual que el cajón.
- Los dos timeouts suman 7 s, por debajo de los **8 s** que Alexa espera a una skill.

---

## 5. Sincronización de ubicaciones

### 5.1 Qué hay en InvenTree

```
Cajonera                     ← ubicación padre
├── A1   metadatos: { "cajonera": { "direccion": 0 } }     ← la base
├── A2   metadatos: { "cajonera": { "direccion": 3 } }
├── B3   metadatos: { "cajonera": { "direccion": 17 } }
└── …
```

Cada cajón (no cada módulo: un 2×1 es **una** ubicación) es una ubicación hija de **Cajonera**, con su dirección en los **metadatos** de la ubicación. La dirección es la clave; el nombre se recalcula.

### 5.2 Cuándo y cómo se sincroniza

Se sincroniza **cada vez que el controlador termina un descubrimiento** (al arrancar, al detectar un cambio o al pulsar "Redescubrir"), y también con un botón **"Sincronizar ubicaciones"** en HA.

```mermaid
flowchart TD
    E(["El controlador termina un descubrimiento"]) --> L["HA pide a InvenTree las ubicaciones hijas de «Cajonera»"]
    L --> LOOP["Para cada cajón con nombre válido"]
    LOOP --> F{"¿Hay una ubicación<br/>con su dirección?"}
    F -- no --> CR["Crear ubicación con su nombre y dirección"]
    F -- sí --> SAME{"¿Se llama igual?"}
    SAME -- sí --> NEXT["Nada que hacer"]
    SAME -- no --> REN["Renombrar<br/>(en dos pasos, ver nota)"]
    CR --> NEXT
    REN --> AV["Aviso en HA: «Cajón 17: B3 → C1»"]
    AV --> NEXT
    NEXT --> MISS{"¿Quedan ubicaciones cuya<br/>dirección ya no aparece?"}
    MISS -- sí --> D["NO se borran. Se renombran a<br/>«Cajón 17 (sin posición)» y se avisa en HA"]
    MISS -- no --> FIN(["Fin"])
    D --> FIN
```

**Detalles que hay que respetar:**

| Asunto | Regla |
|---|---|
| **Intercambio de dos cajones** (B3 ↔ C1) | Renombrar en dos pasos: primero cada ubicación afectada a un nombre temporal (`_dir17`), después al definitivo. Evita que dos ubicaciones se llamen igual a la vez |
| **Cajón desconectado o sin posición** | Nunca se borra su ubicación: tiene existencias dentro. Se **renombra** a «Cajón NN (sin posición)», con NN su dirección, para que ningún otro cajón que ocupe ahora su celda comparta nombre con él. Si no, el buscador (y el respaldo de Alexa) mandaría al usuario al cajón equivocado. Una búsqueda que da con él responde "Está en el cajón 17, que ahora no está conectado". Al volver a aparecer, recupera su nombre de matriz |
| **Cuándo se considera desconectado** | Solo cuando lo confirma un **descubrimiento completo**, no por unos sondeos fallidos. Así, un cable flojo un momento no renombra nada |
| **Cajón con error de montaje** (dirección duplicada, fuera de retícula) | No se sincroniza hasta que se corrija. Se avisa en HA |
| **Cajón doble que se separa** (se quita un puente) | El módulo que deja de ser secundario aparece como cajón nuevo → ubicación nueva vacía. El principal conserva la suya |
| **El usuario renombra una ubicación a mano en InvenTree** | La siguiente sincronización la vuelve a poner como toca. El nombre lo manda la posición |

---

## 6. Existencias bajas

**La regla:** una pieza está "baja" cuando su existencia total es **menor que su mínimo** (*minimum stock*, un campo de la pieza en InvenTree). Una pieza sin mínimo definido nunca está baja.

**Cómo se entera HA:**

1. **Después de cada operación** que hace él mismo (retirada), comprueba esa pieza.
2. **Cada 5 minutos** pide a InvenTree la lista de piezas bajas (filtro de existencias bajas de la API de piezas), para recoger cambios hechos desde la web de InvenTree.

**Qué se ve:**

| Dónde | Indicación |
|---|---|
| Panel de HA | El cajón que contiene una pieza baja se dibuja **en rojo**. Al tocarlo, se ve qué pieza y cuánto queda |
| Panel de HA | Una tarjeta "Existencias bajas" con la lista completa |
| Voz | Solo como parte de una respuesta a algo que pidió el usuario (búsqueda o retirada). Alexa no habla sin que se le pregunte |
| LED del cajón | Naranja en las confirmaciones y búsquedas (§7). **No** rojo: el rojo físico ya significa "error de montaje" (`01` §4.1) |

> **Rojo en el panel, naranja en el cajón.** Es una decisión deliberada: en la pantalla el rojo se entiende como "falta algo", pero en el LED el rojo ya está reservado para errores, y el usuario tiene que poder distinguir "este cajón está mal montado" de "a este cajón le quedan pocos".

**Sugerencia:** añadir automáticamente la pieza a la **lista de la compra** de HA cuando baja del mínimo, y quitarla cuando se reponga. Se ve en la app de HA y, si está enlazada, en la lista de Alexa.

---

## 7. Señalización RGB

### 7.1 Estados actuales (de `01` §4.1, no cambian)

| Estado | Color | Lo decide |
|---|---|---|
| Reposo | Apagado | — |
| Abierto | Blanco fijo | El cajón |
| Abierto y buscado | Verde 2 s → blanco | El cajón |
| Sin dirección | Ámbar parpadeo lento | El cajón |
| Buscado | Azul parpadeo | Controlador |
| Error de montaje | Rojo parpadeo | Controlador |
| Identificar | Arcoíris o parpadeo rápido | Controlador |

### 7.2 Propuestas nuevas

Ordenadas por utilidad. **Recomiendo las cuatro primeras para la primera versión**; el resto son ampliaciones.

| # | Modo | Cómo se ve | Para qué | Versión |
|---|---|---|---|---|
| **S1** | **Buscado con existencias bajas** | Azul y naranja alternando | Ves dónde está y, sin preguntar, que queda poco | 1 |
| **S2** | **Confirmación de retirada** | 2 destellos verdes (ok) o 2 naranja (bajo mínimo), y vuelve a lo que estuviera | Confirma "he cogido 3" sin mirar el móvil | 1 |
| **S3** | **Varios resultados distintos, un color cada uno** | Azul, cian y magenta; Alexa dice "el M3x8 en azul, el M3x12 en cian" | Distinguir qué cajón es qué cuando la búsqueda da varias piezas | 1 |
| **S4** | **Cuenta atrás de la búsqueda** | En los últimos 5 s de los 30, el parpadeo se atenúa | Saber que está a punto de apagarse | 1 |
| S5 | **"¿Qué me falta?"** | Todos los cajones con piezas bajas en naranja fijo, 30 s | Repasar de un vistazo qué hay que reponer | 2 |
| S6 | **"Guárdalo aquí"** | Magenta respirando hasta que se abre el cajón | Al dar de alta una pieza o reponer, saber en qué cajón va | 2 |
| S7 | **Brillo nocturno** | Todos los modos a un 20 % de brillo por la noche | No deslumbrar en un taller a oscuras | 2 |
| S8 | **Mapa por categorías** | Cada cajón en un color tenue según la categoría de InvenTree (resistencias, tornillería…) | Modo "escaparate" para orientarse | 3 |

**Colores reservados**, para que ningún modo nuevo pise a uno existente:

| Color | Significa | Notas |
|---|---|---|
| Blanco | Abierto | Solo el cajón |
| Verde | Encontrado / confirmado | |
| Azul, cian, magenta | Buscado (y resultados múltiples, S3) | El magenta se comparte con S6, que no coincide en el tiempo con una búsqueda |
| Naranja | Existencias bajas | Distinto del **ámbar** de "sin dirección" por el patrón (alterna o destella, no parpadea lento y continuo) |
| Rojo | Error de montaje | Nunca para inventario |

> **Atención:** naranja y ámbar se parecen mucho a través de una caja de luz impresa. Hay que **probarlos con el cajón real** antes de dar S1 y S2 por buenos; si no se distinguen, el naranja de existencias bajas pasa a ser un parpadeo **doble** característico en vez de un color distinto.

### 7.3 Prioridad con los modos nuevos

Los modos nuevos son **órdenes del controlador**, así que se meten en el nivel 3 de la prioridad de `04` §3.3, sin tocar lo que decide el cajón:

```
1. Sin dirección                              ← el cajón
2. Abierto (blanco, o verde 2 s si buscado)   ← el cajón
3. Órdenes del controlador, de más a menos:
   3a. Error de montaje
   3b. Identificar
   3c. Confirmación de retirada (S2), breve y luego vuelve
   3d. Buscado (azul / multicolor S3 / alterno S1)
   3e. "Guárdalo aquí" (S6), "¿Qué me falta?" (S5)
   3f. Mapa por categorías (S8)
4. Reposo
```

### 7.4 Diagrama de estados del LED de un cajón

```mermaid
stateDiagram-v2
    [*] --> Arranque
    Arranque --> SinDireccion: dirección = 0
    Arranque --> Reposo: dirección válida

    SinDireccion --> SinDireccion: ámbar lento, ignora órdenes

    state "Cerrado" as Cerrado {
        Reposo --> Buscado: SET_LED buscar
        Buscado --> Reposo: 30 s, o búsqueda nueva sin este cajón
        Buscado --> Buscado: búsqueda nueva que lo incluye
        Reposo --> Confirmacion: SET_LED confirmar
        Buscado --> Confirmacion: SET_LED confirmar
        Confirmacion --> Reposo: tras 2 destellos (si no estaba buscado)
        Confirmacion --> Buscado: tras 2 destellos (si estaba buscado)
        Reposo --> Error: SET_LED error
        Error --> Reposo: el controlador lo borra
        Reposo --> Identificar: IDENTIFY
        Identificar --> Reposo: unos segundos
    }

    Cerrado --> AbiertoNormal: se abre (no buscado)
    Buscado --> Encontrado: se abre
    Encontrado --> AbiertoNormal: 2 s (verde), la búsqueda se cancela
    AbiertoNormal --> Reposo: se cierra
```

### 7.5 Diagrama de estados de una búsqueda

**La búsqueda vive en el controlador**, como ya prevé `04_diseno_software.md` §4.5: él lleva el temporizador de 30 s y apaga los demás cajones cuando se abre uno. HA solo la lanza (con la lista de cajones y sus colores) y **refleja** su estado en el panel. Así la búsqueda sigue terminando bien aunque HA se reinicie a mitad. Lo único que guarda HA es el contexto de 2 minutos para "he cogido…".

```mermaid
stateDiagram-v2
    [*] --> SinBusqueda
    SinBusqueda --> Activa: inventario_buscar con resultados
    SinBusqueda --> SinBusqueda: sin resultados (solo respuesta)
    Activa --> Activa: búsqueda nueva (sustituye a la anterior)
    Activa --> Encontrada: se abre uno de los cajones buscados
    Activa --> SinBusqueda: 30 s sin abrir ninguno
    Encontrada --> SinBusqueda: se apagan los demás cajones buscados
    note right of Encontrada
        El contexto (última pieza y cajón)
        sigue 2 min para «he cogido…»
    end note
```

---

## 8. El panel de Home Assistant

```
┌──────────────────────────────────────────────────────────┐
│  🔍 [ tornillos m3                         ] [Buscar]    │
│                                                          │
│  Tornillo M3x8 .... B3 . 40 uds         [1 ▾][Retirar]   │
│  Tornillo M3x12 ... B4 . 12 uds ⚠ bajo  [1 ▾][Retirar]   │
├──────────────────────────────────────────────────────────┤
│        1        2        3        4                      │
│  C  [ C1   ] [ C2   ] [ C3   ]                           │
│  B  [ B1   ] [ B2 ........ ] [▓B4 ▓]   ▓ = rojo: bajo    │
│  A  [ A1 ⌂ ] [ A2   ] [ A3   ] [ A4   ]                  │
│                                ⌂ = base                  │
├──────────────────────────────────────────────────────────┤
│  Existencias bajas (2): Tornillo M3x12 (B4) · LED (A3)   │
│  [Redescubrir cajonera]  [Sincronizar ubicaciones]       │
└──────────────────────────────────────────────────────────┘
```

- La cuadrícula se dibuja a partir de la posición y el tamaño que publica el controlador. El B2 del dibujo es un cajón doble.
- Cada celda muestra **el color real** del LED en ese momento (para ver la búsqueda en pantalla) y un **borde o fondo rojo** si tiene piezas bajas.
- **Tocar una celda:** muestra qué hay dentro (consulta a InvenTree), con un selector de cantidad y un botón **«Retirar»** en cada pieza, y hace que el cajón se identifique.
- El buscador llama al mismo script que Alexa. Cada resultado tiene también su **«Retirar»**.
- Retirar desde el panel llama a `inventario_retirar` con la existencia exacta (§4.3), así que nunca pregunta "¿de cuál?".

> **Recomendación al implementarlo:** una **tarjeta personalizada** (un archivo JavaScript de Lovelace), porque la cuadrícula cambia de forma al añadir cajones y las tarjetas estándar no se adaptan solas a eso. La alternativa sin código, una rejilla fija de botones, obliga a editar el panel cada vez que crece la cajonera.

---

## 9. Las órdenes de voz

| Intent | Frase de ejemplo | Script de HA |
|---|---|---|
| `BuscarIntent` | "Alexa, pregunta a cajonera dónde están los tornillos M3" | `inventario_buscar` |
| `RetirarIntent` | "Alexa, dile a cajonera que he cogido 3 tornillos M3 (del B3)" | `inventario_retirar` |
| `FaltaIntent` *(versión 2)* | "Alexa, pregunta a cajonera qué me falta" | `inventario_bajos` |
| `GuardarIntent` *(versión 2)* | "Alexa, dile a cajonera que he guardado 50 tornillos M3" | `inventario_anadir` |

- Con una skill propia, Alexa **necesita el nombre de invocación** en cada orden ("pregunta a cajonera…", "dile a cajonera…"). Es una limitación de Alexa, no del diseño.
- Cada orden es independiente: la sesión de Alexa se cierra tras responder. El "contexto de 2 minutos" lo guarda **HA**, no Alexa, y por eso "he cogido 3" funciona aunque sea otra sesión.
- Los nombres de las piezas en InvenTree no tienen por qué coincidir con cómo se dicen ("tornillos M3" frente a "Tornillo M3x8 DIN912"). Para ayudar a la búsqueda, se rellenan las **palabras clave** (*keywords*) de cada pieza en InvenTree con plurales y sinónimos.

---

## 10. Enfoques considerados

| Enfoque | Cómo | A favor | En contra | |
|---|---|---|---|---|
| **A · HA coordina, Lambda de puente** | Alexa → Lambda → HA → InvenTree | Una sola implementación de buscar, descontar y avisar; HA ya conoce el mapa de cajones; voz y panel se comportan igual por construcción | Si HA cae, Alexa no puede encender nada; la Lambda actual cambia de papel | **Elegido**, con respaldo de lectura |
| B · La Lambda coordina la voz | Lambda → InvenTree, y luego Lambda → HA para encender; el panel consulta InvenTree por su cuenta | Aprovecha la Lambda tal cual; Alexa responde sin HA | Dos implementaciones de la misma lógica que acaban divergiendo; la Lambda necesita conocer el mapa de cajones | Descartado: rompe **I3** con el tiempo |
| C · Un servicio intermedio propio | Un microservicio entre todos | Lógica fuera de HA, más testeable | Una pieza más que desplegar y mantener, para un sistema doméstico | Descartado: sobra |

**El respaldo** (Lambda lee InvenTree si HA no responde) se añade a A porque cuesta poco, reutiliza el código que la Lambda ya tiene para consultar InvenTree y cubre el caso más útil ("¿dónde está?") sin crear un segundo camino de escritura.

---

## 11. Qué cambia en los documentos existentes

| Documento | Cambio |
|---|---|
| `01_especificacion_funcional.md` | **F4**: el contenido de cada cajón está en InvenTree, no en una descripción en HA. **F5**: la búsqueda consulta InvenTree. Requisitos nuevos I1–I7. **§7**: se quita "contar unidades o avisar de existencias bajas" de lo que queda fuera. **R6** y **A9**: las descripciones sobreviven porque viven en InvenTree. §4.1: estados nuevos S1–S4 |
| `02_diseno_hardware.md` | **§7.5**: la base va en la **esquina inferior izquierda**, no en el centro (lo exige la matriz). Se asume más caída de tensión en el cajón más lejano; se mantiene la mitigación del límite de 10 LED. **§1**: el dibujo de arquitectura con la base en la esquina. **§8.3**: `SET_LED` necesita dos efectos nuevos (alternar dos colores; N destellos y volver al estado anterior) |
| `04_diseno_software.md` | **§5.1**: desaparece `text.cajon_NN_contenido`; aparece el nombre de la matriz por cajón. **§5.2**: la búsqueda pasa a los scripts `inventario_*` de este documento. Error nuevo "fuera de la retícula" en §4.2 |
| `README.md` | Añadir este documento al índice |

---

## 12. Lo que queda para quien lo construya

- El mecanismo exacto con el que HA llama a la API de InvenTree (`rest_command` con respuesta, una integración propia en Python, etc.), siempre que los scripts `inventario_*` sean el único punto de entrada.
- El mecanismo con el que la Lambda llama al script de HA y recibe la frase (llamada a servicio con respuesta por la API REST de HA). Comprobar que la versión de HA instalada lo admite.
- Cómo se ordenan los resultados cuando hay muchos (por relevancia de InvenTree está bien).
- El diseño visual de la tarjeta del panel, respetando §8 (buscador, cuadrícula, contenido de cada cajón y «Retirar»).
- Las políticas exactas de Cloudflare Access (qué correos pueden entrar, cuánto dura la sesión), según §2.3.
- Los colores exactos (valores RGB) de cada modo, ajustados con el cajón impreso.

**Decisiones de la primera implementación** (`docs/superpowers/plans/2026-11-24-inventario-ha-inventree.md`): los "scripts `inventario_*`" son los servicios `cajonera.inventario_buscar` y `cajonera.inventario_retirar` de una integración propia de HA (`custom_components/cajonera`) y el panel es la tarjeta `cajonera-card` (`custom_components/cajonera/frontend/`), ambas en el repositorio [`ha-cajonera`](https://github.com/Jaimee007/ha-cajonera) (antes en `homeassistant/`). Mientras no exista el firmware del controlador, un simulador de cajones dentro de la integración hace su papel.
