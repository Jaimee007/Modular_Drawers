# Gestión de inventario

Versión 0.2 · 26 de noviembre de 2026 · **InvenTree, Home Assistant y Alexa: qué hay, cuánto hay y dónde está**

> **Alcance.** Cómo se integra la cajonera con un inventario real: dónde vive cada dato, quién habla con quién, cómo se busca, cómo se descuentan existencias y cómo se señaliza con el LED RGB. Amplía `01_especificacion_funcional.md` (sustituye su modelo de "descripción de contenido") y se apoya en el controlador de `04_diseno_software.md`.
>
> Describe lo que está **construido**: la integración de Home Assistant del repositorio [`ha-cajonera`](https://github.com/Jaimee007/ha-cajonera) (versión 0.3.6), su tarjeta del panel y la skill de Alexa «mi atlas» con su Lambda. Lo que todavía es diseño del firmware se marca como tal. El detalle de cada pieza de software está en los documentos de diseño de ese repositorio (`docs/superpowers/specs/`) y en sus README.
>
> Los diagramas están en **Mermaid**. GitHub los dibuja directamente; en VS Code hace falta la extensión *Markdown Preview Mermaid Support*.

---

## 1. Qué se quiere conseguir

Preguntar **"Alexa, pregunta a mi atlas dónde están los tornillos M3"** o escribir "M3" en el panel de Home Assistant, y que:

1. el sistema diga **en qué cajón está** ("Están en el B3. Quedan 40."),
2. ese cajón **se ilumine**,
3. al decir **"he cogido 3 tornillos M3"** se descuenten del inventario y, si quedan pocos, **lo diga por voz y lo marque en rojo** en el panel,
4. y que desde el panel se pueda hacer todo lo del día a día (añadir, retirar, corregir, mover, dar de alta piezas, ponerles foto) sin abrir la web de InvenTree.

El panel de Home Assistant muestra la cajonera **como es físicamente**, con cada cajón nombrado como en una hoja de cálculo (A1, A2… B1, B2…). Ese mismo nombre es la ubicación en InvenTree, así que lo que ves en el panel, lo que dice Alexa y lo que pone InvenTree coinciden siempre.

### 1.1 Objetivos

| # | Objetivo | Estado |
|---|---|---|
| **I1** | InvenTree es la **única** fuente del inventario: piezas, existencias, mínimos y ubicación | Hecho. HA solo guarda cachés (§2.1) |
| **I2** | Cada cajón es una ubicación de InvenTree, nombrada por su posición en la matriz (A1, B3…) | Hecho (§5) |
| **I3** | Buscar por voz (Alexa) o por texto (panel de HA) da **el mismo resultado** y enciende el cajón | Hecho: la voz pasa por `cajonera.voz`, que usa las mismas reglas que la tarjeta (§4) |
| **I4** | Se pueden registrar retiradas por voz ("he cogido 3…") **y desde el panel de HA**, y se descuentan en InvenTree | Hecho, y también añadir y "actualizar a" por voz, y además mover desde el panel (§4.6) |
| **I5** | Una pieza por debajo de su mínimo se avisa por voz (si la operación vino de Alexa) y se marca en rojo en el panel | Hecho al retirar y al "actualizar a" (§6) |
| **I6** | Si un cajón cambia de sitio, su ubicación en InvenTree **se renombra sola**, conservando las existencias | Hecho contra el simulador de cajones; con cajones reales, cuando exista el firmware |
| **I7** | Si Home Assistant no responde, Alexa **todavía sabe decir dónde está algo** (sin encender nada) | Hecho (§4.4) |
| **I8** | Cada pieza puede tener **una foto**, que se ve en el panel y se pone desde el móvil o con un enlace | Hecho, pero mostrarla exige que InvenTree sirva sus ficheros de medios al token de HA (§8.3) |
| **I9** | Lo que se cambia a mano en el panel **se puede oír en un Echo** | Hecho con una automatización de HA (§4.7) |

### 1.2 Lo que no se busca

| No | Por qué |
|---|---|
| Duplicar el inventario en Home Assistant | Dos inventarios acaban diciendo cosas distintas. HA solo guarda lo que necesita para pintar y contestar rápido (existencias bajas, contexto de 2 minutos, rutas de las fotos) y lo recalcula desde InvenTree |
| Gestionar compras, proveedores o precios desde HA o Alexa | Para eso está la interfaz web de InvenTree |
| Borrar piezas o existencias desde HA o Alexa | Es irreversible en InvenTree y se pierde el historial. "Actualizar a 0" cubre "no queda ninguno"; borrar de verdad se hace en la web de InvenTree |
| Crear piezas, categorías o cajones por voz | La tarjeta lo hace bien; por voz harían falta demasiadas preguntas. Los cajones salen de la propia cajonera (§5) |
| Que la luz al abrir dependa de InvenTree | **R1** sigue intacto: abrir un cajón lo ilumina en blanco aunque todo lo demás esté caído |
| Más de una cajonera | Hay un solo controlador y una sola ubicación padre «Cajonera». Con una segunda cajonera, los nombres A1, B3… dejarían de ser únicos; sería un rediseño de §3 y §5 |

### 1.3 Estado actual

| Pieza | Estado a 26 de noviembre de 2026 |
|---|---|
| InvenTree | Versión 1.7.3 en Docker, **en uso**. Las ubicaciones de los cajones las crea la sincronización (§5); las piezas se dan de alta desde la tarjeta (§8) o desde la web de InvenTree |
| Home Assistant | Integración propia `cajonera`, del repositorio `ha-cajonera`, instalada y actualizada con **HACS**. La integración sirve ella misma la tarjeta `custom:cajonera-card`: no hay que copiar ficheros ni añadir recursos al panel. La carpeta `homeassistant/` de este repositorio solo tiene un README que apunta allí |
| Controlador | Aún no existe (fases 6–8 de `plan_firmware.md`). Mientras tanto, un **simulador de cajones** dentro de la integración hace su papel: lleva el estado del LED y los temporizadores de cada cajón y se configura con la lista `simulated_drawers` (dirección, posición y tamaño) |
| Alexa | Skill propia **«mi atlas»** con una Lambda en Python que es un puente fino delante de `cajonera.voz` (§9). La consulta directa a InvenTree que ya tenía la Lambda se queda solo para el respaldo de solo lectura (§4.4) |
| Red | InvenTree y HA accesibles desde fuera, cada uno por un **túnel de Cloudflare**, **sin Cloudflare Access** todavía (§2.3) |

> **Cómo se ha construido.** Todo lo de InvenTree, la integración, la tarjeta y la Lambda se ha construido y probado **antes** que el firmware, contra el simulador. Cuando exista el controlador, sus entidades de ESPHome sustituyen al simulador; los efectos nuevos del LED (§7.2) y el nombre de la matriz (§3) son trabajo del firmware y entran en las fases 6–8.

### 1.4 Qué sería un fracaso aunque "funcionara"

- Que Alexa y el panel den respuestas distintas a la misma pregunta.
- Que reordenar cajones haga que las existencias "se queden" en el sitio antiguo.
- Que una retirada se registre dos veces, o en la pieza o el cajón equivocados, sin que el usuario se entere.
- Que Alexa suponga una cantidad que el usuario no ha dicho.
- Que un enlace pegado como foto sirva para que HA llegue a otros equipos de la red de casa.

---

## 2. Arquitectura

### 2.1 Quién guarda qué

| Dato | Dónde vive | Quién lo cambia |
|---|---|---|
| Piezas, existencias, mínimos, categorías | **InvenTree** | El usuario (tarjeta, voz o web de InvenTree), siempre a través de HA salvo en la web |
| Ubicación de cada existencia (qué cajón) | **InvenTree** | El usuario, al añadir, mover o crear una pieza |
| Foto de cada pieza | **InvenTree**, en el campo `image` de la pieza | El usuario desde la tarjeta (HA la sube) o desde la web de InvenTree |
| Nombre de cada cajón (A1, B3…) | Lo calcula el **controlador** a partir de la posición (hoy, el simulador); HA lo copia a InvenTree | Nadie a mano: sale de la posición física |
| Dirección del cajón (0–31) ↔ ubicación de InvenTree | **InvenTree**, en los metadatos de la ubicación | HA, al sincronizar (§5) |
| Estado del LED, abierto/cerrado, posición | **Controlador** (ESP32), publicado en HA. Hoy, el simulador dentro de HA | El propio sistema |
| "Qué cajones tienen algo por debajo del mínimo" | **HA**, como caché recalculada desde InvenTree | HA, por sondeo y tras cada operación (§6) |
| Contexto de "he cogido…" (última pieza y cajón, 2 minutos) | **HA**, en memoria | HA, tras cada búsqueda, ficha abierta o escritura (§4.3) |
| Pregunta pendiente de Alexa ("¿Cuántos?") | **Alexa**, en los atributos de la sesión | La Lambda; muere con la sesión (§4.5) |

> **Por qué la dirección y no el nombre ata el cajón a InvenTree.** El nombre cambia si mueves el cajón (deja de ser B3 y pasa a ser C1); la dirección de sus puentes de soldadura no. Atando por dirección, mover un cajón solo **renombra** su ubicación: las existencias le siguen.

### 2.2 Diagrama de conexiones

```mermaid
flowchart LR
    U(["Usuario"])

    subgraph Nube["Nube"]
        ECHO["Altavoz Echo"]
        SKILL["Skill «mi atlas»"]
        LAMBDA["AWS Lambda<br/>(puente)"]
        CF["Cloudflare<br/>(túneles)"]
    end

    subgraph Casa["Red de casa"]
        HA["Home Assistant<br/>(integración cajonera + tarjeta)"]
        INV[("InvenTree<br/>en Docker")]
        SIM["Simulador de cajones<br/>(dentro de HA, hasta el firmware)"]
        ESP["Controlador ESP32-C3<br/>(base, cajón A1)"]
        MOD["Módulos CH32V003<br/>(resto de cajones)"]
    end

    U -- voz --> ECHO --> SKILL --> LAMBDA
    U -- "tarjeta (app o navegador)" --> HA

    LAMBDA -- "1 · cajonera.voz<br/>(token de larga duración)" --> CF
    CF --> HA
    LAMBDA -. "2 · respaldo, solo lectura<br/>(token de InvenTree)" .-> CF
    CF -.-> INV

    HA -- "API REST de InvenTree<br/>(mejor por la red local)" --> INV
    HA -- "avisos por voz<br/>(Alexa Media Player)" --> ECHO
    HA --- SIM
    HA -. "ESPHome API<br/>(futuro)" .-> ESP
    ESP <-- "bus DATA + SENSE<br/>(latiguillos IDC)" --> MOD
```

| Conexión | Protocolo | Credencial | Notas |
|---|---|---|---|
| Lambda → HA | HTTPS, `POST /api/services/cajonera/voz?return_response`, por el túnel | Token de larga duración de un usuario de HA **sin permisos de administrador** | Camino normal. **Una sola petición, sin reintentos**: un POST repetido podría escribir dos veces |
| Lambda → InvenTree | HTTPS, API REST, por el túnel | Token de un usuario de InvenTree **de solo lectura**; service token de Cloudflare Access opcional (§2.3) | Solo respaldo (§4.4) |
| HA → InvenTree | HTTP(S), API REST | Token de un usuario de InvenTree con permiso de escritura en piezas, existencias y ubicaciones | Se recomienda la **dirección local**: menos latencia y no depende de internet. Si va por el túnel, mostrar fotos exige el proxy de §8.3 |
| Tarjeta → HA | API de HA (websocket) y una vista propia para las fotos, con URL firmada | La sesión de HA del usuario | El navegador **nunca** habla con InvenTree |
| HA → Echo | Integración **Alexa Media Player** de HA (no es de este proyecto) | La de esa integración | Solo para repetir en voz alta los cambios hechos en la tarjeta (§4.7) |
| HA ↔ ESP32 | API nativa de ESPHome | Clave de cifrado de ESPHome | Prevista en `04_diseno_software.md` §5. Hoy la sustituye el simulador |

La Lambda se configura solo con variables de entorno: `HA_URL`, `HA_TOKEN`, `INVENTREE_URL`, `INVENTREE_TOKEN` y, opcionales, `CF_ACCESS_CLIENT_ID` y `CF_ACCESS_CLIENT_SECRET` (las dos o ninguna). Su tiempo máximo en AWS se configura a **8 s**, lo que Alexa da a una skill.

### 2.3 Seguridad de los túneles

| Túnel | Protección | Por qué |
|---|---|---|
| **InvenTree** | Recomendado: **Cloudflare Access**, con login por correo (código de un solo uso) para el navegador y un **service token** para la Lambda. **Aún no está activado** | Fuera de casa solo lo usan dos clientes: tú desde el navegador y la Lambda en el respaldo. Access cerraría la puerta a todo lo demás antes de que llegue a InvenTree, sin tocar nada en InvenTree |
| **Home Assistant** | **Sin Access.** Login propio de HA con **autenticación en dos pasos** activada, y el usuario de la Lambda sin permisos de administrador | Access rompería lo que ya funciona: la app móvil de HA no sabe pasar la pantalla de login de Access, y la vinculación de Alexa con HA la hacen los servidores de Amazon, que tampoco. Se podría abrir una excepción por rutas, pero las rutas que habría que dejar abiertas (`/api/…`) son justo las que se quieren proteger |

- La Lambda ya sabe mandar el service token en dos cabeceras (`CF-Access-Client-Id` y `CF-Access-Client-Secret`) si se le dan las dos variables; sin ellas no las manda. Los tokens se guardan como **variables de entorno** de la Lambda, nunca en el código.
- **HA no manda cabeceras de Access.** Si se activa Access en el túnel de InvenTree, HA tiene que hablar con InvenTree por la dirección local.
- Cloudflare contesta **403** al `User-Agent` por defecto de Python: la Lambda y el generador del modelo de Alexa mandan uno propio.
- La Lambda solo escribe en los logs de CloudWatch el nombre del intent, los nombres de los slots y el resultado. El evento de Alexa lleva un token de acceso y no se registra nunca.
- **Fotos:** el token de InvenTree no sale nunca de HA. La tarjeta pide a HA una URL firmada que caduca en 1 hora (§8.3), y un enlace pegado como foto se descarga solo si apunta a una dirección pública de internet.

> **Si más adelante se quiere Access también en HA:** la salida limpia es dejar de exponer HA por túnel propio y usar **Nabu Casa** para la app y Alexa. Queda fuera de este documento.

### 2.4 Los tres papeles

| Pieza | Papel | Lo que **no** hace |
|---|---|---|
| **Lambda** | Traduce entre Alexa y HA: convierte cada intent en **una** llamada a `cajonera.voz`, dice la frase que HA le devuelve y, si HA necesita un dato más, lo pregunta y guarda la pregunta en la sesión de Alexa | No conoce cajones ni reglas de inventario, ni guarda nada entre invocaciones (salvo el respaldo de solo lectura) |
| **Home Assistant** | **Coordina todo**: consulta InvenTree, decide qué cajones encender, añade, descuenta, corrige y mueve, comprueba mínimos, compone la frase de respuesta, sube las fotos y sirve la tarjeta | No guarda inventario |
| **InvenTree** | Guarda el inventario y las fotos, y responde a búsquedas | No sabe nada de LED ni de posiciones físicas, solo nombres y metadatos |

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

> **Decisión:** el nombre lo calcula **el controlador**, que ya tiene el mapa y hace las demás validaciones de montaje, y lo publica junto a la posición. HA y el panel lo leen; nadie más lo recalcula, así que no puede haber dos fórmulas distintas. Mientras no hay controlador, el simulador aplica la misma fórmula.

> **Por voz** solo se pueden nombrar las filas de la A a la J ("be tres", "ve tres"): el generador del modelo de Alexa deja fuera, con un aviso, los cajones de filas posteriores (§9.3).

### 3.2 La base también es un cajón

La base tiene LED y final de carrera (`04_diseno_software.md` §4.4), así que es el cajón A1 a todos los efectos, incluida su ubicación en InvenTree. Como no tiene puentes de dirección, se le asigna la **dirección 0** en los metadatos.

---

## 4. Flujos de funcionamiento

### 4.1 Búsqueda desde Alexa

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant A as Alexa (skill «mi atlas»)
    participant L as Lambda
    participant HA as Home Assistant
    participant I as InvenTree
    participant C as Cajones (simulador o ESP32)

    U->>A: "Alexa, pregunta a mi atlas dónde están los tornillos M3"
    A->>L: LocalizarInventarioIntent, producto resuelto a piezas
    L->>HA: cajonera.voz(accion=buscar, pieza_pk o pieza_pks)
    HA->>I: existencias de esas piezas, con ubicación
    I-->>HA: Tornillo M3x8, 40 uds en B3 (mínimo 20)
    HA->>C: B3 → modo «buscado» (azul, 30 s)
    HA-->>L: frase "Están en el B3. Quedan 40.", sin pregunta
    L-->>A: frase y fin de la sesión
    A-->>U: "Están en el B3. Quedan 40."
    Note over HA: Contexto: última pieza = Tornillo M3x8, cajón = B3 (2 min)
```

Normalmente Alexa no manda una palabra suelta: el modelo de la skill lleva **todas las piezas de InvenTree** (§9.3), así que el slot `producto` llega ya resuelto al identificador de la pieza (si no lo resuelve, llega el texto y HA lo busca, §9.2). Una palabra que comparten varias piezas ("tornillos") llega como **varias** piezas; para una búsqueda, HA las busca todas a la vez y enciende todos sus cajones (hasta 10), **sin preguntar**.

### 4.2 Búsqueda desde el panel de HA

El buscador de la tarjeta **autocompleta** mientras se escribe (`cajonera.sugerir`) y enciende los cajones de las sugerencias que muestra (§8.1). Al pulsar Intro sin ninguna sugerencia marcada se hace la búsqueda completa, `cajonera.inventario_buscar`, que usa **la misma lógica** que la voz y devuelve la frase y la lista de resultados.

```mermaid
flowchart TD
    S(["Texto de búsqueda<br/>(voz o panel)"]) --> Q["HA busca piezas en InvenTree"]
    Q --> N{"¿Cuántas piezas<br/>coinciden?"}
    N -- ninguna --> R0["«No encuentro nada con ese nombre.»<br/>No se enciende nada"]
    N -- "una o más" --> L["HA pide sus existencias con ubicación"]
    L --> G{"¿Tienen existencias<br/>en un cajón?"}
    G -- no --> R1["«Hay 12 de Pieza, pero no está en ningún cajón.»<br/>(por voz, si está en otra ubicación: «Está en Nevera. Quedan 12.»)"]
    G -- sí --> M{"¿Más de 10 cajones?"}
    M -- sí --> LIM["Se encienden los 10 primeros<br/>y se dice cuántos hay"]
    M -- no --> ON["Se encienden todos en modo «buscado»<br/>(azul, o azul y naranja si queda poco)"]
    LIM --> FR
    ON --> FR["HA compone la respuesta:<br/>cajón(es), cantidad, aviso si está bajo el mínimo"]
    FR --> CTX["Contexto de 2 min si la búsqueda<br/>señala una sola pieza; si no, se borra"]
    CTX --> OUT{"Origen"}
    OUT -- voz --> V["Frase a la Lambda → voz"]
    OUT -- panel --> P["Aviso en pantalla y lista de resultados"]
```

**Reglas de la respuesta:**

| Caso | Qué dice |
|---|---|
| Una pieza, un cajón | "Están en el B3. Quedan 40." |
| Una pieza en varios cajones | "Hay en el B3 y en el C1, 55 en total." |
| Varias piezas distintas | **Por cajón**, que es donde mira una persona: "En el B3 están Tornillo M3x8 y Tornillo M3x12. En el C1 está Tornillo M3x20." Como mucho tres cajones y tres piezas por cajón ("… y 2 más", "Y en 4 cajones más.") |
| Más de 10 cajones | Se añade: "Hay 14 cajones; enciendo los 10 primeros." |
| Pieza por debajo del mínimo | Se añade: "Ojo, quedan pocos: 5, y el mínimo es 20." |
| Pieza sin existencias en su cajón | "Tenías Tornillo M3x8 en el B3, pero no queda ninguno." El cajón se enciende igual (es donde va) |
| Pieza solo fuera de la cajonera | "Hay 12 de Huevos, pero no está en ningún cajón." Por voz, con el nombre real de la ubicación: "Está en Nevera. Quedan 12." |
| Pieza en un cajón desconectado | "Está en el cajón 17, que ahora no está conectado." (§5.2) |

### 4.3 "He cogido…"

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant A as Alexa + Lambda
    participant HA as Home Assistant
    participant I as InvenTree
    participant C as Cajones

    U->>A: "Alexa, dile a mi atlas que he cogido 3 tornillos M3"
    A->>HA: cajonera.voz(accion=retirar, pieza_pks, texto="tornillos M3", cantidad=3)
    HA->>HA: acota la pieza por lo dicho y elige el cajón (ver tabla)
    HA->>I: retirar 3 uds del B3 (repartidas entre sus existencias)
    I-->>HA: ok
    HA->>I: relee la pieza: total 17, mínimo 20
    alt por debajo del mínimo
        HA->>C: B3 → confirmación «bajo» (naranja)
        HA-->>A: "Hecho. He retirado 3 de Tornillo M3x8 del B3. Quedan 17, por debajo del mínimo de 20."
    else por encima
        HA->>C: B3 → confirmación ok (verde)
        HA-->>A: "Hecho. He retirado 3 de Tornillo M3x8 del B3. Quedan 17."
    end
    A-->>U: (frase)
    Note over HA: Refresca las existencias bajas: el B3 sale en rojo en el panel
```

La confirmación **nombra la pieza, la cantidad y el cajón**, para que un número mal oído se note al oírlo.

**Cómo se decide qué pieza, cuánto y de qué cajón** (las mismas reglas para retirar, añadir y "actualizar a" por voz; la primera que encaja gana):

| Situación | Qué hace |
|---|---|
| La frase no nombra pieza ("he cogido 3") | Al **retirar**, usa la **última pieza** buscada, abierta en la tarjeta o tocada por una escritura, si fue hace menos de 2 minutos. Si no hay contexto, pregunta "¿Qué has cogido?". Al añadir o actualizar pregunta "¿De qué producto?" |
| Una palabra compartida ("tornillos") | Alexa devuelve varias piezas y la Lambda manda también **lo que se dijo**. HA se queda con las que nombra lo dicho ("tornillos M3x8" → la que se llama así; un nombre exacto gana). Si siguen siendo varias, **no escribe**: "Hay Tornillo M3x8, Tornillo M3x12 y Tornillo M3x20. ¿Cuál?" |
| No se dice cantidad | **Nunca se supone.** Pregunta "¿Cuántos?" ("¿A cuántos?" al actualizar). Solo "un" o "una" valen 1 ("añade un tornillo") |
| La pieza está en un solo cajón | Usa ese |
| Está en varios cajones y el contexto (menos de 2 minutos) es de esa pieza y uno de ellos | Al retirar, usa ese |
| Está en varios cajones y no hay contexto | **No escribe.** "Hay en el B3 y en el C1, ¿en cuál?", y **enciende los cajones candidatos** en modo búsqueda |
| La frase nombra un cajón donde no está la pieza ("…del C2") | **No escribe.** "No hay Tornillo M3x8 en el C2; hay en el B3. ¿En cuál?" Un cajón mal oído nunca se sustituye por otro |
| Añadir a un cajón donde no está, si la pieza ya vive en otro | **No escribe.** "Tornillo M3x8 no está en el C2; está en el B3. Para ponerla ahí, hazlo desde el panel." Un "be tres" mal oído no puede crear existencias en el sitio equivocado |
| Un cajón que no existe | "No conozco el cajón C9. ¿En cuál?" |
| La cantidad es mayor que lo que hay | **No descuenta.** "Solo quedan 2 en el B3." |
| La pieza no está en ningún cajón | Retirar o actualizar: "Hay 12 de Huevos, pero no está en ningún cajón." Añadir: "¿En qué cajón la guardo?" |
| Varias piezas coinciden con el texto, pero solo una está en algún cajón | Se usa esa: las piezas que no están en ningún cajón no cuentan como ambigüedad. Un nombre exacto gana a los que lo contienen ("M3x8" frente a "M3x80") |

**La ambigüedad se decide por cajón, no por existencia.** InvenTree guarda a menudo varias existencias de la misma pieza en la misma ubicación (lotes, entradas sin fusionar). Para el usuario son un solo cajón: la cantidad disponible es la suma, y la retirada se reparte entre ellas, empezando por la mayor.

**Cada búsqueda sustituye el contexto.** Si la búsqueda no señala una sola pieza, el contexto se borra: un "he cogido 3" posterior pregunta qué, y nunca usa una pieza de una búsqueda anterior. Abrir la ficha de una pieza en la tarjeta y cualquier escritura (de la tarjeta o de la voz) también fijan el contexto a esa pieza y ese cajón.

**Qué cantidad se dice y cuál se compara con el mínimo.** El mínimo se compara siempre con la **existencia total** de la pieza, esté donde esté (es la regla de InvenTree, §6). La respuesta dice lo que queda **en ese cajón** y, si la pieza está en más cajones, añade el total: "Quedan 17 en el B3, 30 en total." En el ejemplo del diagrama, toda la pieza está en el B3, así que cajón y total coinciden.

**Desde el panel** no hay ambigüedad posible. Cada línea de resultados, del contenido de un cajón o de la ficha es **una pieza en un cajón**, y su «Retirar» llama a `cajonera.inventario_retirar` con el identificador de la pieza y el cajón explícito, no con un texto. Las reglas de la tabla solo se aplican a la voz. La respuesta sale como aviso en pantalla ("Hecho. Quedan 17.") y el cajón hace la misma confirmación (§7).

> **Regla de oro:** ante cualquier ambigüedad, **no se escribe nada** en InvenTree. Una retirada en la pieza equivocada es peor que tener que repetir la frase (§1.4).

### 4.4 Respaldo: Home Assistant no responde

```mermaid
flowchart TD
    I(["Intent de Alexa"]) --> T["Lambda llama a cajonera.voz<br/>(una sola vez, 4 s en total)"]
    T --> OK{"¿Responde?"}
    OK -- sí --> V["Dice la frase de HA<br/>(o hace su pregunta, §4.5)"]
    OK -- "no / error" --> K{"¿Qué orden era?"}
    K -- buscar --> B["Lambda consulta InvenTree directamente<br/>(solo lectura, con el tiempo que queda menos 1 s)"]
    B --> R{"¿Responde?"}
    R -- sí --> F["«Está en el B3. Ahora no puedo encender el cajón.»"]
    R -- no --> X["«No puedo consultar el inventario ahora mismo.»"]
    K -- "añadir, retirar, actualizar" --> S{"¿Llegó la petición a HA?"}
    S -- "seguro que no" --> N["«No he podido hablar con Home Assistant,<br/>no he cambiado nada.»"]
    S -- "puede que sí" --> W["«No sé si se ha registrado.<br/>Pregúntame cuánto queda antes de repetirlo.»"]
```

> **Por qué "no sé si se ha registrado" y no "no he podido".** Si la Lambda se cansa de esperar, HA puede haber escrito ya en InvenTree aunque la respuesta no llegue a tiempo. Decir "vuelve a decírmelo" provocaría una retirada doble (§1.4). Por eso solo se dice "no he cambiado nada" cuando es **seguro** que la petición no llegó a HA (no se pudo conectar, o HA la rechazó con un error 4xx); un tiempo agotado tras enviarla, un error 5xx o una respuesta rara dan la versión prudente. La búsqueda siguiente dice cuántos quedan, y con eso el usuario sabe si hace falta repetir. Se descarta que HA deduzca repeticiones por su cuenta, porque también se tragaría una retirada real repetida.

- En el respaldo **nunca se escribe**: la Lambda tiene un usuario de InvenTree de solo lectura. Así no hay dos caminos que descuenten existencias con reglas distintas.
- El respaldo mira como mucho **5 piezas** (cada una cuesta una petición) y nombra hasta tres ubicaciones con existencias: "Hay en el B3 y en el C1. Ahora no puedo encender el cajón."
- La respuesta del respaldo puede decir "B3" porque **el nombre del cajón está en InvenTree** (§3). Por eso merece la pena que la ubicación se llame igual que el cajón.
- **Tiempos:** HA contesta cada servicio en **3,5 s** como mucho; la Lambda le da **4 s** en total, conexión incluida; el respaldo usa lo que queda de los **8 s** de Alexa menos 1 s de margen, y si con ese margen quedan menos de 0,5 s contesta directamente "No puedo consultar el inventario ahora mismo." Alexa nunca se queda callada.
- Si a HA se le acaba su propio plazo con una escritura ya en marcha, contesta "No sé si se ha registrado. Revisa la cantidad antes de repetirlo.", y Alexa dice eso.

### 4.5 La conversación con Alexa

Cuando a HA le falta un dato, contesta con una **pregunta** (qué falta: cantidad, cajón o pieza, con las opciones posibles) y **no escribe nada**. La Lambda dice la pregunta, deja la sesión de Alexa abierta y guarda la orden a medias en los atributos de la sesión. La respuesta del usuario completa ese dato y la orden vuelve a HA entera.

```mermaid
flowchart TD
    O(["«Alexa, dile a mi atlas que añada tornillos»"]) --> L["Lambda: intent → orden<br/>(accion, pieza, cantidad, cajón)"]
    L --> HA["HA: cajonera.voz<br/>aplica las reglas de §4.3 contra InvenTree"]
    HA --> P{"¿Falta algo<br/>o es ambiguo?"}
    P -- no --> W["Escribe en InvenTree,<br/>confirma con la luz del cajón"]
    W --> F["Alexa dice la frase:<br/>«Hecho. He añadido 50 de Tornillo M3x8 al B1. Ahora hay 90 en el B1.»"]
    P -- "sí: pregunta" --> LIM{"¿Sería la 5.ª pregunta<br/>de esta orden?"}
    LIM -- no --> Q["Alexa pregunta y escucha<br/>«¿Cuántos?» · «¿En cuál?» · «¿Cuál?»"]
    LIM -- sí --> PAN["«No consigo entenderlo.<br/>Hazlo desde el panel de la cajonera.»"]
    Q --> R["El usuario contesta<br/>«cincuenta» · «en el be uno» · «el m tres por ocho»"]
    R --> V{"¿La respuesta rellena<br/>lo que faltaba?"}
    V -- "sí: la orden completa vuelve a HA" --> L
    V -- no --> FA{"¿Segundo fallo seguido?"}
    FA -- no --> Q
    FA -- sí --> PAN
```

| Regla | Detalle |
|---|---|
| Qué cuenta como fallo | Una respuesta que no rellena lo pendiente: slot vacío, un cajón que no está entre las opciones, una frase que Alexa no entiende. Una respuesta buena pone los fallos a cero |
| Límites | **2 fallos seguidos** o **más de 4 preguntas** para una misma orden: Alexa manda al panel y cierra |
| Respuesta a "¿Cuál?" | Se cruza con las piezas ofrecidas. Si aún quedan varias, Alexa vuelve a preguntar solo entre ellas ("Sigue habiendo varias: Tornillo M3x8 y Tornillo M3x80. ¿Cuál?"), y eso no cuenta como fallo |
| Una orden nueva con una pregunta pendiente | Sustituye a la pendiente |
| Una respuesta sin pregunta pendiente | "¿Qué quieres hacer?" |
| "Ayuda" con una pregunta pendiente | Explica qué se puede decir y repite la pregunta, sin perder la orden |
| "Para", "cancela", "no" | "Hasta luego." y se cierra, aunque hubiera una pregunta |

**Skill abierta o de una vez.** Hay dos formas de hablar con la skill:

- **De una vez:** "Alexa, dile a mi atlas que he cogido dos huevos". Alexa contesta (o pregunta lo que falte) y, al terminar, la sesión se cierra.
- **Abierta:** "Alexa, abre mi atlas". Alexa solo dice **"Dime."** y se queda escuchando; si no oye nada, pregunta "¿Qué necesitas?". Después de cada orden sigue escuchando, con "¿Algo más?" como recordatorio, para encadenar varias órdenes sin repetir "Alexa, dile a mi atlas…". Se cierra con "para", "no" o "cancela", o cuando manda al panel.

> **Limitación de la plataforma (Alexa+).** Con la Alexa nueva, una pregunta que no nombra la skill ("Alexa, ¿dónde están los tornillos?") puede contestarla la propia Alexa por su cuenta, sin llamar a «mi atlas», y entonces no se enciende ningún cajón ni se toca el inventario. Para asegurarse de que la orden llega a la skill hay que **nombrarla**: "dile a mi atlas…", "pregunta a mi atlas…", o abrirla primero. Es comportamiento de Alexa, no del código de este proyecto.

### 4.6 Añadir, actualizar a y mover

Son las otras escrituras. Las hace la tarjeta (añadir, "actualizar a" y mover) y la voz (añadir y "actualizar a"), siempre **por cajón**: el usuario solo conoce el cajón, no las existencias de InvenTree.

| Operación | Servicio | Qué hace en InvenTree | Frase |
|---|---|---|---|
| **Añadir** | `cajonera.inventario_anadir` (voz: accion `anadir`) | Suma a la existencia mayor de esa pieza en ese cajón, o **crea una** si no hay ninguna | "Hecho. Ahora hay 90 en el B1." |
| **Actualizar a** (recuento) | `cajonera.inventario_actualizar` (voz: accion `actualizar`) | **Fusiona** las existencias de la pieza en ese cajón en una sola y le pone la cantidad contada, así el total del cajón queda exacto | "Hecho. El B1 tiene ahora 47." Si queda por debajo del mínimo: "Hecho. El B1 tiene ahora 8, por debajo del mínimo de 10." (con varios cajones: "…3, 6 en total, por debajo…") |
| **Mover** | `cajonera.inventario_mover` (solo tarjeta) | Fusiona en el origen, transfiere (todo si no se da cantidad) y vuelve a fusionar en el destino | "Hecho. He movido 3 del B1 al B3." |

Reglas comunes:

- **Cantidades:** mayor que 0 para añadir, mover y crear; 0 o más para "actualizar a". Si no: "Dime una cantidad válida." y no se escribe nada. Un cajón que no existe: "Ese cajón no está en el inventario."
- **Una pieza se queda en su cajón aunque llegue a 0.** InvenTree borra una existencia que se vacía; la integración marca las de la cajonera para que no lo haga (`delete_on_deplete = false`), al escribir y una vez durante la sincronización. Así "Actualizar a 0" o retirar la última unidad dejan el sitio de la pieza, y una búsqueda posterior dice "Tenías … en el B3, pero no queda ninguno" y enciende el cajón donde reponer.
- **Después de cada escritura:** destello de confirmación en el cajón (verde, o naranja si la pieza queda baja), contexto de 2 minutos en esa pieza y ese cajón, refresco en segundo plano de las existencias bajas y, si vino de la tarjeta, aviso para el Echo (§4.7).
- **Si algo falla después de empezar a escribir:** "No sé si se ha registrado. Revisa la cantidad antes de repetirlo." (mismo razonamiento que §4.4).
- El historial de InvenTree anota de dónde vino cada movimiento ("cajonera: voz", "cajonera: panel", "cajonera: recuento", "cajonera: mover"…).

### 4.7 Aviso en el Echo y Registro de HA

Cada cambio de existencias hecho **a mano en la tarjeta** (retirar, añadir, actualizar a, mover) lanza en HA un evento **`cajonera_orden`** con `origen: panel`, `hecho: true` y una **`frase` lista para decir** en voz alta. Una automatización con la integración **Alexa Media Player** puede repetirla en un Echo, para que quien esté en el taller oiga lo que se acaba de cambiar.

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant T as Tarjeta
    participant HA as Home Assistant
    participant AU as Automatización
    participant E as Echo

    U->>T: Retirar 4 del B3
    T->>HA: inventario_retirar(pieza_pk, cajon=B3, cantidad=4)
    HA-->>T: "Hecho. Quedan 113." (aviso en pantalla)
    HA->>HA: evento cajonera_orden (origen panel, frase) y línea en el Registro
    HA->>AU: disparador cajonera_orden con origen panel y hecho true
    AU->>E: notify de Alexa Media Player (tipo tts)
    E-->>U: "He retirado 4 de Tornillo M3x8 del B3. Quedan 113."
```

```yaml
alias: Cajonera - repetir acción de la tarjeta
triggers:
  - trigger: event
    event_type: cajonera_orden
    event_data:
      origen: panel
      hecho: true
actions:
  - action: notify.alexa_media_<tu_echo>   # la entidad de tu Echo en Alexa Media Player
    data:
      message: "{{ trigger.event.data.frase }}"
      data:
        type: tts
```

- **Las órdenes de voz no se repiten:** también lanzan `cajonera_orden`, pero con `origen: voz`, y la automatización las ignora porque Alexa ya las ha contestado.
- **Datos del evento.** De la tarjeta: `accion`, `pieza` (nombre), `cajon` (nombre del cajón), `cantidad`, `frase` y `hecho` (siempre `true`). De la voz: `accion`, `texto` (lo que se pidió), `pieza_pk`, `cantidad`, `cajon` (como se dijo), `frase` (lo que contestó Alexa) y `hecho` (`true` si se llevó a cabo; una pregunta o un rechazo dan `false`).
- **La frase incluye el aviso de mínimo** cuando lo hay ("…, por debajo del mínimo de 20."), igual que por voz.
- Crear o editar una pieza y cambiar su foto **no** lanzan el evento.
- **Registro (Logbook):** cada `cajonera_orden` aparece como una línea, "Cajonera (tarjeta)" o "Cajonera (voz)", con la acción, si se hizo o no ("hecho" / "sin cambios") y la frase. Es la forma más cómoda de ver qué entendió Alexa.
- **Log detallado de la voz:** cada llamada a `cajonera.voz` escribe además una línea de nivel *info* con lo que llegó y lo que se contestó. Solo se ve en *Ajustes → Sistema → Registros* si se activa en `configuration.yaml`:

  ```yaml
  logger:
    logs:
      custom_components.cajonera: info
  ```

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

Cada cajón (no cada módulo: un 2×1 es **una** ubicación) es una ubicación hija de **Cajonera**, con su dirección en los **metadatos** de la ubicación (la integración los lee y escribe por el punto genérico de metadatos de la API de InvenTree). La dirección es la clave; el nombre se recalcula. Si la ubicación «Cajonera» no existe, la integración la crea.

### 5.2 Cuándo y cómo se sincroniza

Con el controlador real se sincronizará **cada vez que termine un descubrimiento** (al arrancar, al detectar un cambio o al pulsar "Redescubrir"). Hoy, con el simulador, se sincroniza **al arrancar HA** (sin bloquear el arranque si InvenTree no responde), se **reintenta cada 5 minutos** mientras no haya salido bien, y con los botones **"Sincronizar ubicaciones"** y **"Redescubrir cajonera"** de la tarjeta (con el simulador, los dos hacen lo mismo).

```mermaid
flowchart TD
    E(["Descubrimiento terminado<br/>(o botón, o arranque de HA)"]) --> L["HA pide a InvenTree las ubicaciones hijas de «Cajonera»"]
    L --> LOOP["Para cada cajón con nombre válido"]
    LOOP --> F{"¿Hay una ubicación<br/>con su dirección?"}
    F -- no --> AD{"¿Hay una ubicación sin dirección<br/>con su nombre?"}
    AD -- sí --> ADO["La adopta: le pone la dirección"]
    AD -- no --> CR["Crear ubicación con su nombre y dirección"]
    F -- sí --> SAME{"¿Se llama igual?"}
    SAME -- sí --> NEXT["Nada que hacer"]
    SAME -- no --> REN["Renombrar<br/>(en dos pasos, ver nota)"]
    ADO --> NEXT
    CR --> NEXT
    REN --> AV["Aviso en HA: «Cajón 17: B3 → C1.»"]
    AV --> NEXT
    NEXT --> MISS{"¿Quedan ubicaciones cuya<br/>dirección ya no aparece?"}
    MISS -- sí --> D["NO se borran. Se renombran a<br/>«Cajón 17 (sin posición)» y se avisa en HA"]
    MISS -- no --> FIN(["Fin"])
    D --> FIN
```

Los avisos salen como una **notificación persistente** de HA con el título "Cajonera" ("Cajón 21 añadido como B3.", "Cajón 17 desconectado: su ubicación pasa a «Cajón 17 (sin posición)».", "Cajón 5: error de montaje (duplicada), no se sincroniza.").

**Detalles que hay que respetar:**

| Asunto | Regla |
|---|---|
| **Intercambio de dos cajones** (B3 ↔ C1) | Renombrar en dos pasos: primero cada ubicación afectada a un nombre temporal (`_dir17`), después al definitivo. Evita que dos ubicaciones se llamen igual a la vez |
| **Sincronización a medias** | Si una sincronización murió después de crear una ubicación pero antes de guardar su dirección, la siguiente la **adopta** por su nombre ("Cajón 17 asociado a la ubicación B3.") en vez de crear otra "B3" |
| **Cajón desconectado o sin posición** | Nunca se borra su ubicación: tiene existencias dentro. Se **renombra** a «Cajón NN (sin posición)», con NN su dirección, para que ningún otro cajón que ocupe ahora su celda comparta nombre con él. Si no, el buscador (y el respaldo de Alexa) mandaría al usuario al cajón equivocado. Una búsqueda que da con él responde "Está en el cajón 17, que ahora no está conectado". Al volver a aparecer, recupera su nombre de matriz. Nunca se propone como sitio para una pieza nueva |
| **Cuándo se considera desconectado** | Solo cuando lo confirma un **descubrimiento completo**, no por unos sondeos fallidos. Así, un cable flojo un momento no renombra nada |
| **Cajón con error de montaje** (dirección duplicada, fuera de retícula) | No se sincroniza hasta que se corrija. Se avisa en HA |
| **Cajón doble que se separa** (se quita un puente) | El módulo que deja de ser secundario aparece como cajón nuevo → ubicación nueva vacía. El principal conserva la suya |
| **El usuario renombra una ubicación a mano en InvenTree** | La siguiente sincronización la vuelve a poner como toca. El nombre lo manda la posición |
| **Existencias que se vacían** | Tras sincronizar, las existencias de los cajones se marcan para que InvenTree no las borre al llegar a 0 (§4.6). Las de fuera de la cajonera no se tocan |

---

## 6. Existencias bajas

**La regla:** una pieza está "baja" cuando su existencia total es **menor que su mínimo** (*minimum stock*, un campo de la pieza en InvenTree). Una pieza sin mínimo definido nunca está baja. El mínimo se pone al crear o editar la pieza en la tarjeta.

**Cómo se entera HA:**

1. **Después de cada escritura** que hace él mismo (retirar, añadir, actualizar a, mover, crear), relee esa pieza y refresca la lista en segundo plano.
2. **Cada 5 minutos** pide a InvenTree la lista de piezas bajas (filtro de existencias bajas de la API de piezas), para recoger cambios hechos desde la web de InvenTree.
3. **Después de cada lectura** (búsqueda, ficha, contenido de un cajón) vuelve a refrescarla en segundo plano (sin solapar dos refrescos), porque esa lectura puede haber visto datos cambiados a mano.

**Qué se ve y se oye:**

| Dónde | Indicación |
|---|---|
| Panel de HA | El cajón que contiene una pieza baja se dibuja con **borde rojo**. Al tocarlo, se ve qué hay dentro y qué pieza está baja ("⚠ bajo") |
| Panel de HA | La lista "Existencias bajas (N)" debajo de la cuadrícula, con cajones y "total / mínimo" de cada pieza. Sale de `sensor.cajonera_existencias_bajas` |
| Ficha de la pieza | "⚠ Por debajo del mínimo: 5 / 20" |
| Voz | Solo como parte de una respuesta a algo que pidió el usuario: en la búsqueda ("Ojo, quedan pocos: 5, y el mínimo es 20."), al **retirar** y al **actualizar a** ("…, por debajo del mínimo de 20."). Alexa no habla sin que se le pregunte |
| Echo | La misma frase, cuando el cambio se hizo en la tarjeta y hay automatización (§4.7) |
| LED del cajón | Naranja en las confirmaciones y en las búsquedas (azul y naranja alternando). **No** rojo: el rojo físico ya significa "error de montaje" (`01` §4.1) |

> **Rojo en el panel, naranja en el cajón.** Es una decisión deliberada: en la pantalla el rojo se entiende como "falta algo", pero en el LED el rojo ya está reservado para errores, y el usuario tiene que poder distinguir "este cajón está mal montado" de "a este cajón le quedan pocos".

Añadir y mover no pueden bajar el total, así que no dicen nada del mínimo; si la pieza sigue baja después de añadir, el destello de confirmación sale naranja igualmente.

**Sugerencia (no construida):** añadir automáticamente la pieza a la **lista de la compra** de HA cuando baja del mínimo, y quitarla cuando se reponga. Se vería en la app de HA y, si está enlazada, en la lista de Alexa.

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

### 7.2 Modos nuevos

Ordenados por utilidad. La columna **Hoy** dice qué hace ya el simulador de la integración (§7.6); en el cajón real todos dependen del firmware.

| # | Modo | Cómo se ve | Para qué | Versión | Hoy |
|---|---|---|---|---|---|
| **S1** | **Buscado con existencias bajas** | Azul y naranja alternando | Ves dónde está y, sin preguntar, que queda poco | 1 | Hecho (`buscado_bajo`) |
| **S2** | **Confirmación de escritura** | 2 destellos verdes (ok) o 2 naranja (bajo mínimo), y vuelve a lo que estuviera | Confirma "he cogido 3" sin mirar el móvil | 1 | Hecho como 1 s de verde o naranja, tras cualquier escritura |
| **S3** | **Varios resultados distintos, un color cada uno** | Un color por pieza; Alexa diría "el M3x8 en azul, el M3x12 en…" | Distinguir qué cajón es qué cuando la búsqueda da varias piezas | 1 | No: todos en azul. La voz contesta por cajón (§4.2) |
| **S4** | **Cuenta atrás de la búsqueda** | En los últimos 5 s de los 30, el parpadeo se atenúa | Saber que está a punto de apagarse | 1 | No |
| S5 | **"¿Qué me falta?"** | Todos los cajones con piezas bajas en naranja fijo, 30 s | Repasar de un vistazo qué hay que reponer | 2 | No |
| S6 | **"Guárdalo aquí"** | Magenta respirando hasta que se abre el cajón (o 30 s) | Al dar de alta una pieza, saber en qué cajón va | 2 | Hecho (`guardar`), lo pide la pantalla de crear pieza |
| **S9** | **Seleccionado** | Cian fijo, 30 s, solo ese cajón | Al tocar un cajón en la tarjeta, ver cuál es en la cajonera real | 1 | Hecho (`seleccionado`) |
| S7 | **Brillo nocturno** | Todos los modos a un 20 % de brillo por la noche | No deslumbrar en un taller a oscuras | 2 | No |
| S8 | **Mapa por categorías** | Cada cajón en un color tenue según la categoría de InvenTree (resistencias, tornillería…) | Modo "escaparate" para orientarse | 3 | No |

**Colores reservados**, para que ningún modo nuevo pise a uno existente:

| Color | Significa | Notas |
|---|---|---|
| Blanco | Abierto | Solo el cajón |
| Verde | Encontrado / confirmado | |
| Azul | Buscado | |
| Cian | Seleccionado desde la tarjeta (S9) | Lo usa hoy la selección. Si se construye S3, necesitará otros colores o compartir el cian sabiendo que no coinciden en el tiempo (una selección apaga la búsqueda) |
| Magenta | "Guárdalo aquí" (S6) | No coincide en el tiempo con una búsqueda: cada una apaga a la otra |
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
   3c. Confirmación de escritura (S2), breve y luego vuelve
   3d. Una sola "luz de orden" a la vez, la última manda:
       buscado (azul / alterno S1), seleccionado (S9) o "guárdalo aquí" (S6)
   3e. "¿Qué me falta?" (S5)
   3f. Mapa por categorías (S8)
4. Reposo
```

Buscar, seleccionar y "guárdalo aquí" son **una sola capa**: cada una apaga a las otras dos. Quitar una (`seleccion_apagar`, `guardar_apagar`) no apaga una búsqueda en curso.

### 7.4 Diagrama de estados del LED de un cajón

```mermaid
stateDiagram-v2
    [*] --> Arranque
    Arranque --> SinDireccion: dirección = 0
    Arranque --> Reposo: dirección válida

    SinDireccion --> SinDireccion: ámbar lento, ignora órdenes

    state "Cerrado" as Cerrado {
        Reposo --> Buscado: buscar (azul, o azul y naranja si queda poco)
        Buscado --> Reposo: 30 s, u otra orden que no lo incluye
        Buscado --> Buscado: búsqueda nueva que lo incluye
        Reposo --> Seleccionado: seleccionar (cian)
        Seleccionado --> Reposo: 30 s, u otra orden
        Reposo --> Guardar: guardar_aqui (magenta)
        Guardar --> Reposo: 30 s, guardar_apagar u otra orden
        Reposo --> Confirmacion: confirmar
        Buscado --> Confirmacion: confirmar
        Confirmacion --> Reposo: al terminar (si no estaba buscado)
        Confirmacion --> Buscado: al terminar (si estaba buscado)
        Reposo --> Error: error
        Error --> Reposo: el controlador lo borra
        Reposo --> Identificar: identificar
        Identificar --> Reposo: unos segundos
    }

    Cerrado --> AbiertoNormal: se abre (no buscado)
    Buscado --> Encontrado: se abre
    Encontrado --> AbiertoNormal: 2 s (verde), la búsqueda se cancela
    AbiertoNormal --> Reposo: se cierra
```

Abrir un cajón **seleccionado** o marcado para **guardar** lo pone en blanco sin verde (no se estaba buscando nada) y quita esa luz. La confirmación vuelve siempre a la luz que hubiera debajo, sea cual sea.

### 7.5 Diagrama de estados de una búsqueda

**La búsqueda vive en el controlador**, como ya prevé `04_diseno_software.md` §4.5: él lleva el temporizador de 30 s y apaga los demás cajones cuando se abre uno. HA solo la lanza (con la lista de cajones y cuáles están bajos) y **refleja** su estado en el panel. Así la búsqueda sigue terminando bien aunque HA se reinicie a mitad. Lo único que guarda HA es el contexto de 2 minutos para "he cogido…". Hoy el simulador, dentro de HA, hace exactamente ese papel.

```mermaid
stateDiagram-v2
    [*] --> SinBusqueda
    SinBusqueda --> Activa: orden con cajones (inventario_buscar, pieza, voz, sugerencias)
    SinBusqueda --> SinBusqueda: sin resultados (solo respuesta)
    Activa --> Activa: búsqueda nueva (sustituye a la anterior)
    Activa --> Encontrada: se abre uno de los cajones buscados
    Activa --> SinBusqueda: 30 s sin abrir ninguno
    Activa --> SinBusqueda: seleccionar, guardar_aqui o lista vacía
    Encontrada --> SinBusqueda: se apagan los demás cajones buscados
    note right of Encontrada
        El contexto (última pieza y cajón)
        sigue 2 min para «he cogido…»
    end note
```

Lanzan una búsqueda: `inventario_buscar` con resultados, abrir la ficha de una pieza (`pieza`), una búsqueda por voz, la pregunta de voz "Hay en el B3 y en el C1, ¿en cuál?" (enciende los cajones candidatos) y las **sugerencias** de la tarjeta mientras se escribe (`iluminar_busqueda`; una lista vacía la apaga). Como mucho se encienden **10 cajones**.

### 7.6 El simulador de cajones

Mientras no hay firmware, el estado de cada cajón lo lleva el simulador de la integración y se publica en `sensor.cajonera_mapa` (atributo `cajones`: dirección, nombre, posición, tamaño, `modo`, `rgb`, abierto, bajo, error). La tarjeta dibuja cada celda con ese color.

| `modo` | Color (RGB) | Dura | Lo pide |
|---|---|---|---|
| `reposo` | Apagado | — | — |
| `buscado` | Azul (0, 0, 255), parpadeando en el panel | 30 s | Una búsqueda (§7.5) |
| `buscado_bajo` | Naranja (255, 120, 0), alternando con azul en el panel | 30 s | Una búsqueda, si la pieza está baja |
| `seleccionado` | Cian (0, 200, 255), fijo | 30 s | `cajonera.seleccionar`: tocar un cajón en la tarjeta |
| `guardar` | Magenta (255, 0, 255), respirando | 30 s, o hasta que se abre | `cajonera.guardar_aqui`: la pantalla de crear pieza |
| `confirmar_ok` / `confirmar_bajo` | Verde / naranja | 1 s | Cualquier escritura que sale bien |
| `encontrado` | Verde | 2 s | Abrir un cajón buscado |
| `abierto` | Blanco | Mientras está abierto | `cajonera.simular_apertura` |
| `identificar` | Magenta | 3 s | `cajonera.identificar` |

Los valores RGB son los del simulador, no los definitivos: se ajustarán con el cajón impreso (§12).

---

## 8. El panel de Home Assistant

El panel es una **tarjeta personalizada**, `custom:cajonera-card`, que la propia integración sirve (no hay que copiarla a `/config/www` ni añadirla como recurso). Se pone en cualquier panel con:

```yaml
type: custom:cajonera-card
```

Tiene **cuatro pantallas que se sustituyen** una a otra dentro de la misma tarjeta: **buscar**, **ficha** de una pieza, **crear** y **editar**. Está pensada para el móvil (una columna, botones grandes, teclado numérico para las cantidades) y funciona igual en el PC. Lo que se escribe sobrevive a los refrescos de los sensores.

### 8.1 Las pantallas

```
┌ Buscar ──────────────────────────┐  ┌ Ficha ───────────────────────────┐
│ [ torn|                ][Buscar] │  │ ← Volver               [Editar]  │
│ ▣ Tornillo M3x8    B1 · 40 uds   │  │        ┌────────────┐            │
│ ▣ Tornillo M3x12   B3 · 12 uds   │  │        │   (foto)   │            │
│ + Crear «torn»                   │  │        └────────────┘            │
│                                  │  │ Tornillo M3x8                    │
│      1      2      3             │  │ Tornillería · IPN M3-8           │
│  C [ C1 ] [ C2 ] [ C3 ]          │  │ B1 ................... 40 uds    │
│  B [ B1 ........ ] [▓B3▓]        │  │ B3 ...................  5 uds    │
│  A [ A1 ] [ A2 ] [ A3 ]          │  │ [Añadir] [Retirar] [Actualizar a]│
│                ▓ = borde rojo    │  │ Cajón [B1 ▾]  Cantidad [ 10 ]    │
│ Existencias bajas (1): …         │  │ [          Confirmar           ] │
│ [Redescubrir] [Sincronizar]      │  │ Mover: [B3 ▾] → [C1 ▾] [todo]    │
└──────────────────────────────────┘  └──────────────────────────────────┘
```

**Buscar.**

- **Autocompleta** desde **2 letras**, **300 ms** después de la última tecla, con hasta **8 sugerencias** (nombre, referencia/IPN y palabras clave; también las piezas que no están en ningún cajón, como "sin cajón") y, si el texto no es el nombre exacto de ninguna, una última fila **"+ Crear «texto»"**. Una respuesta más vieja que la última petición se descarta, así que escribir deprisa no deja sugerencias de un texto anterior.
- **Las sugerencias encienden sus cajones** mientras se escribe (`cajonera.iluminar_busqueda`), solo cuando la tarjeta acepta la respuesta, y se apagan al borrar el texto, con Escape o al ir a crear. `cajonera.sugerir` no enciende nada ni toca el contexto: solo contesta.
- Elegir una sugerencia (tocándola, o con ↑/↓ e Intro) abre su **ficha**. **Intro** sin ninguna marcada hace la búsqueda completa (`inventario_buscar`, §4.2) y muestra la lista de resultados, cada uno con su «Retirar».
- La **cuadrícula** se dibuja a partir de la posición y el tamaño de cada cajón (`sensor.cajonera_mapa`); un cajón doble ocupa dos celdas y la base lleva la marca "base". Cada celda muestra el color real del LED en ese momento y un **borde rojo** si tiene piezas bajas. Los cajones sin posición se listan aparte.
- **Tocar una celda** enciende ese cajón solo, en cian, 30 s (`cajonera.seleccionar`), y muestra debajo **qué hay dentro** (`cajonera.contenido_cajon`), con cantidad y «Retirar» en cada pieza.
- Debajo, la lista **"Existencias bajas"** y los botones **"Redescubrir cajonera"** y **"Sincronizar ubicaciones"** (§5.2).

**Ficha** (`cajonera.pieza`, que también enciende los cajones de la pieza y fija el contexto):

- Foto, nombre, categoría, IPN, descripción, aviso de mínimo, **una línea por cajón** (sumando sus existencias) y lo que haya **fuera de la cajonera**.
- Una acción a elegir, **Añadir** (por defecto), **Retirar** o **Actualizar a** (con la cantidad actual ya puesta), un cajón (por defecto, el que más tiene) y una cantidad. Al añadir se puede elegir cualquier cajón; al retirar, solo los de la pieza.
- **Mover** de un cajón a otro; sin cantidad, se mueve todo.
- Cada botón de escritura se desactiva hasta que llega la respuesta, para que no se registre dos veces. Cada `frase` sale como aviso en pantalla.

**Crear** (desde "+ Crear «texto»", con ese texto como nombre):

- Primero la **categoría** (con "+ Nueva categoría…" en la misma lista, `cajonera.categoria_crear`). Al elegirla, `cajonera.sugerir_cajon` propone un cajón: el que más existencias tiene de esa categoría ("Ya hay piezas de esta categoría en el B1."), si no, el primer cajón vacío ("Primer cajón vacío."), y si no, ninguno ("Elige un cajón."). La tarjeta lo enciende en **magenta** (`cajonera.guardar_aqui`) y tocar otra celda lo cambia. Al salir de la pantalla se apaga (`cajonera.guardar_apagar`).
- Cantidad inicial, y opcionales IPN, mínimo, palabras clave, descripción y **foto**. `cajonera.pieza_crear` crea la pieza con su existencia en ese cajón ("Hecho. He creado Tornillo M4x10 con 50 en el B1.") y abre su ficha.
- Un nombre que ya existe (sin distinguir mayúsculas) no se duplica: "Ya existe «Tornillo M3x8». Ábrela para añadir.", con un botón para abrirla.

**Editar:** el mismo formulario, relleno, sin cajón ni cantidad (`cajonera.pieza_editar` cambia solo lo que se ha tocado: nombre, descripción, categoría, palabras clave, IPN, mínimo). Las **palabras clave** importan también para la voz (§9.3).

### 8.2 Flujo de la tarjeta

```mermaid
flowchart TD
    B["Buscar<br/>(escribir 2 letras o más)"] -- "300 ms: sugerir" --> S["Sugerencias, hasta 8<br/>(iluminar_busqueda enciende sus cajones)"]
    S -- "elegir una" --> F["Ficha<br/>(pieza: enciende sus cajones)"]
    S -- "+ Crear «texto»" --> C["Nueva pieza"]
    B -- "Intro sin sugerencia marcada" --> R["Resultados<br/>(inventario_buscar)"]
    R -- "tocar una pieza" --> F
    B -- "tocar un cajón" --> D["Contenido del cajón<br/>(seleccionar + contenido_cajon)"]
    R -- Retirar --> W1["inventario_retirar"]
    D -- Retirar --> W1
    F -- "Añadir / Retirar / Actualizar a" --> W2["inventario_anadir,<br/>inventario_retirar o inventario_actualizar"]
    F -- Mover --> W3["inventario_mover"]
    F -- Editar --> E["Editar pieza<br/>(pieza_editar, y la foto con pieza_imagen)"]
    C -- "categoría: sugerir_cajon + guardar_aqui" --> C
    C -- "Crear pieza" --> W4["pieza_crear<br/>(y después pieza_imagen si hay foto)"]
    W4 --> F
    W1 --> EV(["Evento cajonera_orden<br/>para el Echo (§4.7)"])
    W2 --> EV
    W3 --> EV
```

### 8.3 Fotos de las piezas

Cada pieza puede tener **una** foto, que es el campo `image` de la pieza en InvenTree. Se ve como miniatura (48 px) en las sugerencias, más grande en la ficha (hasta unos 200 px de alto) y en el formulario de editar. Una pieza sin foto muestra un icono neutro en las sugerencias y en el formulario de editar, nunca una imagen rota; en la ficha simplemente no se muestra ninguna imagen.

**Cómo se pone** (pantallas de crear y de editar):

| Control | Qué hace |
|---|---|
| **Subir foto** | Abre el selector de ficheros (en el móvil, cámara o galería). La tarjeta **reduce la foto en el navegador**: lado mayor de 1000 px, JPEG; una foto típica queda en unos 150 KB. Si el navegador no sabe leerla (HEIC en algunos PC): "No puedo leer esa imagen. Prueba con otra o usa un enlace." |
| **Usar enlace** | Se pega una dirección y **la descarga HA**, no InvenTree. Solo `http` y `https`; las direcciones de la red de casa (privadas, de bucle local o de enlace local) se rechazan, también tras cada redirección (como mucho 3), y la foto no puede pasar de **5 MB**. Solo se comprueba que la dirección sea pública: una dirección pública que vuelva a entrar en tu red (tu IP pública o nombre DDNS con redirección de puertos) se acepta; los bytes solo se guardan si de verdad son una imagen y nunca se envía ninguna credencial |
| **Quitar foto** | Borra la foto de la pieza |

- En **editar**, un cambio de foto **se guarda al momento** ("Se guarda al momento"), no con el botón «Guardar», y «Volver» no lo deshace.
- Los enlaces pegados y las fotos subidas viajan como datos del servicio, y el *recorder* de HA guarda los eventos `call_service` (10 días por defecto): no pegues enlaces que lleven credenciales. Excluir ese tipo de evento del *recorder* es posible pero demasiado amplio para recomendarlo por defecto.
- En **crear**, la foto elegida se guarda justo después de crear la pieza. Si eso falla, la pieza queda creada: "La pieza se ha creado, pero la foto no se ha guardado. Añádela desde la ficha."
- HA comprueba que lo recibido es de verdad una imagen **por sus primeros bytes** (JPEG, PNG, WebP o GIF), nunca por el nombre, y le pone un nombre de fichero nuevo cada vez (`<pieza>_<8 hex>.<ext>`). Frases: "Foto guardada.", "Foto quitada.", "No es una imagen válida.", "La imagen pesa más de 5 MB.", "Esa dirección no es válida o no se puede usar.", "No he podido descargar la imagen."
- `cajonera.pieza_imagen` es **solo de la tarjeta** y tiene su propio plazo de **25 s** (una descarga y una subida por el túnel tardan), separado de los 3,5 s de las órdenes de inventario. Si se agota: "No sé si se ha guardado la foto. Revisa antes de repetirlo." Repetirlo no hace daño: la foto acaba siendo la misma.

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant T as Tarjeta (navegador)
    participant HA as Home Assistant
    participant W as Web del enlace
    participant I as InvenTree

    U->>T: Subir foto (cámara o galería)
    T->>T: la reduce a 1000 px, JPEG
    T->>HA: pieza_imagen(pieza_pk, imagen_base64)
    Note over T,HA: o bien pieza_imagen(pieza_pk, url)
    opt con enlace
        HA->>HA: comprueba que la dirección es pública
        HA->>W: descarga, como mucho 5 MB
        W-->>HA: bytes
    end
    HA->>HA: comprueba que es JPEG, PNG, WebP o GIF
    HA->>I: PATCH de la pieza con la imagen (nombre de fichero nuevo)
    I-->>HA: ok
    HA-->>T: "Foto guardada." y el token de versión nuevo
```

**Cómo se ve.** El navegador nunca habla con InvenTree, y una etiqueta `<img>` no puede mandar el token de HA. Por eso:

1. `cajonera.sugerir` y `cajonera.pieza` dan, por cada pieza, un **token de versión** de su foto (8 caracteres sacados de la ruta del fichero; vacío si no tiene). Nunca dan la ruta ni la dirección de InvenTree. Como cada foto nueva tiene un nombre de fichero nuevo, el token cambia y nunca se ve una foto vieja.
2. La tarjeta pide a HA que **firme** la dirección de su vista de fotos, `/api/cajonera/imagen/<pieza>/<mini|grande>?v=<token>`. La firma vale **1 hora**; la tarjeta la reutiliza 50 minutos, una firma por pieza, tamaño y versión, para que el navegador pueda guardar la imagen en caché.
3. La vista, detrás del login de HA, busca la ruta de la foto (`mini` es la miniatura que genera InvenTree; `grande`, la imagen entera), la **descarga de InvenTree con el token de HA** y la entrega. HA guarda unas cachés pequeñas en memoria (rutas de cada pieza 5 minutos; unos 40 ficheros o 32 MB) para que diez sugerencias no sean veinte peticiones por el túnel. Una foto de más de 10 MB no se muestra.

```mermaid
sequenceDiagram
    autonumber
    participant T as Tarjeta
    participant HA as Home Assistant
    participant V as Vista de fotos de HA
    participant I as InvenTree

    T->>HA: auth/sign_path de /api/cajonera/imagen/pieza/mini?v=token
    HA-->>T: ruta firmada (1 h)
    T->>V: GET de la ruta firmada (img src)
    alt ya en la caché de HA
        V-->>T: 200 con la foto
    else hay que pedirla
        V->>I: GET /media/part_images/… con el token de HA
        alt el proxy de InvenTree sirve /media/ al token
            I-->>V: 200 con la foto
            V-->>T: 200, el navegador la guarda 1 día
        else el proxy redirige al login (302 a /web)
            I-->>V: 302
            V-->>T: 404: icono «sin foto» y un aviso en el log, una vez
        end
    end
```

> **Requisito para ver las fotos (limitación conocida).** Subir y quitar fotos va por la API de InvenTree y no depende de esto (comprobado en la instalación actual). **Verlas** exige que InvenTree sirva sus ficheros de medios (`/media/part_images/…`) a peticiones que llevan el **token de la API**. En la instalación actual (InvenTree 1.7.3 detrás de un túnel de Cloudflare) se ha comprobado que no: un GET de un fichero de medios con un token válido contesta **`302 → /web`**, probablemente porque el proxy inverso solo sirve los medios a sesiones del navegador. Mientras sea así, la tarjeta muestra el icono "sin foto" en todas las piezas y HA escribe una vez por arranque un aviso que empieza por *"InvenTree did not serve part photos: its media files are not reachable with the API token"*.
>
> **Cómo se arregla:** que el proxy reenvíe `/media/` al servidor de InvenTree (o al de medios) para las peticiones con la cabecera `Authorization: Token …`, o que exima `/media/part_images/` de su autenticación. Para comprobarlo:
>
> ```
> curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Token <token>" https://<tu-inventree>/media/part_images/no-existe.png
> ```
>
> Debe contestar `404` (o `200` con un fichero real), nunca `302`, `401` ni `403`. El README de `ha-cajonera` tiene esta misma sección ("Photos need InvenTree's media files to be reachable with the API token").

Las fotos se guardan en caché en memoria por ruta de fichero: sustituir una foto desde la tarjeta siempre funciona (nombre aleatorio nuevo cada vez), pero sustituirla en la web de InvenTree con el mismo nombre de fichero mantiene la foto vieja en HA hasta que se reinicie. Una foto subida desde la propia web de InvenTree cuyo nombre de fichero tenga caracteres distintos de letras, dígitos, punto, guion bajo, guion o espacio (por ejemplo, letras con tilde) no se muestra: la tarjeta cae al icono neutro, sin avisar. Las fotos subidas desde la tarjeta siempre funcionan. Tras arreglar el proxy, hay que recargar la página de la tarjeta en el navegador: una foto que falló queda marcada como rota hasta 50 minutos.

Cada foto que se sustituye deja el fichero anterior en el directorio de medios de InvenTree; si importa el espacio, hay que limpiarlos en InvenTree.

---

## 9. Las órdenes de voz

### 9.1 Intents de la skill «mi atlas»

Todas las órdenes van al mismo servicio de HA, `cajonera.voz`, con una `accion`. Las frases salen del modelo de la skill (`alexa/model_template.json` en `ha-cajonera`), que tiene muchas más variantes que las de la tabla; las de escritura también van con "que…" ("dile a mi atlas que añada…").

| Intent | Frases de ejemplo | `accion` |
|---|---|---|
| `LocalizarInventarioIntent` | "dónde están los tornillos M3", "dónde guardo las tuercas", "busca …" | `buscar` |
| `ConsultarInventarioIntent` | "cuántos tornillos quedan", "cuánto queda de huevos", "stock de …" | `buscar` |
| `AnadirInventarioIntent` | "añade cincuenta tornillos", "guarda seis huevos", "he comprado doce tuercas", "añade **un** tornillo" | `anadir` |
| `RestarInventarioIntent` | "he cogido tres tornillos M3", "resta dos tuercas", "he gastado …", "he cogido tres" (con contexto) | `retirar` |
| `ActualizarInventarioIntent` | "actualiza huevos a doce", "deja los tornillos en cuarenta", "pon … a …" | `actualizar` |
| `RespuestaCantidadIntent` | "cincuenta", "son doce" | Contesta a "¿Cuántos?" |
| `RespuestaCajonIntent` | "en el be tres", "cajón ce uno" | Contesta a "¿En cuál?" |
| `RespuestaPiezaIntent` | "el de m tres por ocho", "me refiero a …" | Contesta a "¿Cuál?" |
| `AMAZON.HelpIntent`, `StopIntent`, `CancelIntent`, `NoIntent`, `NavigateHomeIntent`, `FallbackIntent` | "ayuda", "para", "cancela", "no" | Ayuda, despedida o "No te he entendido…" |

- Con una skill propia, Alexa **necesita el nombre de invocación**: "pregunta a mi atlas…", "dile a mi atlas…", o "abre mi atlas" y luego las órdenes seguidas (§4.5). Con Alexa+ es todavía más importante nombrarla (§4.5).
- **"Un" y "una" son 1; sin número, pregunta.** Se han quitado del modelo las frases que ponían una cantidad a partir de lo que suena a un comentario ("hay doce huevos", "quedan…", "tengo…") y el nombre suelto de una pieza como consulta.
- **No hay intents** para "¿qué me falta?" ni para crear piezas o borrar nada por voz (§1.2, §12).

### 9.2 Cómo se entiende el nombre de la pieza

Los nombres de InvenTree no tienen por qué coincidir con cómo se dicen ("tornillos M3" frente a "Tornillo M3x8 DIN912"), y Alexa transcribe "m3x8" como "M3X8", "m tres por ocho" o "eme tres equis ocho". Por eso hay tres capas:

1. **El modelo de la skill lleva todas las piezas.** El slot `producto` es de tipo `TipoProducto`, con un valor por pieza activa de InvenTree cuyo identificador es el de la pieza. Alexa devuelve el identificador, no la palabra.
2. **Una palabra compartida** ("tornillos" está en las palabras clave de varias piezas) devuelve **todas** esas piezas, y la Lambda manda también lo que se dijo. Al buscar, HA las busca todas sin preguntar; al escribir, HA **se queda con las que nombra lo dicho** (§4.3), y si aún quedan varias, pregunta "¿Cuál?" y cruza la respuesta con las ofrecidas (§4.5).
3. **Cuando Alexa no resuelve nada**, llega el texto tal cual. HA lo busca en InvenTree (un nombre exacto gana; si hay varias, cuentan las que están en algún cajón) y, si InvenTree no encuentra nada, compara **formas habladas**: minúsculas, sin acentos, números dichos pasados a cifras, "por" y "equis" como `x`, "eme" como `m`, y el plural de la primera palabra, de modo que "tornillos m tres por ocho" y "Tornillo M3x8" quedan iguales.

### 9.3 El modelo de la skill se genera desde InvenTree

El modelo de interacción no se mantiene a mano: lo genera `alexa/generate_model.py` (en `ha-cajonera`) a partir de InvenTree, y el usuario lo importa en la consola de Alexa (*Build → Interaction Model → JSON Editor*, *Save* y *Build*). Hay que volver a generarlo cada vez que se añaden o renombran piezas o cajones.

- **`TipoProducto`:** por cada pieza activa, su nombre y cada palabra clave, limpios (minúsculas, sin símbolos). Lo que lleva cifras se escribe con palabras, porque los valores solo admiten letras ("m3 por 8" → "m tres por ocho"). Se añade el plural o el singular de las palabras sueltas; los demás plurales tienen que venir en las palabras clave. Una pieza sin ninguna forma pronunciable se deja fuera con un aviso.
- **`TipoCajon`:** un valor por cajón con cómo se dice ("be tres", "b tres", "ve tres"); solo filas de la A a la J.
- Antes de escribir, el generador muestra **qué ha cambiado** desde la última vez (piezas nuevas, quitadas o renombradas) y avisa por encima de **500 valores** (Alexa reconoce peor las listas largas); `--dry-run` solo enseña el resumen. Nunca habla con Amazon.
- **Para que Alexa entienda mejor:** rellenar las **palabras clave** de cada pieza en InvenTree (o en «Editar» de la tarjeta) **tal como se dicen**, con plurales y sinónimos: "resistencias, 10k, diez kilos".

---

## 10. Enfoques considerados

| Enfoque | Cómo | A favor | En contra | |
|---|---|---|---|---|
| **A · HA coordina, Lambda de puente** | Alexa → Lambda → HA → InvenTree | Una sola implementación de buscar, descontar y avisar; HA ya conoce el mapa de cajones; voz y panel se comportan igual por construcción | Si HA cae, Alexa no puede encender nada; la Lambda que había cambió de papel | **Elegido**, con respaldo de lectura |
| B · La Lambda coordina la voz | Lambda → InvenTree, y luego Lambda → HA para encender; el panel consulta InvenTree por su cuenta | Aprovecha la Lambda tal cual; Alexa responde sin HA | Dos implementaciones de la misma lógica que acaban divergiendo; la Lambda necesita conocer el mapa de cajones | Descartado: rompe **I3** con el tiempo |
| C · Un servicio intermedio propio | Un microservicio entre todos | Lógica fuera de HA, más testeable | Una pieza más que desplegar y mantener, para un sistema doméstico | Descartado: sobra |

**El respaldo** (Lambda lee InvenTree si HA no responde) se añade a A porque cuesta poco, reutiliza el código que la Lambda ya tenía para consultar InvenTree y cubre el caso más útil ("¿dónde está?") sin crear un segundo camino de escritura.

**Decisiones de la implementación:**

| Asunto | Elegido | Descartado |
|---|---|---|
| Cómo habla HA con InvenTree | Una **integración propia en Python** (`custom_components/cajonera`), con la lógica separada de HA y probada con tests | `rest_command` y scripts de HA: no dan para las reglas por cajón ni para los tests |
| Servicios para la voz | **Uno solo**, `cajonera.voz`, con una `accion` | Un servicio por acción: más superficie, y las reglas acabarían copiadas entre ellos |
| Datos que faltan por voz | **Alexa pregunta y el usuario contesta** ("en el B3") | Obligar a repetir la orden entera |
| Piezas que conoce Alexa | **Modelo generado desde InvenTree** | Una lista mantenida a mano, o entidades dinámicas de Alexa (solo viven una sesión y no sirven para "pregunta a mi atlas…") |
| Panel | **Una tarjeta con pantallas que se sustituyen** | Dos tarjetas (buscar y dar de alta): la cuadrícula duplicada y "buscar, no está, crear" partido en dos |
| Distribución | **Repositorio propio `ha-cajonera` con HACS** | Seguir en este repositorio y copiar un zip a mano |
| Fotos en el navegador | **Vista de HA con URL firmada** y cachés | La foto en base64 dentro de cada respuesta (pesada y sin caché), o hacer públicos los medios de InvenTree en Cloudflare (expone todos los ficheros) |
| Fotos desde un enlace | **Las descarga HA**, comprobando la dirección | Que las descargue InvenTree: la instalación actual no tiene ese ajuste |

---

## 11. Qué cambia en los documentos existentes

Los cambios que pedía la primera versión de este documento **ya están hechos**:

| Documento | Cambio | Estado |
|---|---|---|
| `01_especificacion_funcional.md` | **F4** y **F5** sobre InvenTree, requisitos I1–I7, **R6** y **A9**, estados S1–S4 en §4.1, y quitar "contar unidades o avisar de existencias bajas" de §7 | Hecho |
| `02_diseno_hardware.md` | Base en la **esquina inferior izquierda** (§7.5 y dibujo de §1); `SET_LED` con "alternar dos colores" y "N destellos y volver" (§8.3) | Hecho |
| `04_diseno_software.md` | Fuera `text.cajon_NN_contenido`, dentro el nombre de la matriz (§5.1); búsqueda en la integración `cajonera` (§5.2); error "fuera de la retícula" (§4.2) | Hecho |
| `README.md` y `homeassistant/README.md` | Este documento en el índice; la carpeta `homeassistant/` apunta a `ha-cajonera` | Hecho |

**Pendiente**, para que los demás documentos reflejen lo que se ha construido después:

| Documento | Cambio |
|---|---|
| `01_especificacion_funcional.md` | Objetivos **I8** (fotos) e **I9** (aviso en el Echo). En §4.1, los estados **Seleccionado** (cian, 30 s, S9) y **Guárdalo aquí** (magenta, S6, ya construido) |
| `04_diseno_software.md` | En §5.2, los puntos de entrada ya no son solo `inventario_buscar` e `inventario_retirar`: la voz entra por `cajonera.voz` y la tarjeta usa además los servicios de §8. Lo que el controlador tendrá que recibir incluye las órdenes `seleccionar` y `guardar_aqui` (§7.3) |

---

## 12. Lo que queda por hacer

Las preguntas que la primera versión dejaba abiertas ya están contestadas en el código:

- **Cómo llama HA a InvenTree:** con la integración propia `cajonera` (§10). Sus servicios son el único punto de entrada; la lista completa, con sus campos, está en el README y en `services.yaml` de `ha-cajonera`.
- **Cómo llama la Lambda a HA y recibe la frase:** `POST /api/services/cajonera/voz?return_response`, que devuelve la frase, si se hizo y, si falta algo, la pregunta (§4.5).
- **Orden de los resultados:** el de relevancia de InvenTree, con los límites de §4.2 (10 cajones encendidos, tres cajones y tres piezas por cajón en la frase, 8 sugerencias).
- **Diseño de la tarjeta:** §8.

Lo que **sigue pendiente**:

- **El firmware del controlador**, que sustituya al simulador (fases 6–8 de `plan_firmware.md`) y haga los efectos del LED de §7.2 en el cajón real, incluidas las órdenes `seleccionar` y `guardar_aqui`.
- **Ver las fotos** en la instalación actual: configurar el proxy de InvenTree para que sirva `/media/` al token de la API (§8.3).
- Las políticas de **Cloudflare Access** en InvenTree (qué correos pueden entrar, cuánto dura la sesión), según §2.3; al activarlo, HA tiene que hablar con InvenTree por la red local.
- Los **colores exactos** (valores RGB) de cada modo, ajustados con el cajón impreso, y la prueba naranja frente a ámbar (§7.2).
- Los modos S3, S4, S5, S7 y S8 (§7.2), la orden de voz "¿qué me falta?" y la lista de la compra automática (§6).
- Limpiar en InvenTree los ficheros de las fotos sustituidas, si el espacio importa.

**Dónde está el código y el diseño detallado:** la integración (`custom_components/cajonera`, con la lógica en `logic/` y la tarjeta en `frontend/`) y el puente de Alexa (`alexa/`: Lambda, generador del modelo y guía de despliegue) están en el repositorio [`ha-cajonera`](https://github.com/Jaimee007/ha-cajonera), con sus documentos de diseño en `docs/superpowers/specs/` (tarjeta de inventario, puente de Alexa y fotos de las piezas). La primera implementación partió del plan `docs/superpowers/plans/2026-11-24-inventario-ha-inventree.md` de este repositorio, cuando el código aún vivía en `homeassistant/`.
