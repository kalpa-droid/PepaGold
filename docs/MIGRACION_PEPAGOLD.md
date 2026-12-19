# Relevamiento de Solo Lectura — PepaGold → PepaGoldLib

> **Estado:** Relevamiento en modo **estrictamente solo lectura** de  
> `/home/mappo/Proyectos/PepaGold`.  
> **No se modificó, creó ni borró ningún archivo dentro de PepaGold.**  
> Este documento sirve de insumo para la migración a la arquitectura Hexagonal V2  
> de PepaGoldLib (Editorial Kalpagráfica — José Ramiro Burgos).

---

## 1. Origen y Alcance de PepaGold

| Campo | Valor observado en PepaGold (solo lectura) |
|-------|---------------------------------------------|
| Directorio | `/home/mappo/Proyectos/PepaGold` |
| Dominio web | `https://pepagold.blog` |
| CMS Admin | `https://pepagold.blog/admin/` |
| Repositorio Git | Sí (`.git` presente) |
| Producto de referencia | **Laska Mini Set** (cosmética / skincare) |
| Público objetivo | 18–28 años |
| Idiomas publicados | es-ar, en-us, de, fr, it, pt-br, ru, zh, mx |
| Estructura principal | `es/`, `mx/`, `us/`, `de/`, `fr/`, `it/`, `pt/`, `ru/`, `zh/`, `blog/`, `api/`, `admin/`, `js/`, `assets/`, `scripts/` |

---

## 2. Contenido de PepaGold (observado, sin modificaciones)

### 2.1 Estructura de directorios

```
PepaGold/
├── es/                     # Landing principal (español de Argentina)
├── mx/, us/, de/, fr/, it/, pt/, ru/, zh/  # Versiones regionalizadas
├── blog/posts/<locale>/    # Artículos de blog (10 artículos identificados)
├── blog/                   # Hub de blog por idioma
├── api/                    # Endpoints del CMS
├── admin/                  # Panel de administración del CMS
├── assets/imagenes/        # Imágenes del producto y slider
├── js/                     # JavaScript de traducciones y lógica cliente
├── scripts/                # Scripts de generación/actualización de contenidos
├── extracted_cms/PepaGold-blog-cms/  # Export del CMS
├── index.html              # Landing raíz
├── template.html           # Plantilla base del sitio
├── style_guide.md          # Sistema de diseño (Warm Minimalist)
├── AGENTS.md               # Instrucciones automáticas del proyecto
├── EDITOR_WORKFLOW.md      # Flujo de trabajo editorial
├── translate_blog.py       # Traducción de artículos
├── validate_translations.py
├── build.sh / build_blog.py / compile.py
├── PepaGold-blog-cms.zip
└── robots.txt, manifest.json, sw.js, vercel.json, yandex_*.html
```

### 2.2 Secciones de la landing principal (`es/index.html`)

Se identificaron los siguientes bloques (vía atributos `data-i18n` y `<h2>`):

1. **Marquee promocional** (`marquee_promo`, `marquee_buy`, `marquee_save`, `marquee_eco`, `marquee_faq`) — oferta por tiempo limitado.
2. **Hero** (`headline`, `subhead`, `desc_tpl`, `btn`, `rating`) — promesa principal, CTA de compra y rating 4.9/5.
3. **Testimonios de usuario** (`isp_q1..6`, `isp_a1..6`) — 6 citas con autores y edades.
4. **Comparativa de gastos** (`p1_header`, `p1_sol`, `p2_title`, `p3_title`, etc.) — antes/después, problema vs solución.
5. **Beneficios del producto** (`ben1_title`..`ben4_title`) — 4 tarjetas: limpieza sin químicos, microfibra UpPoly, suave con tu piel, ecológico y duradero.
6. **Showcase de producto** (`showcase_title`) — "3 productos CARE en una sola caja".
7. **Ritual de uso** (`ritual_title`) — rutina simplificada.
8. **UGC / Unboxing** (`ugc_title`) — videos de apertura y uso diario.
9. **Reseñas de la comunidad** (`rev_title`).
10. **Línea de tiempo 30 días** (`time_title`).
11. **Ciencia** (`sci_title`) — respaldo científico.
12. **Eco / sostenibilidad** (`eco_title`).
13. **Detalle de producto** (`prod_title`) — Laska Mini Set (3 en 1), precio **44 €**.
14. **FAQ** (`faq_title`) — preguntas frecuentes con `<details>` y esquema `FAQPage` JSON-LD.
15. **Sobre PepaGold** (`about_title`) — información de la marca.
16. **Envíos y devoluciones** — 24–48h procesamiento, devoluciones 14–30 días según región.

### 2.3 Estructura de artículos de blog (`blog/posts/<locale>/`)

Cada artículo sigue las **reglas de redacción fija** de `AGENTS.md`:

- Apertura por síntoma (prohibido arrancar con definiciones técnicas).
- Máximo **20 palabras por oración**.
- Máximo **5 imágenes por artículo** (1 portada 16:9 + 4 por sección H2).
- Etiquetado único de imágenes (`portada`, `seccion-1`..`seccion-4`).
- Bloques interactivos (`:::tip`, `:::info`, `:::stat`, `:::checklist`, `:::quiz`, `:::funfact`).
- Esquema `FAQPage` JSON-LD incrustado en cada artículo.
- Traducciones en 10 idiomas manteniendo `concept` e hiper-localización.

### 2.4 Bloques legales y garantías observados

| Bloque | Texto observado en PepaGold |
|--------|-----------------------------|
| Envíos | "Envíos disponibles a tu región a través de la tienda oficial. Tu pedido será procesado en 24-48 horas hábiles." |
| Devoluciones | "Tienes hasta 14-30 días (según tu región) para solicitar devolución de productos sellados directamente con la plataforma." |
| Garantía | "Sello de garantía alemana que certifica que el producto ha sido testeado clínicamente y no produce alergias ni irritación." |
| Pago | Enlace externo a `new.mygreenway.eu/shop/...` (plataforma de terceros) |

### 2.5 Sistema de diseño (estilo cosmético — SE DESCARTA)

| Elemento | Valor en PepaGold | Acción en PepaGoldLib |
|----------|-------------------|------------------------|
| Color principal | `#D48C90` (Rosa Empolvado) | **DESCARTAR** — color cosmético |
| Color secundario | `#C97A7E` (Rosa Oscuro) | **DESCARTAR** |
| Color acento | `#E29578` (Terracota Cálido) | **DESCARTAR** |
| Fondo secundario | `#FAF6F5` (Arena Cálido) | **DESCARTAR** |
| Fuente titulares | `Georgia, "Times New Roman", serif` | Evaluar para `sass/_theme_*.scss` |
| Fuente cuerpo | `'Poppins', sans-serif` | Evaluar para `sass/_theme_*.scss` |
| Garantía | "garantía alemana" (clínica, piel) | **DESCARTAR** → reemplazar por garantía editorial de 7 días |
| Envíos físicos | 24–48h, productos sellados | **DESCARTAR** → libros digitales + audiolibro por email |
| Textos de cuidado de la piel | "piel sensible", "acné", "rosácea", etc. | **DESCARTAR** → textos de libros, audiolibros, lectura |

---

## 3. Qué SE DESCARTA (cero contaminación de cosmética)

Los siguientes elementos de PepaGold **no se importan** a PepaGoldLib porque pertenecen al universo de cosmética/skincare y no a la editorial de libros:

1. **Colores cosméticos:** `#D48C90`, `#C97A7E`, `#E29578`, `#FAF6F5`, `#FDF7F7`, `#2A2523`, `#5A524E`.
2. **"Garantía alemana":** sello de garantía clínica para productos de piel — se reemplaza por **Garantía Incondicional de 7 Días** editorial.
3. **Envíos físicos 24–48h:** PepaGold envía productos físicos. PepaGoldLib entrega **libros digitales e audiolibros por email de forma inmediata**.
4. **Textos de cuidado de la piel:** menciones a "piel sensible", "acné", "rosácea", "manto ácido", "microbioma cutáneo", etc. Se reemplazan por textos sobre libros, audiolibros, edades de lectura y géneros literarios.
5. **Enlace de compra externo a mygreenway.eu:** se reemplaza por pasarelas propias (Mercado Pago ARS + Hotmart USD).
6. **Precio 44 €:** se reemplaza por precios en ARS y USD definidos por libro.

---

## 4. Qué SÍ SE ADAPTA a Editorial Kalpagráfica

Los siguientes elementos de PepaGold **se adaptan** al universo editorial de libros:

| Elemento en PepaGold | Adaptación en PepaGoldLib |
|----------------------|---------------------------|
| Reglas de redacción (<20 palabras/oración, apertura por síntoma) | Se mantienen para copy de ventas de libros y descripciones de productos. |
| Máximo 5 imágenes por artículo | Se adapta a packs desplegados y láminas A4 de los libros. |
| Secuencia persuasiva (hero → beneficios → pruebas → FAQ → CTA) | Se reutiliza en `templates/book.html` y sus 6 parciales. |
| Estructura legal (envíos, devoluciones, garantía) | Se adapta a libros digitales: entrega inmediata por email, garantía de 7 días, pago 100% seguro. |
| Esquema `FAQPage` JSON-LD por artículo | Se reutiliza por ficha de libro en `head_seo_jsonld.html`. |
| `data-i18n` para internacionalización | Se inspira para el sistema de etiquetas UI en `data/ui.toml`. |
| `<details><summary>` para FAQs | Se reutiliza en `author_guarantee.html`. |

---

## 5. Mapeo de Responsabilidades a Núcleos V2

Cada responsabilidad identificada en PepaGold se asigna a su **Núcleo V2** correcto. Esto evita mezclar capas y garantiza el desacoplamiento total.

### 5.1 `config.toml` — [N1] Núcleo de Configuración Global

| Clave | Origen en PepaGold | Uso en PepaGoldLib |
|-------|--------------------|--------------------|
| `meta_pixel_id` | Pixel de Meta (tracking en landing) | ID del píxel de Meta para eventos de conversión editorial |
| `brand_name` | "PepaGold" | "Editorial Kalpagráfica" |

> **Nota:** `config.toml` contiene únicamente configuración global de marca, dominio, píxel y redes. **No** contiene precios ni pasarelas de pago.

### 5.2 `data/commerce.toml` — Núcleo de Comercio (V2)

| Clave | Origen en PepaGold | Uso en PepaGoldLib |
|-------|--------------------|--------------------|
| `gateways.ars.name` | "Mercado Pago / Transferencia" | Pasarela de pago local en pesos argentinos |
| `gateways.ars.url` | (enlace de compra externo) | `cta_mp_ars_url` por libro |
| `gateways.usd.name` | "Hotmart" | Pasarela internacional en dólares |
| `gateways.usd.url` | (enlace de compra externo) | `cta_hotmart_url` por libro |
| `guarantee.days` | "garantía alemana" (descartada) | 7 días (garantía editorial de devolución) |
| `guarantee.refund` | "100 % sin preguntas" | Reintegro del 100 % si el libro no cumple lo prometido |
| `delivery.method` | Envíos físicos 24–48h (descartado) | Entrega digital inmediata por email |

### 5.3 `data/ui.toml` — [N2] Núcleo de Textos de Interfaz

> **Únicamente** para textos y etiquetas de interfaz. **Nunca** para precios, URLs de pago o colores.

| Clave | Ejemplo de contenido |
|-------|----------------------|
| `labels.age_range_infantil` | "De 4 a 9 años" |
| `labels.age_range_juvenil` | "+13 años" |
| `labels.cta_buy_ars` | "Comprar en Pesos Argentinos" |
| `labels.cta_buy_usd` | "Comprar Internacional" |
| `labels.guarantee_text` | "Entrega digital inmediata en tu correo · Garantía de 7 días · Pago 100 % seguro" |
| `labels.faq_title` | "Preguntas frecuentes" |
| `labels.about_title` | "Sobre José Ramiro Burgos y Editorial Kalpagráfica" |

### 5.4 `sass/_theme_infantil.scss` y `sass/_theme_juvenil.scss` — Capa Visual

| Responsabilidad | Archivo |
|-----------------|---------|
| Colores y tipografías del universo Infantil | `sass/_theme_infantil.scss` |
| Colores y tipografías del universo Juvenil | `sass/_theme_juvenil.scss` |
| Paridad de variables CSS entre ambos temas | `--bg-page`, `--bg-card`, `--text-main`, `--accent-primary`, `--accent-cta`, `--font-heading`, `--font-body`, `--radius-card` |

> Los colores cosméticos de PepaGold (`#D48C90`, etc.) **no se importan**. Se definen nuevos valores en cada tema Sass.

### 5.5 `content/<universo>/<slug>/index.md` — [N3] Núcleo de Catálogo

Cada libro define en su frontmatter TOML:

| Campo | Tipo | Ejemplo |
|-------|------|---------|
| `title` | string | "El regalo de la vida" |
| `author` | string | "José Ramiro Burgos" |
| `extra.price_ars` | entero (u64) | precio en pesos argentinos |
| `extra.price_usd_cents` | entero (u32) | precio en centavos de dólar |
| `extra.cta_mp_ars_url` | string | URL de Mercado Pago |
| `extra.cta_hotmart_url` | string | URL de Hotmart |
| `extra.ai_summary` | string | párrafo citable 45–65 palabras |
| `extra.age_range` | string | "4 a 9 años" o "+13 años" |
| `extra.universe` | string | "infantil" o "juvenil" |
| `extra.audio_tracks_count` | entero | cantidad de pistas de audiolibro |

> **Nunca** hardcodear precios, URLs de pago o textos comerciales en `templates/*.html`. Todo lee del frontmatter TOML del libro.

---

## 6. Estructura Útil para Migrar a `templates/`

Los parciales de PepaGold que sirven de referencia estructural para PepaGoldLib:

| Parcial PepaGold (referencia) | Parcial PepaGoldLib (destino) | Propósito |
|-------------------------------|-------------------------------|-----------|
| Hero con promesa y CTA | `hero_book.html` | Primer pantallazo: pack + ai_summary + doble pasarela ARS/USD |
| Comparativa antes/después | `value_stack.html` | Desglose tangible del valor del libro |
| Galería de producto | `look_inside.html` | Prueba sensorial (galería + audio nativo Infantil / lector Cap. 1 Juvenil) |
| Muestra gratuita / descarga | `lead_capture_sample.html` | Salvavidas anti-abandono (dispara evento Lead) |
| Sobre la marca + garantía | `author_guarantee.html` | Autor + Garantía 7 días + FAQs sincronizadas |
| Barra flotante de cierre | `sticky_cta.html` | Barra inferior persistente con CTA de compra |

### Plantillas base

| Plantilla PepaGold | Plantilla PepaGoldLib |
|-------------------|----------------------|
| `template.html` | `templates/base.html` (con `<body data-universe="{{ current_universe }}">`) |
| `index.html` | `templates/index.html` (portada dual de dos universos) |
| — | `templates/section.html` (grilla por universo) |
| — | `templates/page.html` (páginas institucionales / autor) |

### SEO / JSON-LD

| Esquema PepaGold | Esquema PepaGoldLib |
|-----------------|---------------------|
| `FAQPage` por artículo | `FAQPage` por ficha de libro (en `head_seo_jsonld.html`) |
| JSON-LD incrustado en `<script type="application/ld+json">` | JSON-LD global (`Organization`, `Person`, `WebSite`) + por libro (`Book`, `Product`/`Offer`, `Audiobook`, `BreadcrumbList`, `FAQPage`) |

---

## 7. Conclusión del Relevamiento

PepaGold es un sitio de skincare/cosmética (Laska Mini Set) con una arquitectura multiidioma, reglas de redacción concisa (<20 palabras), estructura legal clara (envíos, devoluciones, garantía) y esquema FAQPage JSON-LD. **Nada de su contenido cosmético se importa a PepaGoldLib.** Se adaptan únicamente:

1. Las **reglas de redacción concisa** y la **secuencia persuasiva** de ventas.
2. La **estructura legal** adaptada a libros digitales (entrega inmediata por email, garantía de 7 días).
3. El **esquema FAQPage JSON-LD** y la estructura de plantillas para la arquitectura Zola + Rust de PepaGoldLib.

Cada responsabilidad queda mapeada a su Núcleo V2 correspondiente: `config.toml` (marca, píxel), `data/commerce.toml` (pasarelas, garantías), `data/ui.toml` (textos UI), `sass/_theme_*.scss` (colores y tipografías), y `content/<universo>/<slug>/index.md` (precios enteros y URLs de pago por libro).

</DOCEOF>
echo "MIGRACION_PEPAGOLD.md creado"
