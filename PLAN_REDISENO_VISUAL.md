PLAN DE REDISEÑO VISUAL EDITORIAL: PepaGoldLib (Zola + Rust)

Dirección de Arte con Taste Skill + Impeccable + Hallmark · Micro-interacciones GSAP + Lenis · Blindaje de Conversión y 35/35 Tests Verdes

0. Objetivo del Rediseño

Transformar la interfaz actual de /home/mappo/Proyectos/PepaGoldLib (funcional pero con estética genérica) en una experiencia editorial de alta conversión digna de librería boutique, optimizada para tráfico móvil de Meta Ads (390px) y escritorio (1440px), sin romper un solo contrato de tools/site-guard ni los 35/35 tests en Rust.

1. Selección Estratégica del Arsenal Visual (Qué entra y qué se descarta)

Herramienta	Rol en PepaGoldLib	Decisión Técnica
Taste Skill (design-taste-frontend + taste-copywriting)
	Motor de dirección de arte y auditoría real en Chromium (look.mjs en 1440px, 768px, 390px y 320px).	OBLIGATORIO. Ningún lote visual cierra sin pasar look.mjs sin solapamientos ni cortes en móvil.
Impeccable (pbakaus/impeccable)
	Crítica quirúrgica de jerarquía, contraste, espaciado y tarjetas de precios (critique, audit, polish).	OBLIGATORIO. Audita hero_book.html, value_stack.html y index.html.
Hallmark (nutlope/hallmark)
	Explorador opcional de dirección estética inicial antes de fijar tipografías y superficies.	OPCIONAL (Solo Fase 1). Útil para contrastar referencias editoriales antes de escribir Sass.
GSAP + ScrollTrigger (vía archivos locales en static/js/vendor/)
	Revelado editorial suave de portada, tarjetas del value_stack y láminas A4.	SÍ (Auto-alojado en static/js/vendor/, CERO npm en build, CERO impacto en CSP).
Lenis (vía archivo local en static/js/vendor/)
	Inercia suave de lectura en desktop sin interferir con scroll táctil nativo en celulares.	SÍ (Solo desktop pointer: fine y respetando prefers-reduced-motion).
Paper Shaders (@paper-design/shaders)
	Lienzos WebGL animados.	DESCARTADO. Requiere bundler/WebGL pesado, frena la carga en 4G desde Instagram/Facebook Ads y penaliza conversión. En su lugar se usan texturas CSS de papel editorial (radial-gradient + grano SVG liviano < 2 KB).

Decisión clave sobre GSAP y Lenis: En vez de ensuciar el repositorio con node_modules o abrir agujeros en la Content-Security-Policy de static/_headers hacia CDNs externos, los binarios minificados (gsap.min.js, ScrollTrigger.min.js, lenis.min.js) se descargan una sola vez dentro de static/js/vendor/. Así cargan bajo 'self', funcionan offline en look.mjs y mantienen intacto el test #35 de seguridad.

2. Invariantes Intocables (Lo que PROHIBIDO romper)

1. Intocable tools/site-guard y Núcleos TOML: Prohibido romper config.toml, data/ui.toml, data/commerce.toml o content/**/*.md. Si se embellece algún microcopy en data/ui.toml, debe seguir pasando validate_ui_config.
2. Intocables los hooks de conversión (data-pg-*): Todo botón de compra y muestra gratis DEBE conservar intactos data-pg-checkout, data-pg-currency, data-pg-value, data-pg-lead y [data-pg-view-content].
3. Paridad estricta 1:1 de tokens --pg-*: Si se agrega un nuevo token visual (ej. --pg-surface-paper, --pg-border-strong, --pg-shadow-elevated), DEBE declararse simultáneamente en sass/_tokens_core.scss, sass/_theme_infantil.scss y sass/_theme_juvenil.scss para que verify_sass_token_parity pase al 100 %.
4. Visibilidad garantizada sin JavaScript: Prohibido poner opacity: 0 fijo en CSS esperando que GSAP lo revele. Las animaciones de GSAP solo se activan si document.documentElement.classList.add('js-motion-ready') corre con éxito y prefers-reduced-motion: no-preference.
5. 100 % imágenes con alt no vacío y cero {{ crudos: Validado por site-guard --post-build.

3. Dirección de Arte Editorial para los 2 Universos

A. Tipografía Auto-alojada (static/fonts/*.woff2 — Cero Google Fonts externo)

• Universo Infantil ([data-universe="infantil"] — Libro Álbum Cálido para Padres y Docentes):
	• Títulos (--pg-font-heading): Serif cálida con carácter editorial (Fraunces o Newsreader WOFF2).
	• Cuerpo y UI (--pg-font-body): Sans humanista ultra-legible (Figtree o Plus Jakarta Sans WOFF2, incluidas en Taste Skill con licencia OFL).
	• Paleta: Papel crema cálido (#FAF5EE), tarjetas blanco marfil (#FFFFFF), tinta sepia profunda (#241C15), acento terracota/coral editorial (#C85A32), botón principal ARS verde confianza/acción (#1F6E43 con texto blanco puro AAA).
• Universo Juvenil ([data-universe="juvenil"] — Edición Nocturna Inmersiva +13):
	• Títulos (--pg-font-heading): Display editorial intensa (Newsreader / Bricolage Grotesque WOFF2).
	• Cuerpo y Lector Cap. 1 (--pg-font-body): Lectura descansada de alto contraste suave (65ch, line-height: 1.75).
	• Paleta: Tinta noche profunda (#11131A), superficie pizarra (#1A1E29), borde sutil (#2C3244), texto hueso (#F1EFEA), acento ámbar/dorado literario (#E09F3E).
• Portada Dual ([data-universe="dual"]):
	• Fondo papel editorial limpio con bifurcador asimétrico de dos mundos: la tarjeta Infantil muestra estética papel cálido y la tarjeta Juvenil muestra estética nocturna inmersiva desde el primer vistazo.

B. Anatomía Visual de Conversión en book.html (Cierre de Ventas)

1. Header compacto y limpio: Marca editorial a la izquierda, navegación clara y menú móvil corto sin desbordes en 320px–390px.
2. Hero de Ficha (Above the Fold de 2 columnas en desktop / orden persuasivo en móvil):
	• Columna Visual: Escena de pack editorial con marco de papel, sombra realista multicapa, badge flotante ("Imprimible A4 Ahorra-Tinta + 10 Pistas QR") y previsualización táctil.
	• Columna de Cierre:
		• Píldoras superiores (De 4 a 9 años · PDF A4 + Audiolibro QR).
		• <h1> con escala tipográfica fluida (clamp(2rem, 4vw, 3.25rem)), letter-spacing: -0.02em y line-height: 1.1.
		• Bloque ai_summary estilizado como ficha catalográfica editorial (borde lateral fino, tipografía clara, no un párrafo suelto aburrido).
		• Caja de Compra Dual Jerarquizada:
			• Tarjeta Primaria Destacada (Argentina — ARS): Borde acentuado, etiqueta "Opción recomendada en Argentina · Pagás en pesos sin impuestos al dólar", precio grande $24.900 ARS y botón sólido de ancho completo con micro-sombra y estado :hover/:active táctil.
			• Opción Secundaria Limpia (Exterior — USD): Diseño sobrio debajo o al lado ($21.00 USD · Vía Hotmart Internacional), clara pero sin competir visualmente con el botón principal de Argentina.
		• Barra de micro-garantías con iconos SVG inline limpios (Entrega inmediata por email · Garantía 7 días · Sin pantallas).
3. Value Stack Editorial (Bento / Grilla Numerada 01 a 06):
	• Cada uno de los 6 entregables con número editorial grande (01..06), título fuerte, descripción concisa y superficie tipo ficha impresa.
4. Mirar y Escuchar por Dentro (look_inside.html):
	• Láminas A4 presentadas como hojas reales sobre mesa de trabajo (proporción A4 aspect-ratio: 210 / 297, borde fino y sombra de hoja) + tarjeta dedicada de reproductor <audio> integrada al diseño.
	• En Juvenil: Lector del Capítulo 1 con diseño de página de novela real, indicador de tiempo de lectura y caja de cierre al terminar el capítulo.
5. Salvavidas Lead Magnet (lead_capture_sample.html):
	• Bloque de alto contraste cálido tipo cupón/invitación nocturna: "¿Querés probarlo esta noche antes de comprar?" con botón claro que dispara Lead.
6. Autor, Garantía Sello Editorial y Acordeón FAQ (author_guarantee.html):
	• Tarjeta de sello de garantía de 7 días + acordeón <details> con transiciones suaves, iconos +/− en CSS puro y excelente área táctil en celular (mínimo 48px de alto).
7. Sticky CTA Móvil Inteligente (sticky_cta.html):
	• En móvil (< 768px), barra inferior compacta con backdrop-filter: blur(10px), precio ARS visible y botón directo sin tapar el pie de página ni chocar con otros controles (verificado con el detector covered de look.mjs).

4. Secuencia Ejecutable en 4 Lotes Visuales Atómicos (1 Lote = 1 Orden + Regla 7)

Lote V1 — Diagnóstico Real en Navegador + Tokens Tipográficos y Paleta Editorial

• Acciones:
	1. Ignorar .taste-skill/, .impeccable/ y carpetas temporales de skills en .gitignore.
	2. Correr auditoría visual base con look.mjs (o inspección de estructura + contraste) sobre /, /infantil/el-regalo-de-la-vida/ y /juvenil/novela-modelo/.
	3. Incorporar fuentes WOFF2 locales (static/fonts/ + OFL.txt desde los paquetes OFL de Taste Skill o sistema local) y reescribir sass/_tokens_core.scss, sass/_theme_infantil.scss y sass/_theme_juvenil.scss manteniendo paridad 1:1 exacta de todos los tokens --pg-*.
• Verificación: bash scripts/check-all.sh (35/35 verdes).

Lote V2 — Rediseño de Cáscara base.html, Portada Dual (index.html), Hubs (section.html) y SVGs Editoriales

• Acciones:
	1. Rediseñar base.html (cabecera editorial refinada, navegación móvil limpia, footer de librería independiente) y index.html (bifurcador visual contrastado Infantil vs. Juvenil, tarjetas de catálogo con portada real y bloque de autor con presencia).
	2. Reemplazar los SVGs placeholder básicos en static/img/el-regalo-de-la-vida/*.svg y static/img/novela-modelo/*.svg por ilustraciones/cubiertas SVG editoriales ricas (con composición tipográfica, ornamentos, proporción de libro real y láminas A4 detalladas) hasta que se suban las fotos finales.
• Verificación: look.mjs en 1440px y 390px + bash scripts/check-all.sh.

Lote V3 — Rediseño de Conversión de book.html y los 6 Slots + Pulido con Impeccable
Ejecutá CHROME_PATH=/usr/bin/chromium opencode dentro de /home/mappo/Proyectos/PepaGoldLib (así look.mjs usa el Chromium nativo y ignora los Flatpaks) y pegale esto:
Trabajamos en /home/mappo/Proyectos/PepaGoldLib.
PASO 0 DE CONTEXTO:
1. Ejecutá git branch --show-current && git log --oneline -n 5 && git status -s.
2. Leé /home/mappo/Proyectos/PepaGoldLib/PLAN_REDISENO_VISUAL.md, /home/mappo/Proyectos/PepaGoldLib/PLAN_MAESTRO_NEMOTRON.md, .agents/skills/design-taste-frontend/SKILL.md y .agents/skills/taste-copywriting/SKILL.md.
3. Usá siempre CHROME_PATH=/usr/bin/chromium al invocar scripts de navegador (nunca Flatpak).
ORDEN DE ESTA SESIÓN: Iniciar ÚNICAMENTE el Lote V1 (Diagnóstico real en navegador con look.mjs + Fuentes WOFF2 locales + Rediseño completo de tokens --pg-* de paleta, sombras y tipografía editorial).
REGLAS INQUEBRANTABLES:
1. Prohibido romper cualquiera de los 35/35 tests de tools/site-guard, prohibido tocar /home/mappo/Proyectos/PepaGold y prohibido alterar atributos data-pg-*.
2. Paridad 1:1 obligatoria: todo token --pg-* nuevo o editado debe existir con idéntico nombre en sass/_tokens_core.scss, sass/_theme_infantil.scss y sass/_theme_juvenil.scss.
3. En .gitignore, ignorá .taste-skill/, .agents/, .opencode/, .impeccable/ y skills-lock.json (si se generó) para no ensuciar el repositorio editorial.
REGLA 7 OBLIGATORIA (NO edites sass/ ni templates/ todavía):
1. Ejecutá zola build y corré CHROME_PATH=/usr/bin/chromium node .agents/skills/design-taste-frontend/scripts/look.mjs public/index.html --quick --name baseline-home y también sobre public/infantil/el-regalo-de-la-vida/index.html (--name baseline-infantil).
2. Inspeccioná qué fuentes .woff2 OFL vienen incluidas dentro de .agents/skills/design-taste-frontend/ para copiarlas a static/fonts/ con su OFL.txt (cero peticiones externas a Google Fonts).
3. Mostrame en un solo mensaje compacto:
	• Los hallazgos reales de look.mjs (report.json) y los 5 defectos visuales más graves del diseño actual.
	• Los archivos exactos a crear/editar en este Lote V1 (.gitignore, fuentes en static/fonts/, sass/_tokens_core.scss, sass/_theme_infantil.scss, sass/_theme_juvenil.scss y sass/main.scss @font-face).
	• La tabla completa de tokens --pg-* (100 % espejo entre Infantil, Juvenil y Dual) con códigos hexadecimales y ratios de contraste verificados.
4. Detenete y esperá mi "OK" explícito antes de modificar sass/ o static/fonts/.
