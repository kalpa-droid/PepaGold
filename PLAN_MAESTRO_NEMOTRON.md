# PLAN MAESTRO BLINDADO: PepaGoldLib (Zola + Rust)
**Arquitectura Modular de Núcleos y Motores · Cierre de Ventas Editorial · Blindaje Anti-Error OpenCode + Nemotron 3 Super VL**

---

## 0. Propósito y Principio Rector
Construir en `/home/mappo/Proyectos/PepaGoldLib` una web editorial ultrarrápida en **Zola + Rust** para **Editorial Kalpagráfica (José Ramiro Burgos)** con dos universos (`Infantil` y `Juvenil`), diseñada específicamente para **cerrar ventas de libros** (corrigiendo la fricción post-clic de Meta Ads en Argentina y el mercado internacional), **dominar SEO + GEO/AEO** (Google, ChatGPT, Claude, Perplexity) y operar bajo una **arquitectura desacoplada de Núcleos y Motores** donde cambiar un libro, un precio, un tema o una pasarela **nunca rompe el resto del sistema**.

---

## 1. Rutas, Alcance y Bloque "NO TOCAR"

* **Proyecto activo (lectura/escritura):** `/home/mappo/Proyectos/PepaGoldLib`
* **Proyecto de referencia (SOLO LECTURA ESTRICTA):** `/home/mappo/Proyectos/PepaGold`
* **PROHIBIDO TOCAR / NO MEZCLAR CONTEXTO:**
  * Prohibido modificar, borrar, mover o commitear cualquier archivo dentro de `/home/mappo/Proyectos/PepaGold` o `/home/mappo/Proyectos/foto-print`.
  * Prohibido arrastrar nombres, rutas, dependencias o contratos de proyectos previos (`EditorLee`, `FacturLee`, `LEECV`, `React`, `Vite`, `Vitest`, `wasm-bindgen`). Este repositorio es **100 % Zola (Tera + Sass + TOML/Markdown) + Rust CLI (`tools/site-guard`)**.

---

## 2. Arquitectura de Núcleos y Motores (Desacoplamiento Total para que Nada se Rompa al Cambiar Algo)

Para garantizar que puedas agregar libros, cambiar precios en ARS/USD, ajustar bloques de venta o rediseñar un universo sin provocar regresiones en cadena, el sistema se divide en **3 Núcleos de Datos (SSOT)** y **5 Motores Independientes (DAG estricto sin dependencias circulares)**.

```text
+-------------------------------------------------------------------+
|                    NÚCLEOS DE DATOS (SSOT)                        |
|  [N1] config.toml        (Marca, Dominio, Pixel ID, Redes)        |
|  [N2] data/ui.toml       (Diccionario UI, Legales, Confianza)     |
|  [N3] content/**/*.md    (Catálogo de Libros y Páginas)           |
+---------------------------------+---------------------------------+
                                  |
         +------------------------+------------------------+
         v                                                 v
+-----------------------------------+   +-----------------------------------+
|  [M1] MOTOR RUST: CONTRACT GUARD  |   |  [M2] MOTOR RUST: GEO/LLM INDEXER |
|  tools/site-guard/src/contracts.rs|   |  tools/site-guard/src/llms_gen.rs |
|  Valida esquemas, precios enteros |   |  Genera static/llms.txt y         |
|  (u32/u64) y claves obligatorias. |   |  static/llms-full.txt en cada build|
+-----------------+-----------------+   +-----------------+-----------------+
                  |                                       |
                  +-------------------+-------------------+
                                      v
+-------------------------------------------------------------------+
|             [M3] MOTOR DE RENDERIZADO ESTÁTICO: ZOLA              |
|  templates/base.html -> book.html / section.html / index.html     |
|  Consume ÚNICAMENTE contratos validados por [M1]. Cero hardcodeo. |
+-----------------+-----------------------------------+-------------+
                  |                                   |
                  v                                   v
+-----------------------------------+   +-----------------------------------+
|  [M4] MOTOR DE CONVERSIÓN Y ADS   |   |  [M5] MOTOR RUST: POST-BUILD AUDIT|
|  partials/meta_tracking.html +    |   |  tools/site-guard/src/html_audit  |
|  partials/hero_book.html +        |   |  Audita public/**/*.html:         |
|  partials/lead_capture_sample.html|   |  JSON-LD válido, alt img, cero {{ |
+-----------------------------------+   +-----------------------------------+
```

### Reglas de Frontera entre Núcleos y Motores (Regla Anti-Rotura)
1. **Regla de Oro de Edición:** Si querés cambiar un precio, link de pago, texto comercial o agregar un libro nuevo, **solo tocás los Núcleos (`[N1]`, `[N2]`, `[N3]`)**. Nunca hace falta tocar código Rust ni plantillas Tera.
2. **Frontera Visual (`sass/_theme_infantil.scss` vs `sass/_theme_juvenil.scss`):** Ambos temas exponen exactamente las mismas variables CSS (`--bg-page`, `--bg-card`, `--text-main`, `--accent-primary`, `--accent-cta`, `--font-heading`, `--font-body`, `--radius-card`). Cambiar colores o tipografías de Juvenil jamás altera Infantil.
3. **Frontera Comercial (`partials/hero_book.html` + `partials/sticky_cta.html`):** Ninguna plantilla HTML puede contener URLs de Hotmart/Mercado Pago ni cifras hardcodeadas; todas leen `page.extra.price_ars`, `page.extra.price_usd_cents`, `page.extra.cta_mp_ars_url` y `page.extra.cta_hotmart_url`.
4. **Frontera de Tracking (`partials/meta_tracking.html`):** El Píxel de Meta y el reenvío de UTMs viven aislados en un único parcial con atributos `data-*`. Si mañana cambiás de plataforma de pago o de Pixel ID, solo modificás `[N1] config.toml`.

---

## 3. Arquitectura de Cierre de Ventas y Embudo de Conversión Editorial

Diseñada específicamente para resolver la fuga detectada en Meta Ads (alto interés en video, pero caída en la compra por fricción cambiar-a-dólares en Argentina, desconfianza en páginas externas genéricas y visitas frías que se van sin dejar contacto) y replicar los patrones de mayor tasa de cierre en venta directa de libros:

### 3.1. Anatomía del Primer Pantallazo ("Above the Fold" — 5 Segundos para Convencer)
En `templates/partials/hero_book.html`, antes de que el usuario haga scroll, debe ver sin ruido:
1. **Antetítulo de Identidad y Edad/Género:** Badge claro (`De 4 a 9 años · Lectura, audio y arte sin pantallas` en Infantil | `Fantasía / Misterio · +13 años · Lectura inmersiva` en Juvenil).
2. **Título + Subtítulo Orientado a Transformación:** No solo el nombre del libro, sino el resultado emocional y práctico para el comprador.
3. **Mockup de Producto Tangibilizado (Pack Desplegado):** Composición visual de alto impacto mostrando el libro impreso/digital junto con las láminas A4 desplegadas, el código QR de audio y el diploma/extras (en lugar de una portada plana aislada).
4. **Párrafo Canónico Citable (`ai_summary`, 45–65 palabras):** Resumen denso en hechos verificables (título, autor José Ramiro Burgos, sello Editorial Kalpagráfica, edad/género, cantidad de páginas/pistas, formato y precio) que convence al lector exigente y sirve de fuente directa para Google AI Overviews, ChatGPT y Perplexity.
5. **Caja de Decisión de Compra Dual (Eliminación de Fricción Monetaria):**
   * **Vía Local Argentina (ARS):** Precio explícito en pesos argentinos (`$XX.XXX ARS`) + botón primario `"Comprar en Pesos Argentinos (Mercado Pago / Transferencia)"` (`cta_mp_ars_url`), aclarando que evita impuestos internacionales sorpresa.
   * **Vía Internacional (USD):** Precio en dólares (`$21 USD`) + botón secundario de alto contraste `"Comprar Internacional ($21 USD · Hotmart)"` (`cta_hotmart_url`).
   * **Micro-garantías debajo del botón:** `Entrega digital inmediata en tu correo · Garantía de devolución de 7 días · Pago 100 % seguro`.

### 3.2. Secuencia Persuasiva de Scroll (De la Emoción a la Prueba y el Cierre)
La plantilla `templates/book.html` ensambla 6 motores visuales en orden psicológico estricto:
1. **`hero_book.html` (Promesa + Pack + Doble Pasarela):** Captura al comprador decidido en los primeros 10 segundos.
2. **`value_stack.html` (Desglose Tangible del Valor — "Todo lo que recibís hoy"):**
   * Tarjetas visuales con icono, título, descripción concreta y utilidad práctica de cada componente (ej. en *El regalo de la vida*: 7 cuentos en letra grande de lectura cómoda, 10 pistas de audiolibro narradas con acceso QR, 35 láminas de línea limpia A4 ahorra-tinta, 7 guías de charla familiar, 7 juegos sin pantallas de 5 minutos, Ritual de la Lámpara + recortables + diploma imprimible).
   * Tabla comparativa breve: *"Lo que cuesta una salida o un juguete descartable vs. Semanas de ritual compartido sin pantallas"*.
3. **`look_inside.html` (Prueba Sensorial — "Mirá y escuchá por dentro antes de decidir"):**
   * **Modo Infantil:** Galería de páginas interiores reales + muestra de lámina A4 lista para imprimir + **reproductor `<audio>` HTML5 nativo** con 1 pista completa de muestra (sin iframes pesados ni dependencias externas).
   * **Modo Juvenil:** **Lector Web Inmersivo del Capítulo 1 completo** con tipografía editorial serif/sans ajustable, tiempo estimado de lectura, etiquetas de tropos, advertencias de contenido colapsables (`<details>`) y botón de compra directa al terminar la última línea del capítulo.
4. **`lead_capture_sample.html` (Salvavidas Anti-Abandono — Lead Magnet por Libro):**
   * Para el 85–95 % de tráfico frío de Meta Ads que aún no saca la tarjeta en la primera visita:
   * **Infantil:** *"¿Querés probarlo esta noche antes de comprar? Descargá gratis el Cuento 1 + 1 lámina A4 para imprimir + 1 audio"* -> dispara evento `Lead` en Meta Pixel y entrega muestra inmediata.
   * **Juvenil:** *"Descargá el Capítulo 1 en PDF/EPUB y recibí aviso cuando salga la continuación"* -> dispara evento `Lead`.
5. **`author_guarantee.html` (Autoridad Humana + Cero Riesgo):**
   * Bloque cercano de **José Ramiro Burgos** y **Editorial Kalpagráfica** (por qué nació la obra, enfoque pedagógico/literario, respaldo real).
   * Sello destacado de **Garantía Incondicional de 7 Días**: si el material no cumple con lo prometido para tu familia o lectura, se reintegra el 100 % sin preguntas incómodas.
   * **Acordeón de Preguntas Frecuentes (`<details><summary>`)** sincronizado 1 a 1 con el esquema `FAQPage` JSON-LD (formatos, impresión en casa, uso en celular/tablet, medios de pago en Argentina y exterior, entrega).
6. **`sticky_cta.html` (Barra Flotante Persistente de Cierre):**
   * Barra inferior limpia que aparece tras pasar el hero, mostrando título corto, precio ARS/USD y botón directo de compra o muestra gratuita sin tapar el contenido.

### 3.3. Motor de Tracking Meta Ads y Atribución Limpia (`meta_tracking.html`)
* Carga condicional desde `config.toml` (`meta_pixel_id`). Si está vacío en desarrollo local, no emite errores.
* **Eventos estándar mapeados:**
  * `PageView` en todas las páginas.
  * `ViewContent` automático en cada ficha de libro (`content_name`, `content_ids`, `content_type: 'product'`, `value`, `currency`).
  * `Lead` al enviar/descargar la Muestra Gratis (`lead_capture_sample.html`).
  * `InitiateCheckout` al hacer clic en cualquier botón de compra (ARS o USD).
* **Pasaje automático de parámetros UTM y `src`:** Script ligero (< 25 líneas de JS vanilla sin dependencias) que captura `?utm_source=...&utm_medium=...&utm_campaign=...&utm_content=...&src=...` de la URL de aterrizaje, los persiste en `sessionStorage` y los anexa automáticamente al enlace saliente de Hotmart o Mercado Pago al hacer clic.

### 3.4. Motor SEO + GEO/AEO (Visibilidad Total en Buscadores e IAs)
* **JSON-LD estructurado y validado por Rust en cada build:**
  * Global: `Organization` (`Editorial Kalpagráfica`), `Person` (`José Ramiro Burgos`), `WebSite`.
  * Por ficha de libro: `BreadcrumbList`, `Book`, `Product` con múltiples `Offer` (ARS y USD con disponibilidad `InStock`), `Audiobook` (cuando `audio_tracks_count > 0`) y `FAQPage`.
* **Archivos índice para motores generativos:** `static/llms.txt` (mapa conciso y estructurado) y `static/llms-full.txt` (catálogo completo con sinopsis, precios, edades, formatos y URLs canónicas) regenerados automáticamente por `tools/site-guard --pre-build`.

---

## 4. Las 8 Reglas Anti-Error para OpenCode + Nemotron 3 Super VL

Estas reglas previenen literalmente todos los fallos históricos observados con OpenCode + Nemotron (contaminación de contexto, bucles de repetición, `use *`, archivos creados sin cablear, olvido de archivos espejo, deriva flotante `f64` en precios o declaraciones prematuras sin tests nuevos):

1. **Un solo Lote por orden e higiene de sesión:**
   * Ejecutar **únicamente** el Lote solicitado por el usuario. Prohibido adelantar archivos de lotes siguientes.
   * Abrir una **sesión limpia nueva de OpenCode cada 2 lotes** (antes del Lote 2, antes del Lote 4 y antes del Lote 6).
   * Todo turno comienza ejecutando: `git branch --show-current && git log --oneline -n 5 && git status -s`.
   * **Corte anti-loop:** Si un comando o plantilla falla 2 veces seguidas con el mismo error, o el agente repite una misma frase de diagnóstico, detenerse de inmediato y reportar la línea exacta del error sin reescribir archivos enteros.
2. **Plan de archivos y firmas antes de editar (Regla 7):**
   * Antes de crear o modificar código en cada Lote, listar: ruta exacta de cada archivo, structs/claves/bloques Tera que define o modifica, y **desde qué archivo activo se importa o renderiza**. Esperar el **"OK"** explícito del usuario antes de escribir una sola línea.
3. **Cero código muerto y trazabilidad de punta a punta ("último milímetro"):**
   * Todo dato nuevo de un libro (`content/<universo>/<slug>/index.md`) debe quedar conectado de punta a punta dentro del mismo Lote:
     `Frontmatter TOML` -> `Validación struct Rust (contracts.rs)` -> `Render HTML (templates/)` -> `JSON-LD (head_seo_jsonld.html)` -> `Índice IA (static/llms.txt y llms-full.txt)`.
4. **Control de Archivos Espejo / Gemelos:**
   * `data/ui.toml` <-> `tools/site-guard/src/contracts.rs` <-> `templates/*.html`.
   * `content/<universo>/<slug>/index.md` <-> `templates/book.html` <-> `templates/partials/head_seo_jsonld.html` <-> `tools/site-guard/src/llms_gen.rs`.
   * `sass/_theme_infantil.scss` <-> `sass/_theme_juvenil.scss` (paridad exacta de nombres de variables CSS).
5. **Reglas estrictas de Rust en `tools/site-guard`:**
   * **Prohibido `use *` (glob imports):** Usar siempre imports explícitos (`use serde::{Deserialize, Serialize};`).
   * **Prohibido `f64` / `f32` para dinero:** Usar exclusivamente enteros sin signo (`price_usd_cents: u32`, `price_ars: u64`) y formatear decimales con división/módulo entero (`cents / 100`, `cents % 100`) para evitar deriva flotante entre TOML, HTML y Schema.org.
   * **Dependencias cerradas tras Lote 1:** Una vez fijado `tools/site-guard/Cargo.toml` en el Lote 1 (`serde`, `serde_json`, `toml`, `walkdir`), queda prohibido agregar crates externos en lotes posteriores.
6. **Fuente Única de Verdad (SSOT) y Nomenclatura Consistente:**
   * Claves técnicas en `snake_case` en inglés consistente (`price_usd_cents`, `price_ars`, `age_range`, `cta_hotmart_url`, `cta_mp_ars_url`, `sample_download_url`, `ai_summary`, `value_stack`, `faqs`) y valores visibles en español rioplatense/neutro cuidado.
   * Prohibido hardcodear precios, enlaces de pago o textos comerciales en `templates/*.html`.
7. **Puerta de Verificación Determinista por Lote (Prohibido declarar victoria prematura):**
   * Ningún Lote se cierra sin mostrar en consola la salida real de:
     1. `cargo test --manifest-path tools/site-guard/Cargo.toml` (verificando el incremento exacto de tests verdes).
     2. `cargo run --manifest-path tools/site-guard/Cargo.toml -- --pre-build`
     3. `zola check && zola build`
     4. `cargo run --manifest-path tools/site-guard/Cargo.toml -- --post-build`
     5. `git diff --stat`
8. **Auditoría de 10 Segundos y Commit Local por Lote:**
   * Antes de cada commit local, ejecutar `bash scripts/audit-before-commit.sh` (comprueba que `/home/mappo/Proyectos/PepaGold` esté intacto, que no queden `TODO`/`FIXME` ni llaves sin renderizar `{{` en `public/`, que `Cargo.toml` no tenga crates no autorizados y que todos los conteos coincidan).
   * Realizar `git commit` local al cierre de cada Lote; ejecutar `git push` únicamente al finalizar el Lote 6 con toda la suite en 0 errores.

---

## 5. Árbol Exacto del Proyecto (`/home/mappo/Proyectos/PepaGoldLib`)

```text
/home/mappo/Proyectos/PepaGoldLib/
├── .gitignore
├── PLAN_MAESTRO_NEMOTRON.md
├── config.toml                                 # [N1] Núcleo de configuración global (Zola + Pixel + Editorial)
├── data/
│   └── ui.toml                                 # [N2] Núcleo de textos UI, garantías, legales y etiquetas
├── content/                                    # [N3] Núcleo de catálogo y páginas editoriales
│   ├── _index.md                               # Portada dual
│   ├── sobre-el-autor.md                       # Biografía y manifiesto de José Ramiro Burgos
│   ├── infantil/
│   │   ├── _index.md                           # Hub Universo Infantil
│   │   └── el-regalo-de-la-vida/
│   │       └── index.md                        # Ficha maestra completa de conversión
│   └── juvenil/
│       ├── _index.md                           # Hub Universo Juvenil
│       └── novela-modelo/
│           └── index.md                        # Ficha modelo con lector web de Capítulo 1
├── sass/
│   ├── main.scss                               # Núcleo estructural responsive, grids, botones y lectura
│   ├── _theme_infantil.scss                    # Motor visual cálido (padres/docentes, 4-9 años)
│   └── _theme_juvenil.scss                     # Motor visual editorial inmersivo (+13 años)
├── templates/                                  # [M3 + M4] Motor de renderizado y conversión
│   ├── base.html                               # Layout base con selector de universo y parciales globales
│   ├── index.html                              # Portada selector de dos mundos + destacados
│   ├── section.html                            # Grilla filtrable/escaneable por universo
│   ├── page.html                               # Páginas institucionales / autor
│   ├── book.html                               # Plantilla maestra de cierre de ventas
│   └── partials/
│       ├── head_seo_jsonld.html                # Meta tags, OpenGraph y JSON-LD completo
│       ├── meta_tracking.html                  # Meta Pixel + eventos + pasaje automático de UTMs
│       ├── hero_book.html                      # Primer pantallazo: pack + ai_summary + doble pasarela ARS/USD
│       ├── value_stack.html                    # Desglose de valor tangible + comparativa
│       ├── look_inside.html                    # Galería + audio nativo (Infantil) / Lector Cap. 1 (Juvenil)
│       ├── lead_capture_sample.html            # Salvavidas de muestra gratuita (dispara Lead)
│       ├── author_guarantee.html               # Autor + Garantía 7 días + FAQs sincronizadas
│       └── sticky_cta.html                     # Barra flotante de cierre en móvil y escritorio
├── static/
│   ├── robots.txt                              # Permisos explícitos para Googlebot y bots de IA
│   ├── _headers                                # Caché agresiva de assets y cabeceras de seguridad
│   ├── llms.txt                                # [Generado por M2] Mapa rápido para IAs
│   ├── llms-full.txt                           # [Generado por M2] Catálogo completo para IAs
│   └── img/                                    # Portadas, packs desplegados y muestras A4
├── tools/
│   └── site-guard/                             # [M1 + M2 + M5] Guardián determinista en Rust
│       ├── Cargo.toml
│       └── src/
│           ├── main.rs                         # CLI: --pre-build y --post-build
│           ├── contracts.rs                    # Esquemas estrictos, precios enteros y paridad espejo
│           ├── llms_gen.rs                     # Generador automático de llms.txt y llms-full.txt
│           └── html_audit.rs                   # Auditor post-build de JSON-LD, alt img y placeholders
├── docs/
│   └── MIGRACION_PEPAGOLD.md                   # Relevamiento de solo lectura de PepaGold
└── scripts/
    ├── audit-before-commit.sh                  # Auditoría rápida de 10 segundos antes de cada commit
    └── check-all.sh                            # Pipeline completo pre-build -> zola -> post-build -> audit
```

---

## 6. Secuencia de Lotes Atómicos (1 Lote = 1 Orden)

### Lote 0: Relevamiento de `PepaGold` (Solo Lectura) y Script de Auditoría
* **Archivos a crear (máx. 3):**
  1. `docs/MIGRACION_PEPAGOLD.md`
  2. `scripts/audit-before-commit.sh`
  3. `.gitignore` (ignorando `public/` y `tools/site-guard/target/`)
* **Tareas exactas:**
  * Inspeccionar `/home/mappo/Proyectos/PepaGold` en modo **estrictamente solo lectura**. Documentar en `docs/MIGRACION_PEPAGOLD.md` sus secciones, textos en español rioplatense, bloques legales/garantías y estructura útil para migrar a `data/ui.toml` y `templates/`.
  * Inicializar repositorio Git en `/home/mappo/Proyectos/PepaGoldLib` (si no existe aún) y crear `scripts/audit-before-commit.sh` con permisos de ejecución (`chmod +x`).
* **Verificación obligatoria:** `bash scripts/audit-before-commit.sh && git status -s` -> `git commit` local del Lote 0.

### Lote 1: Núcleo `config.toml` + Motores Rust `site-guard` (`[M1]`, `[M2]`, `[M5]`)
* **Archivos a crear (máx. 6):**
  1. `config.toml`
  2. `tools/site-guard/Cargo.toml` (`serde`, `serde_json`, `toml`, `walkdir` únicamente)
  3. `tools/site-guard/src/contracts.rs`
  4. `tools/site-guard/src/llms_gen.rs`
  5. `tools/site-guard/src/html_audit.rs`
  6. `tools/site-guard/src/main.rs`
* **Tareas exactas:**
  * Definir en `contracts.rs` (sin `use *`, precios enteros `price_usd_cents: u32`, `price_ars: u64`) los contratos de `config.toml`, `data/ui.toml` y frontmatter `[extra]` de cada libro (soportando campos comunes + específicos de `infantil` y `juvenil`).
  * Implementar `--pre-build`: valida `config.toml`, `data/ui.toml` (si existe) y todos los libros en `content/infantil/*/index.md` y `content/juvenil/*/index.md`, y genera `static/llms.txt` y `static/llms-full.txt`.
  * Implementar `--post-build`: recorre `public/**/*.html`, valida que cada `<script type="application/ld+json">` sea JSON válido, verifica que no queden `{{` o `}}` crudos y que toda etiqueta `<img ...>` tenga `alt` no vacío.
  * Escribir **6 tests unitarios** en `tools/site-guard` (formateo exacto de `price_usd_cents` a `"21.00"`, detección de campo obligatorio faltante, rechazo de `price_ars == 0` sin marca gratuita, validación de JSON-LD válido/inválido, paridad de libros entre `content/` y `llms.txt`).
* **Verificación obligatoria:** `cargo test --manifest-path tools/site-guard/Cargo.toml` (6/6 verdes) -> `bash scripts/audit-before-commit.sh` -> `git commit` local.
* *(🔄 RECORDATORIO: Abrir sesión limpia nueva de OpenCode antes de iniciar el Lote 2).*

### Lote 2: Núcleo `data/ui.toml`, Motores Visuales Sass Duales y `base.html` + SEO/Tracking
* **Archivos a crear (máx. 7):**
  1. `data/ui.toml` (migrando claves reales de `PepaGold` + etiquetas comerciales ARS/USD y garantías)
  2. `sass/main.scss`
  3. `sass/_theme_infantil.scss`
  4. `sass/_theme_juvenil.scss`
  5. `templates/partials/head_seo_jsonld.html`
  6. `templates/partials/meta_tracking.html`
  7. `templates/base.html`
* **Tareas exactas:**
  * Conectar `templates/base.html` con `head_seo_jsonld.html` y `meta_tracking.html` (cero parciales huérfanos).
  * Activar `<body data-universe="{{ current_universe }}">` para alternar automáticamente entre `_theme_infantil.scss` y `_theme_juvenil.scss` mediante variables CSS puras.
  * Agregar **tests #7 y #8** en `tools/site-guard/src/contracts.rs` validando todas las claves obligatorias de `data/ui.toml` y la paridad de variables CSS entre ambos temas Sass.
* **Verificación obligatoria:** `cargo test --manifest-path tools/site-guard/Cargo.toml` (8/8 verdes) + `zola check` -> `bash scripts/audit-before-commit.sh` -> `git commit` local.

### Lote 3: Portada Dual (`/`), Hubs `/infantil/` y `/juvenil/` y Página del Autor
* **Archivos a crear (máx. 7):**
  1. `content/_index.md`
  2. `templates/index.html`
  3. `content/infantil/_index.md`
  4. `content/juvenil/_index.md`
  5. `templates/section.html`
  6. `content/sobre-el-autor.md`
  7. `templates/page.html`
* **Tareas exactas:**
  * En `templates/index.html`: selector inmediato de los dos mundos (*Universo Infantil: Lectura, escritura y noches sin pantallas* vs. *Universo Juvenil: Novelas e historias para adolescentes*), obras destacadas con acceso directo y presentación de **José Ramiro Burgos** (**Editorial Kalpagráfica**).
  * En `templates/section.html`: tarjetas limpias por universo mostrando edad recomendada (`Infantil`) o género/tropos (`Juvenil`), formato, precio claro ARS/USD y botón directo a la ficha de compra/muestra.
* **Verificación obligatoria:** `cargo run --manifest-path tools/site-guard/Cargo.toml -- --pre-build && zola build && cargo run --manifest-path tools/site-guard/Cargo.toml -- --post-build` -> `bash scripts/audit-before-commit.sh` -> `git commit` local.
* *(🔄 RECORDATORIO: Abrir sesión limpia nueva de OpenCode antes de iniciar el Lote 4).*

### Lote 4: Motor de Conversión `book.html` + Ficha Real *El regalo de la vida*
* **Archivos a crear (máx. 8):**
  1. `templates/book.html`
  2. `templates/partials/hero_book.html`
  3. `templates/partials/value_stack.html`
  4. `templates/partials/look_inside.html`
  5. `templates/partials/lead_capture_sample.html`
  6. `templates/partials/author_guarantee.html`
  7. `templates/partials/sticky_cta.html`
  8. `content/infantil/el-regalo-de-la-vida/index.md`
* **Tareas exactas:**
  * Ensamblar los 6 parciales dentro de `templates/book.html` en el mismo Lote.
  * Cargar los datos reales de *El regalo de la vida* (4 a 9 años): pack visual desplegado, párrafo citable `ai_summary`, doble botón de compra (ARS local + `$21 USD` internacional en Hotmart), entrega inmediata y garantía de 7 días.
  * Renderizar los 6 ítems del stack de valor (7 cuentos en letra grande, 10 pistas de audiolibro con QR, 35 láminas de línea limpia A4 ahorra-tinta, 7 guías de charla familiar, 7 juegos sin pantallas de 5 minutos, Ritual de la Lámpara + recortables + diploma), muestras visuales, reproductor `<audio>` nativo, bloque salvavidas de Muestra Gratis y 4 FAQs sincronizadas con `FAQPage` JSON-LD.
  * Agregar **tests #9 y #10** en `tools/site-guard` verificando que `public/infantil/el-regalo-de-la-vida/index.html` contenga esquemas válidos `Book`, `Audiobook`, `Product`/`Offer` y `FAQPage`.
* **Verificación obligatoria:** `cargo test --manifest-path tools/site-guard/Cargo.toml` (10/10 verdes) + `zola build` + `site-guard --post-build` -> `bash scripts/audit-before-commit.sh` -> `git commit` local.

### Lote 5: Experiencia Juvenil (Lector Web de Capítulo 1 + Tropos)
* **Archivos a tocar/crear (máx. 3):**
  1. `templates/partials/look_inside.html` (extensión condicional para lector web inmersivo de Capítulo 1 cuando `page.extra.universe == "juvenil"`)
  2. `content/juvenil/novela-modelo/index.md`
  3. `tools/site-guard/src/contracts.rs` (agregar **tests #11 y #12** para validar campos juveniles: `tropes`, `content_warnings`, `sample_chapter_title`, `reading_time_minutes`)
* **Tareas exactas:**
  * Renderizar el Capítulo 1 completo en HTML limpio con tipografía de lectura cómoda, tiempo estimado, etiquetas de tropos, desplegable opcional de advertencias de contenido y CTA de compra + captura de correo al finalizar el capítulo.
  * Confirmar paridad en `static/llms.txt` y `static/llms-full.txt`: 1 libro infantil + 1 novela juvenil listados con sus URLs y metadatos exactos.
* **Verificación obligatoria:** `cargo test --manifest-path tools/site-guard/Cargo.toml` (12/12 verdes) + `zola build` + `site-guard --post-build` -> `bash scripts/audit-before-commit.sh` -> `git commit` local.
* *(🔄 RECORDATORIO: Abrir sesión limpia nueva de OpenCode antes de iniciar el Lote 6).*

### Lote 6: `robots.txt`, `_headers`, Script Maestro `check-all.sh` y Auditoría Final
* **Archivos a crear (máx. 3):**
  1. `static/robots.txt` (habilitando explícitamente `Googlebot`, `OAI-SearchBot`, `GPTBot`, `ClaudeBot`, `PerplexityBot` + directiva `Sitemap:`)
  2. `static/_headers` (caché estática rápida y cabeceras de seguridad para Cloudflare Pages / Netlify / Vercel)
  3. `scripts/check-all.sh` (ejecuta `cargo test` -> `site-guard --pre-build` -> `zola check && zola build` -> `site-guard --post-build` -> `audit-before-commit.sh` en un solo comando)
* **Verificación final antes de push:**
  * `bash scripts/check-all.sh` con salida en **0 errores**, `public/` generado limpio, `llms.txt` y `sitemap.xml` sincronizados y `/home/mappo/Proyectos/PepaGold` sin modificaciones.
  * `git commit` local y `git push` limpio a GitHub.

---

## 7. Plantilla de Prompt Inicial para Pegarle a OpenCode en el Lote 0

Copiá y pegá exactamente este bloque al iniciar la primera sesión dentro de `/home/mappo/Proyectos/PepaGoldLib`:

```text
Trabajamos en /home/mappo/Proyectos/PepaGoldLib siguiendo estrictamente PLAN_MAESTRO_NEMOTRON.md.

REGLAS CRÍTICAS DE ESTA SESIÓN:
1. Ejecutá ÚNICAMENTE el Lote 0. Prohibido adelantar código del Lote 1.
2. /home/mappo/Proyectos/PepaGold es SOLO LECTURA. Prohibido modificar cualquier archivo fuera de /home/mappo/Proyectos/PepaGoldLib.
3. Antes de escribir cualquier archivo, corré `pwd && ls -la /home/mappo/Proyectos/PepaGoldLib && ls -la /home/mappo/Proyectos/PepaGold`, listame los 3 archivos exactos que vas a crear en el Lote 0 con su estructura (Regla 7) y esperá mi "OK".
```
