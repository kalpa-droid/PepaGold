//! Contratos de datos para site-guard.
//! Cero uso de importaciones globales. Precios enteros únicamente.

use serde::{Deserialize, Serialize};
use std::collections::HashSet;

// ---------------------------------------------------------------------------
// Núcleo [N1] config.toml (estructura válida para Zola: raíz + [extra])
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SiteConfig {
    pub base_url: String,
    pub title: String,
    pub description: String,
    pub default_language: String,
    pub compile_sass: bool,
    pub generate_sitemap: bool,
    pub build_search_index: bool,
    pub extra: SiteExtra,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SiteExtra {
    #[serde(default)]
    pub store_name: Option<String>,
    pub brand_name: String,
    pub author_name: String,
    pub default_locale: String,
    pub meta_pixel_id: String,
    #[serde(default)]
    pub google_site_verification: Option<String>,
    pub enable_sticky_cta: bool,
    pub enable_utm_passthrough: bool,
    pub instagram: String,
    pub facebook: String,
}

// ---------------------------------------------------------------------------
// Núcleo de Comercio data/commerce.toml
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GatewayConfig {
    pub name: String,
    pub label: String,
    pub currency: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GatewaysConfig {
    #[serde(default)]
    pub ars: Option<GatewayConfig>,
    pub usd: GatewayConfig,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GuaranteeConfig {
    pub days: u32,
    pub refund_text: String,
    pub delivery: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PricingConfig {
    pub price_usd_cents_default: u32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UtmConfig {
    pub utm_allowed_keys: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CommerceConfig {
    pub gateways: GatewaysConfig,
    pub guarantee: GuaranteeConfig,
    pub pricing: PricingConfig,
    pub utm: UtmConfig,
}

// ---------------------------------------------------------------------------
// Núcleo [N3] content/<universo>/<slug>/index.md (frontmatter Zola +++ ... +++)
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BookFrontmatter {
    pub title: String,
    pub description: Option<String>,
    pub template: Option<String>,
    pub extra: BookExtra,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BookExtra {
    pub book_id: String,
    pub author: String,
    pub universe: String,
    pub age_range: String,
    pub reading_format: String,
    pub pages_count: u32,
    pub audio_tracks_count: u32,
    pub ai_summary: String,
    #[serde(default)]
    pub price_ars: u64,
    pub price_usd_cents: u32,
    #[serde(default)]
    pub cta_mp_ars_url: String,
    pub cta_hotmart_url: String,
    pub sample_download_url: String,
    pub cover_image: String,
    pub pack_mockup_image: String,
    pub inside_preview_images: Vec<String>,
    pub sample_audio_file: Option<String>,
    pub sections_enabled: Vec<String>,
    pub value_stack: Vec<ValueStackItem>,
    pub faqs: Vec<FaqItem>,
    #[serde(default)]
    pub tropes: Option<Vec<String>>,
    #[serde(default)]
    pub content_warnings: Option<Vec<String>>,
    #[serde(default)]
    pub sample_chapter_title: Option<String>,
    #[serde(default)]
    pub reading_time_minutes: Option<u32>,
    #[serde(default)]
    pub preview_video_file: Option<String>,
    #[serde(default)]
    pub preview_video_poster: Option<String>,
    #[serde(default)]
    pub locale: Option<String>,
    #[serde(default)]
    pub bilingual: Option<bool>,
    #[serde(default)]
    pub subtitle: Option<String>,
    #[serde(default)]
    pub badge_label: Option<String>,
    #[serde(default)]
    pub back_cover_image: Option<String>,
    #[serde(default)]
    pub cta_label: Option<String>,
    #[serde(default)]
    pub hero_hook: Option<String>,
    #[serde(default)]
    pub hero_hook_body: Option<String>,
    #[serde(default)]
    pub hero_value_title: Option<String>,
    #[serde(default)]
    pub hero_value_body: Option<String>,
    #[serde(default)]
    pub closing_headline: Option<String>,
    #[serde(default)]
    pub author_quote: Option<String>,
    #[serde(default)]
    pub first_story_slug: Option<String>,
    #[serde(default)]
    pub characters: Option<Vec<CharacterItem>>,
    #[serde(default)]
    pub summary_rows: Option<Vec<SummaryRow>>,
    #[serde(default)]
    pub preview_carousel: Option<Vec<PreviewSlide>>,
    #[serde(default)]
    pub companion_book_id: Option<String>,
    #[serde(default)]
    pub intro_audio_file: Option<String>,
    #[serde(default)]
    pub publisher: Option<String>,
    #[serde(default)]
    pub publisher_logo: Option<String>,
    #[serde(default)]
    pub interactive_url: Option<String>,
    #[serde(default)]
    pub interactive_label: Option<String>,
    #[serde(default)]
    pub collection_logo: Option<String>,
    #[serde(default)]
    pub mascota_image: Option<String>,
    #[serde(default)]
    pub collection_tag: Option<String>,
    #[serde(default)]
    pub quick_pills: Option<Vec<String>>,
    #[serde(default)]
    pub pillars: Option<Vec<PillarItem>>,
    #[serde(default)]
    pub testimonials: Option<Vec<TestimonialItem>>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PillarItem {
    #[serde(default)]
    pub icon: Option<String>,
    pub title: String,
    pub description: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TestimonialItem {
    pub quote: String,
    pub author: String,
    #[serde(default)]
    pub role: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CharacterItem {
    pub name: String,
    pub description: String,
    pub image: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SummaryRow {
    pub item: String,
    pub detail: String,
    pub benefit: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PreviewSlide {
    pub image: String,
    pub title: String,
    pub caption: String,
    #[serde(default)]
    pub tag: Option<String>,
    #[serde(default)]
    pub width: Option<u32>,
    #[serde(default)]
    pub height: Option<u32>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StoryFrontmatter {
    pub title: String,
    pub description: Option<String>,
    pub slug: Option<String>,
    pub template: Option<String>,
    pub weight: Option<u32>,
    pub extra: StoryExtra,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StoryExtra {
    pub story_id: String,
    pub book_id: String,
    pub book_title: String,
    pub universe: String,
    pub locale: String,
    pub story_num: u32,
    pub gift_subtitle: String,
    pub value_pill: String,
    pub value_desc: String,
    pub audio_file: String,
    pub cover_image: String,
    pub game_title: String,
    pub game_body: String,
    pub reflection_title: String,
    pub reflection_prompt: String,
    pub questions: Vec<String>,
    pub scenes: Vec<SceneItem>,
    #[serde(default)]
    pub prev_slug: Option<String>,
    #[serde(default)]
    pub prev_title: Option<String>,
    #[serde(default)]
    pub next_slug: Option<String>,
    #[serde(default)]
    pub next_title: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SceneItem {
    pub image: String,
    pub alt: String,
    pub text: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ValueStackItem {
    pub title: String,
    pub description: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FaqItem {
    pub question: String,
    pub answer: String,
}

// ---------------------------------------------------------------------------
// Núcleo [N2] data/ui.toml — Diccionario UI (texto visible en español, claves en inglés)
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UiConfig {
    pub nav: NavConfig,
    pub header: HeaderConfig,
    pub universes: UniversesConfig,
    pub buttons: ButtonsConfig,
    pub pricing: UiPricingConfig,
    pub guarantee: UiGuaranteeConfig,
    pub free_sample: FreeSampleConfig,
    pub author: AuthorConfig,
    pub footer: FooterConfig,
    pub legal: LegalConfig,
    #[serde(default)]
    pub app: Option<AppUiConfig>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AppUiConfig {
    pub library_btn: String,
    pub buy_btn: String,
    pub buy_btn_short: String,
    pub install_btn: String,
    pub drawer_title: String,
    pub switch_lang_code: String,
    pub current_lang_code: String,
    pub listen_btn: String,
    pub pause_btn: String,
    pub next_story: String,
    pub prev_story: String,
    pub back_to_story: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NavConfig {
    pub inicio: String,
    pub infantil: String,
    pub juvenil: String,
    pub sobre_el_autor: String,
    pub contacto: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HeaderConfig {
    pub marca: String,
    pub eslogan: String,
    pub autor: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UniversesConfig {
    pub infantil: UniverseUiConfig,
    pub juvenil: UniverseUiConfig,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UniverseUiConfig {
    pub nombre: String,
    pub edad: String,
    pub descripcion: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ButtonsConfig {
    pub cta_ars: String,
    pub cta_usd: String,
    pub free_sample: String,
    pub see_more: String,
    pub go_to_checkout: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UiPricingConfig {
    pub label_ars: String,
    pub label_usd: String,
    pub delivery: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UiGuaranteeConfig {
    pub title: String,
    pub text: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FreeSampleConfig {
    pub title: String,
    pub text_infantil: String,
    pub text_juvenil: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AuthorConfig {
    pub name: String,
    pub label: String,
    pub bio: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FooterConfig {
    pub rights: String,
    pub design: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LegalConfig {
    pub notice: String,
}

pub fn validate_ui_config(ui: &UiConfig) -> Vec<ValidationError> {
    let mut errors: Vec<ValidationError> = Vec::new();

    macro_rules! require_non_empty {
        ($field:expr, $value:expr) => {{
            if $value.trim().is_empty() {
                errors.push(ValidationError::new($field, "no puede estar vacío"));
            }
        }};
    }

    require_non_empty!("nav.inicio", &ui.nav.inicio);
    require_non_empty!("nav.infantil", &ui.nav.infantil);
    require_non_empty!("nav.juvenil", &ui.nav.juvenil);
    require_non_empty!("nav.sobre_el_autor", &ui.nav.sobre_el_autor);
    require_non_empty!("nav.contacto", &ui.nav.contacto);

    require_non_empty!("header.marca", &ui.header.marca);
    require_non_empty!("header.eslogan", &ui.header.eslogan);
    require_non_empty!("header.autor", &ui.header.autor);

    require_non_empty!("universes.infantil.nombre", &ui.universes.infantil.nombre);
    require_non_empty!("universes.infantil.edad", &ui.universes.infantil.edad);
    require_non_empty!("universes.infantil.descripcion", &ui.universes.infantil.descripcion);
    require_non_empty!("universes.juvenil.nombre", &ui.universes.juvenil.nombre);
    require_non_empty!("universes.juvenil.edad", &ui.universes.juvenil.edad);
    require_non_empty!("universes.juvenil.descripcion", &ui.universes.juvenil.descripcion);

    require_non_empty!("buttons.cta_ars", &ui.buttons.cta_ars);
    require_non_empty!("buttons.cta_usd", &ui.buttons.cta_usd);
    require_non_empty!("buttons.free_sample", &ui.buttons.free_sample);
    require_non_empty!("buttons.see_more", &ui.buttons.see_more);
    require_non_empty!("buttons.go_to_checkout", &ui.buttons.go_to_checkout);

    require_non_empty!("pricing.label_ars", &ui.pricing.label_ars);
    require_non_empty!("pricing.label_usd", &ui.pricing.label_usd);
    require_non_empty!("pricing.delivery", &ui.pricing.delivery);

    require_non_empty!("guarantee.title", &ui.guarantee.title);
    require_non_empty!("guarantee.text", &ui.guarantee.text);

    require_non_empty!("free_sample.title", &ui.free_sample.title);
    require_non_empty!("free_sample.text_infantil", &ui.free_sample.text_infantil);
    require_non_empty!("free_sample.text_juvenil", &ui.free_sample.text_juvenil);

    require_non_empty!("author.name", &ui.author.name);
    require_non_empty!("author.label", &ui.author.label);
    require_non_empty!("author.bio", &ui.author.bio);

    require_non_empty!("footer.rights", &ui.footer.rights);
    require_non_empty!("footer.design", &ui.footer.design);

    require_non_empty!("legal.notice", &ui.legal.notice);

    if let Some(app) = &ui.app {
        require_non_empty!("app.library_btn", &app.library_btn);
        require_non_empty!("app.buy_btn", &app.buy_btn);
        require_non_empty!("app.buy_btn_short", &app.buy_btn_short);
        require_non_empty!("app.install_btn", &app.install_btn);
        require_non_empty!("app.drawer_title", &app.drawer_title);
        require_non_empty!("app.switch_lang_code", &app.switch_lang_code);
        require_non_empty!("app.current_lang_code", &app.current_lang_code);
        require_non_empty!("app.listen_btn", &app.listen_btn);
        require_non_empty!("app.pause_btn", &app.pause_btn);
        require_non_empty!("app.next_story", &app.next_story);
        require_non_empty!("app.prev_story", &app.prev_story);
        require_non_empty!("app.back_to_story", &app.back_to_story);
    }

    errors
}

// ---------------------------------------------------------------------------
// Errores de validación
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ValidationError {
    pub field: String,
    pub message: String,
}

impl ValidationError {
    pub fn new(field: &str, message: &str) -> Self {
        ValidationError {
            field: field.to_string(),
            message: message.to_string(),
        }
    }
}

// ---------------------------------------------------------------------------
// Validación de ai_summary (45–65 palabras)
// ---------------------------------------------------------------------------

pub fn count_words(text: &str) -> usize {
    text.split_whitespace().count()
}

pub fn validate_ai_summary(ai_summary: &str) -> Option<ValidationError> {
    let words = count_words(ai_summary);
    if words < 45 || words > 65 {
        return Some(ValidationError::new(
            "extra.ai_summary",
            &format!(
                "ai_summary debe tener entre 45 y 65 palabras (actual: {})",
                words
            ),
        ));
    }
    None
}

// ---------------------------------------------------------------------------
// Validación de URLs https://
// ---------------------------------------------------------------------------

pub fn validate_https_url(field: &str, url: &str) -> Option<ValidationError> {
    if !url.starts_with("https://") {
        return Some(ValidationError::new(
            field,
            &format!("debe comenzar con https:// (actual: {})", url),
        ));
    }
    None
}

// ---------------------------------------------------------------------------
// Conjunto de tokens Sass --pg-* para paridad
// ---------------------------------------------------------------------------

pub fn extract_pg_tokens(scss: &str) -> HashSet<String> {
    let mut tokens = HashSet::new();
    for line in scss.lines() {
        for token in line.split_whitespace() {
            if token.starts_with("--pg-") {
                // Limpiar caracteres no alfanuméricos finales
                let clean: String = token
                    .chars()
                    .take_while(|c| c.is_alphanumeric() || *c == '-')
                    .collect();
                if !clean.is_empty() {
                    tokens.insert(clean);
                }
            }
        }
    }
    tokens
}

// ---------------------------------------------------------------------------
// Tests unitarios de contracts.rs
// ---------------------------------------------------------------------------

#[cfg(test)]
mod tests {
    use super::*;
    use crate::assets;
    use crate::compiler::compile_manifest;
    use serde_json::Value;
    use std::fs;
    use std::path::Path;
    use std::path::PathBuf;

    fn valid_extra() -> BookExtra {
        BookExtra {
            book_id: "el-regalo-de-la-vida".to_string(),
            author: "José Ramiro Burgos".to_string(),
            universe: "infantil".to_string(),
            age_range: "4 a 9 años".to_string(),
            reading_format: "libro impreso + digital".to_string(),
            pages_count: 48,
            audio_tracks_count: 10,
            ai_summary: "Un libro entrañable para niños de cuatro a nueve años que enseña valores de amistad y respeto. Incluye cuarenta y ocho páginas ilustradas, diez pistas de audio para escuchar antes de dormir, treinta y cinco láminas para imprimir y colorear, y un diploma al finalizar la lectura. Ideal para compartir en familia sin pantallas.".to_string(),
            price_ars: 21000,
            price_usd_cents: 2100,
            cta_mp_ars_url: "https://mpago.la/2pagos".to_string(),
            cta_hotmart_url: "https://hotmart.com/book".to_string(),
            sample_download_url: "https://pepagold.com.ar/sample.pdf".to_string(),
            cover_image: "static/img/cover.jpg".to_string(),
            pack_mockup_image: "static/img/pack.jpg".to_string(),
            inside_preview_images: vec!["static/img/preview1.jpg".to_string()],
            sample_audio_file: Some("static/img/audio.mp3".to_string()),
            sections_enabled: vec!["hero".to_string(), "value_stack".to_string()],
            value_stack: vec![ValueStackItem {
                title: "7 cuentos".to_string(),
                description: "en letra grande".to_string(),
            }],
            faqs: vec![FaqItem {
                question: "¿Qué incluye?".to_string(),
                answer: "Incluye libro y audiolibro.".to_string(),
            }],
            tropes: None,
            content_warnings: None,
            sample_chapter_title: None,
            reading_time_minutes: None,
            preview_video_file: None,
            preview_video_poster: None,
            locale: None,
            bilingual: None,
            subtitle: None,
            badge_label: None,
            back_cover_image: None,
            cta_label: None,
            hero_hook: None,
            hero_hook_body: None,
            hero_value_title: None,
            hero_value_body: None,
            closing_headline: None,
            author_quote: None,
            first_story_slug: None,
            characters: None,
            summary_rows: None,
            preview_carousel: None,
            companion_book_id: None,
            intro_audio_file: None,
            publisher: None,
            publisher_logo: None,
            interactive_url: None,
            interactive_label: None,
            collection_logo: None,
            mascota_image: None,
            collection_tag: None,
            quick_pills: None,
            pillars: None,
            testimonials: None,
        }
    }

    #[test]
    fn test_validate_ai_summary_correct_range() {
        let extra = valid_extra();
        let result = validate_ai_summary(&extra.ai_summary);
        assert!(result.is_none(), "ai_summary de 45-65 palabras debería ser válido: {:?}", result);
    }

    #[test]
    fn test_validate_ai_summary_too_short() {
        let extra = valid_extra();
        let short = "Demasiado corto para ser un resumen válido de este libro maravilloso que queremos vender en la editorial con muchas palabras pero no suficientes para alcanzar el mínimo requerido de cuarenta y cinco palabras que es lo que pide el contrato.";
        // Contar palabras
        let words = short.split_whitespace().count();
        assert!(words < 45, "el texto de prueba debe tener menos de 45 palabras, tiene {}", words);
        let result = validate_ai_summary(short);
        assert!(result.is_some(), "ai_summary demasiado corto debería fallar");
        assert_eq!(result.unwrap().field, "extra.ai_summary");
    }

    #[test]
    fn test_validate_ai_summary_too_long() {
        let long = "Este es un resumen muy largo que excede las sesenta y cinco palabras permitidas por el contrato de validación de ai_summary. Vamos a seguir agregando palabras para asegurarnos de que supere con creces el límite máximo de sesenta y cinco palabras establecido en el contrato. Aquí seguimos agregando más texto para rellenar y pasar el límite. Más palabras todavía. Y más. Y más. Hasta que sea demasiado largo.";
        let words = long.split_whitespace().count();
        assert!(words > 65, "el texto de prueba debe tener más de 65 palabras, tiene {}", words);
        let result = validate_ai_summary(&long);
        assert!(result.is_some(), "ai_summary demasiado largo debería fallar");
    }

    #[test]
    fn test_validate_https_url_ok() {
        assert!(validate_https_url("extra.cta_mp_ars_url", "https://mpago.la/x").is_none());
    }

    #[test]
    fn test_validate_https_url_rejects_http() {
        let result = validate_https_url("extra.cta_mp_ars_url", "http://mpago.la/x");
        assert!(result.is_some());
        assert_eq!(result.unwrap().field, "extra.cta_mp_ars_url");
    }

    #[test]
    fn test_extract_pg_tokens() {
        let scss = "--pg-color-primary: #ff0000; --pg-bg-card: #ffffff; otro: --pg-accent-cta;";
        let tokens = extract_pg_tokens(scss);
        assert!(tokens.contains("--pg-color-primary"));
        assert!(tokens.contains("--pg-bg-card"));
        assert!(tokens.contains("--pg-accent-cta"));
    }

    #[test]
    fn test_count_words() {
        assert_eq!(count_words("Hola mundo"), 2);
        assert_eq!(count_words(""), 0);
        assert_eq!(count_words("una"), 1);
    }

    #[test]
    fn test_validation_error_new() {
        let e = ValidationError::new("campo.test", "mensaje de error");
        assert_eq!(e.field, "campo.test");
        assert_eq!(e.message, "mensaje de error");
    }

    // --- Test #25: UiConfig válido -> sin errores ---
    fn valid_ui_config() -> UiConfig {
        UiConfig {
            nav: NavConfig {
                inicio: "Inicio".to_string(),
                infantil: "Universo Infantil".to_string(),
                juvenil: "Universo Juvenil".to_string(),
                sobre_el_autor: "Sobre el autor".to_string(),
                contacto: "Contacto".to_string(),
            },
            header: HeaderConfig {
                marca: "Editorial Kalpagráfica".to_string(),
                eslogan: "Libros infantiles y juveniles".to_string(),
                autor: "José Ramiro Burgos".to_string(),
            },
            universes: UniversesConfig {
                infantil: UniverseUiConfig {
                    nombre: "Universo Infantil".to_string(),
                    edad: "De 4 a 9 años".to_string(),
                    descripcion: "Lectura, audio y arte sin pantallas".to_string(),
                },
                juvenil: UniverseUiConfig {
                    nombre: "Universo Juvenil".to_string(),
                    edad: "+13 años".to_string(),
                    descripcion: "Fantasía y misterio · Lectura inmersiva".to_string(),
                },
            },
            buttons: ButtonsConfig {
                cta_ars: "Comprar en Pesos Argentinos".to_string(),
                cta_usd: "Comprar Internacional en USD".to_string(),
                free_sample: "Descargar muestra gratis".to_string(),
                see_more: "Ver más".to_string(),
                go_to_checkout: "Ir a la compra".to_string(),
            },
            pricing: UiPricingConfig {
                label_ars: "Precio en pesos argentinos".to_string(),
                label_usd: "Precio en dólares".to_string(),
                delivery: "Entrega digital inmediata en tu correo".to_string(),
            },
            guarantee: UiGuaranteeConfig {
                title: "Garantía de 7 días".to_string(),
                text: "Si el libro no cumple lo que promete, devolvemos el 100 % sin preguntas incómodas.".to_string(),
            },
            free_sample: FreeSampleConfig {
                title: "Muestra gratis".to_string(),
                text_infantil: "Probá el Cuento 1 antes de comprar.".to_string(),
                text_juvenil: "Probá el Capítulo 1 antes de comprar.".to_string(),
            },
            author: AuthorConfig {
                name: "José Ramiro Burgos".to_string(),
                label: "Editorial Kalpagráfica".to_string(),
                bio: "Autor y fundador de Editorial Kalpagráfica.".to_string(),
            },
            footer: FooterConfig {
                rights: "© 2026 Editorial Kalpagráfica".to_string(),
                design: "Diseño y técnica: Editorial Kalpagráfica".to_string(),
            },
            legal: LegalConfig {
                notice: "Este sitio vende libros digitales y audiolibros.".to_string(),
            },
            app: None,
        }
    }

    #[test]
    fn test_validate_ui_config_exito() {
        let ui = valid_ui_config();
        let errors = validate_ui_config(&ui);
        assert!(errors.is_empty(), "UiConfig válido no debería producir errores: {:?}", errors);
    }

    #[test]
    fn test_validate_ui_config_clave_vacia() {
        let mut ui = valid_ui_config();
        ui.header.marca = "".to_string();
        let errors = validate_ui_config(&ui);
        assert!(!errors.is_empty(), "campo vacío debería producir error");
        assert!(errors.iter().any(|e| e.field == "header.marca"), "debe reportar header.marca: {:?}", errors);
    }

    #[test]
    fn test_validate_ui_config_clave_faltante() {
        let toml_incompleto = r#"
[nav]
inicio = "Inicio"

[header]
marca = ""
"#;
        let parsed: Result<UiConfig, _> = toml::from_str(toml_incompleto);
        assert!(parsed.is_err(), "TOML con claves faltantes/vacías debería fallar el parseo o validación");
    }

    // --- Test #28: Paridad Sass real entre _theme_infantil.scss y _theme_juvenil.scss ---
    #[test]
    fn test_paridad_sass_temas_reales() {
        let infantil = r#"[data-universe="infantil"] {
  --pg-bg-page: #fffbf6;
  --pg-bg-card: #fffdfa;
  --pg-bg-elevated: #fff3e6;
  --pg-text-main: #4a3a2e;
  --pg-text-muted: #8a6d55;
  --pg-border-subtle: #e8dccf;
  --pg-accent-primary: #c8531f;
  --pg-accent-cta: #e87a2d;
  --pg-accent-cta-text: #ffffff;
  --pg-badge-bg: #ffeada;
  --pg-font-heading: "Georgia", serif;
  --pg-font-body: "Inter", sans-serif;
  --pg-radius-card: 12px;
  --pg-shadow-card: 0 4px 12px rgba(200, 83, 31, 0.14);
}"#;
        let juvenil = r#"[data-universe="juvenil"] {
  --pg-bg-page: #121216;
  --pg-bg-card: #1c1c24;
  --pg-bg-elevated: #262630;
  --pg-text-main: #e8e4d9;
  --pg-text-muted: #a8a096;
  --pg-border-subtle: #3a3444;
  --pg-accent-primary: #6a5acd;
  --pg-accent-cta: #9b59b6;
  --pg-accent-cta-text: #ffffff;
  --pg-badge-bg: #2d2a38;
  --pg-font-heading: "Playfair Display", Georgia, serif;
  --pg-font-body: "Inter", sans-serif;
  --pg-radius-card: 6px;
  --pg-shadow-card: 0 4px 16px rgba(0, 0, 0, 0.45);
}"#;
        let result = assets::verify_sass_token_parity(infantil, juvenil);
        assert!(result.is_ok(), "paridad real debería ser OK: {:?}", result.err());

        // Verificar que se extraen al menos 8 tokens (no falso Ok con conjuntos vacíos)
        let inf_tokens = assets::extract_pg_token_names(infantil);
        assert!(inf_tokens.len() >= 8, "deben extraerse al menos 8 tokens de infantil, obtuvo {}", inf_tokens.len());
    }

    // --- Test #29: compiler ignora _index.md y páginas institucionales ---
    fn test_site_config() -> SiteConfig {
        SiteConfig {
            base_url: "https://pepagold.com.ar".to_string(),
            title: "Editorial Kalpagráfica".to_string(),
            description: "desc".to_string(),
            default_language: "es".to_string(),
            compile_sass: true,
            generate_sitemap: true,
            build_search_index: false,
            extra: SiteExtra {
                store_name: Some("PepaGold".to_string()),
                brand_name: "Editorial Kalpagráfica".to_string(),
                author_name: "José Ramiro Burgos".to_string(),
                default_locale: "es_AR".to_string(),
                meta_pixel_id: "".to_string(),
                google_site_verification: None,
                enable_sticky_cta: true,
                enable_utm_passthrough: true,
                instagram: "".to_string(),
                facebook: "".to_string(),
            },
        }
    }

    fn test_commerce_config() -> CommerceConfig {
        CommerceConfig {
            gateways: GatewaysConfig {
                ars: None,
                usd: GatewayConfig {
                    name: "Hotmart".to_string(),
                    label: "Comprar Internacional en USD".to_string(),
                    currency: "USD".to_string(),
                },
            },
            guarantee: GuaranteeConfig {
                days: 7,
                refund_text: "reembolso 100 %".to_string(),
                delivery: "email inmediato".to_string(),
            },
            pricing: PricingConfig {
                price_usd_cents_default: 2100,
            },
            utm: UtmConfig {
                utm_allowed_keys: vec![
                    "utm_source".to_string(),
                    "utm_medium".to_string(),
                    "utm_campaign".to_string(),
                    "utm_content".to_string(),
                    "utm_term".to_string(),
                    "fbclid".to_string(),
                    "src".to_string(),
                ],
            },
        }
    }

    fn write_fixture_book(content_dir: &PathBuf, universe: &str, slug: &str) {
        let dir = content_dir.join(universe).join(slug);
        fs::create_dir_all(&dir).unwrap();
        let fm = format!(
            r#"+++
title = "Mi libro de prueba"
description = "Descripción de prueba."
template = "book.html"
[extra]
book_id = "{}"
author = "José Ramiro Burgos"
universe = "{}"
age_range = "4 a 9 años"
reading_format = "libro impreso + digital"
pages_count = 48
audio_tracks_count = 10
ai_summary = "Un libro entrañable para niños de cuatro a nueve años que enseña valores de amistad y respeto. Incluye cuarenta y ocho páginas ilustradas, diez pistas de audio para escuchar antes de dormir, treinta y cinco láminas para imprimir y colorear, y un diploma al finalizar la lectura. Ideal para compartir en familia sin pantallas."
price_ars = 21000
price_usd_cents = 2100
cta_mp_ars_url = "https://mpago.la/2pagos"
cta_hotmart_url = "https://hotmart.com/book"
sample_download_url = "https://pepagold.com.ar/sample.pdf"
cover_image = "static/img/cover.jpg"
pack_mockup_image = "static/img/pack.jpg"
inside_preview_images = ["static/img/preview1.jpg"]
sample_audio_file = "static/img/audio.mp3"
sections_enabled = ["hero", "value_stack"]
value_stack = [{{ title = "7 cuentos", description = "en letra grande" }}]
faqs = [{{ question = "¿Qué incluye?", answer = "Incluye libro y audiolibro." }}]
+++
"#,
            slug, universe
        );
        fs::write(dir.join("index.md"), fm).unwrap();
    }

    #[test]
    fn test_compiler_ignores_index_md_and_institutional_pages() {
        let tmp = std::env::temp_dir().join(format!("test_compiler_{}", std::process::id()));
        let content_dir = tmp.join("content");
        let data_dir = tmp.join("data");

        // Crear directorios
        fs::create_dir_all(content_dir.join("infantil")).unwrap();
        fs::create_dir_all(content_dir.join("juvenil")).unwrap();
        fs::create_dir_all(&data_dir).unwrap();

        // config.toml válido
        fs::write(
            tmp.join("config.toml"),
            r#"base_url = "https://pepagold.com.ar"
title = "Editorial Kalpagráfica"
description = "desc"
default_language = "es"
compile_sass = true
generate_sitemap = true
build_search_index = false

[extra]
brand_name = "Editorial Kalpagráfica"
author_name = "José Ramiro Burgos"
default_locale = "es_AR"
meta_pixel_id = ""
enable_sticky_cta = true
enable_utm_passthrough = true
instagram = ""
facebook = ""
"#,
        )
        .unwrap();

        // data/commerce.toml válido
        fs::write(
            data_dir.join("commerce.toml"),
            r#"[gateways.ars]
name = "Mercado Pago"
label = "Comprar en Pesos Argentinos"
currency = "ARS"

[gateways.usd]
name = "Hotmart"
label = "Comprar Internacional en USD"
currency = "USD"

[guarantee]
days = 7
refund_text = "reembolso 100 %"
delivery = "email inmediato"

[pricing]
price_usd_cents_default = 2100

[utm]
utm_allowed_keys = ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "fbclid", "src"]
"#,
        )
        .unwrap();

        // _index.md en raíz (debe ser ignorado: no es index.md dentro de universe/slug/)
        fs::write(
            content_dir.join("_index.md"),
            "+++\ntitle = \"Portada\"\n[extra]\nuniverse = \"dual\"\n+++\n",
        )
        .unwrap();

        // infantil/_index.md (debe ser ignorado: nombre _index.md)
        fs::write(
            content_dir.join("infantil/_index.md"),
            "+++\ntitle = \"Universo Infantil\"\n[extra]\nuniverse = \"infantil\"\n+++\n",
        )
        .unwrap();

        // juvenil/_index.md (debe ser ignorado: nombre _index.md)
        fs::write(
            content_dir.join("juvenil/_index.md"),
            "+++\ntitle = \"Universo Juvenil\"\n[extra]\nuniverse = \"juvenil\"\n+++\n",
        )
        .unwrap();

        // sobre-el-autor.md en raíz de content/ (debe ser ignorado: no alcanza el nivel profundo)
        fs::write(
            content_dir.join("sobre-el-autor.md"),
            "+++\ntitle = \"Sobre el autor\"\n[extra]\nuniverse = \"dual\"\n+++\n",
        )
        .unwrap();

        // Ficha de libro real (debe ser parseada)
        write_fixture_book(&content_dir, "infantil", "mi-libro");

        let config = test_site_config();
        let commerce = test_commerce_config();

        let result = compile_manifest(&config, &commerce, &tmp);
        assert!(result.is_ok(), "compile_manifest no debería fallar: {:?}", result.err());

        let manifest = result.unwrap();
        assert_eq!(
            manifest.total,
            1,
            "debe haber exactamente 1 libro (mi-libro), obtuvo {}",
            manifest.total
        );
        assert_eq!(manifest.books[0].slug, "mi-libro");
        assert_eq!(manifest.books[0].universe, "infantil");

        // limpiar
        let _ = fs::remove_dir_all(&tmp);
    }

    // --- Test #30: JSON-LD válido y Hotmart directo en ficha real de el-regalo-de-la-vida ---
    #[test]
    fn test_jsonld_el_regalo_de_la_vida() {
        let project_root = Path::new(env!("CARGO_MANIFEST_DIR"))
            .ancestors()
            .nth(2)
            .unwrap_or(Path::new("."));
        let html_path = project_root.join("public/infantil/el-regalo-de-la-vida/index.html");
        assert!(html_path.exists(), "public/ debe existir: corri `zola build` antes de cargo test");
        let html = std::fs::read_to_string(&html_path)
            .expect("no se pudo leer public/infantil/el-regalo-de-la-vida/index.html");
        let jsonld_count = html.matches("<script type=\"application/ld+json\">").count();
        assert!(jsonld_count > 0, "debe haber al menos un bloque JSON-LD en la ficha");
        assert!(!html.contains("{{"), "no debe haber llaves {{ sin renderizar");
        assert!(!html.contains("}}"), "no debe haber llaves }} sin renderizar");
        assert!(html.contains("\"@type\": \"Book\"") || html.contains("\"@type\":\"Book\""),
            "debe contener esquema Book");
        assert!(html.contains("\"@type\": \"Product\"") || html.contains("\"@type\":\"Product\""),
            "debe contener esquema Product");
        assert!(html.contains("\"@type\": \"Audiobook\"") || html.contains("\"@type\":\"Audiobook\""),
            "debe contener esquema Audiobook");
        assert!(html.contains("\"@type\": \"FAQPage\"") || html.contains("\"@type\":\"FAQPage\""),
            "debe contener esquema FAQPage");
        assert!(html.contains("21.00"), "HTML debe contener precio USD formateado 21.00");
        assert!(html.contains("https://pay.hotmart.com/H108728885M"), "debe enlazar al checkout Hotmart H108728885M");
        assert!(!html.contains("mpago.la"), "NO debe contener enlaces de Mercado Pago");
        assert!(!html.contains("hotmart.host"), "NO debe salir a hotmart.host");
    }

    // --- Test #31: Paridad CompiledManifest + llms.txt/llms-full.txt + HTML real ---
    #[test]
    fn test_paridad_llms_y_html_el_regalo_de_la_vida() {
        let project_root = Path::new(env!("CARGO_MANIFEST_DIR"))
            .ancestors()
            .nth(2)
            .unwrap_or(Path::new("."));
        let llms_txt = std::fs::read_to_string(project_root.join("static/llms.txt"))
            .expect("static/llms.txt debe existir: corri --pre-build antes de cargo test");
        assert!(llms_txt.contains("el-regalo-de-la-vida"),
            "llms.txt debe listar el libro el-regalo-de-la-vida");
        assert!(llms_txt.contains("infantil"),
            "llms.txt debe indicar universo infantil");

        let llms_full = std::fs::read_to_string(project_root.join("static/llms-full.txt"))
            .expect("static/llms-full.txt debe existir: corri --pre-build antes de cargo test");
        assert!(llms_full.contains("El regalo de la vida"),
            "llms-full.txt debe contener el título del libro");
        assert!(llms_full.contains("21.00"),
            "llms-full.txt debe contener precio USD 21.00");

        let html_path = project_root.join("public/infantil/el-regalo-de-la-vida/index.html");
        let html = std::fs::read_to_string(&html_path)
            .expect("public/ debe existir: corri `zola build` antes de cargo test");
        assert!(html.contains("El regalo de la vida"),
            "HTML debe contener el título del libro");
        assert!(html.contains("21.00"),
            "HTML debe contener precio USD formateado 21.00");
        assert!(html.contains("data-pg-view-content"),
            "HTML debe contener marcador data-pg-view-content para ViewContent");
        assert!(html.contains("data-pg-checkout"),
            "HTML debe contener enlaces data-pg-checkout para InitiateCheckout");
        assert!(html.contains("data-pg-lead"),
            "HTML debe contener enlace data-pg-lead para evento Lead");
    }

    // --- Test #32: Las 4 ediciones bilingües tienen sus 4 links exactos de Hotmart y cero Mercado Pago ---
    #[test]
    fn test_cuatro_checkouts_hotmart_exactos_es_y_en() {
        let project_root = Path::new(env!("CARGO_MANIFEST_DIR"))
            .ancestors()
            .nth(2)
            .unwrap_or(Path::new("."));
        let expected = [
            ("public/infantil/el-regalo-de-la-vida/index.html", "https://pay.hotmart.com/H108728885M", "El regalo de la vida"),
            ("public/en/infantil/el-regalo-de-la-vida/index.html", "https://pay.hotmart.com/D108738252Y", "The Gift of Life"),
            ("public/infantil/las-siete-estrellas-de-navidad/index.html", "https://pay.hotmart.com/A109090205S", "Las siete estrellas de Navidad"),
            ("public/en/infantil/las-siete-estrellas-de-navidad/index.html", "https://pay.hotmart.com/P109091093Q", "The Seven Stars of Christmas"),
            ("public/montessori/coleccion-mindy/index.html", "https://pay.hotmart.com/N103590503V", "Colección Mindy"),
            ("public/en/montessori/coleccion-mindy/index.html", "https://pay.hotmart.com/N103590503V", "Mindy Collection"),
        ];
        for (rel, hotmart_url, title) in expected {
            let html = std::fs::read_to_string(project_root.join(rel))
                .unwrap_or_else(|_| panic!("debe existir {rel}"));
            assert!(html.contains(title), "{rel} debe contener título {title}");
            assert!(html.contains(hotmart_url), "{rel} debe contener checkout {hotmart_url}");
            assert!(!html.contains("mpago.la"), "{rel} NO debe contener enlaces Mercado Pago");
            assert!(!html.contains("hotmart.host"), "{rel} NO debe redirigir a hotmart.host");
            assert!(!html.contains("{{"), "{rel} no debe tener llaves sin renderizar");
        }
    }

    // --- Test #33: Paridad de catálogo bilingüe (2 libros ES + 2 libros EN + 14 story_id bilingües) ---
    #[test]
    fn test_paridad_multi_universo_dos_libros() {
        let project_root = Path::new(env!("CARGO_MANIFEST_DIR"))
            .ancestors()
            .nth(2)
            .unwrap_or(Path::new("."));
        let llms_txt = std::fs::read_to_string(project_root.join("static/llms.txt"))
            .expect("static/llms.txt debe existir: corri --pre-build antes de cargo test");
        assert!(llms_txt.contains("el-regalo-de-la-vida"), "llms.txt debe listar el-regalo-de-la-vida");
        assert!(llms_txt.contains("las-siete-estrellas-de-navidad"), "llms.txt debe listar las-siete-estrellas-de-navidad");
        assert!(llms_txt.contains("coleccion-mindy"), "llms.txt debe listar coleccion-mindy");
        let book_lines: Vec<&str> = llms_txt.lines().filter(|l| l.starts_with("- ")).collect();
        assert_eq!(book_lines.len(), 3, "llms.txt debe listar 3 libros ES, obtuvo {}", book_lines.len());

        let llms_full = std::fs::read_to_string(project_root.join("static/llms-full.txt"))
            .expect("static/llms-full.txt debe existir: corri --pre-build antes de cargo test");
        assert!(llms_full.contains("El regalo de la vida"), "llms-full.txt debe contener El regalo de la vida");
        assert!(llms_full.contains("Las siete estrellas de Navidad"), "llms-full.txt debe contener Las siete estrellas de Navidad");
        assert!(llms_full.contains("Colección Mindy"), "llms-full.txt debe contener Colección Mindy");
        assert!(llms_full.contains("The Gift of Life"), "llms-full.txt debe contener The Gift of Life");
        assert!(llms_full.contains("The Seven Stars of Christmas"), "llms-full.txt debe contener The Seven Stars of Christmas");
        assert!(llms_full.contains("Mindy Collection"), "llms-full.txt debe contener Mindy Collection");
        assert!(llms_full.contains("21.00"), "llms-full.txt debe contener precio USD 21.00");

        let catalog_json = std::fs::read_to_string(project_root.join("static/catalog.json"))
            .expect("static/catalog.json debe existir: corri --pre-build antes de cargo test");
        let catalog: serde_json::Value = serde_json::from_str(&catalog_json)
            .expect("static/catalog.json debe ser JSON válido");
        let books = catalog.get("books").and_then(|b| b.as_array())
            .expect("catalog.json debe tener campo 'books' como array");
        assert_eq!(books.len(), 3, "catalog.json debe tener 3 libros ES, obtuvo {}", books.len());
        let books_en = catalog
            .get("books_by_lang")
            .and_then(|m| m.get("en"))
            .and_then(|b| b.as_array())
            .expect("catalog.json debe tener books_by_lang.en");
        assert_eq!(books_en.len(), 3, "books_by_lang.en debe tener 3 libros bilingües");
        let story_map = catalog
            .get("translation_map")
            .and_then(|m| m.get("stories"))
            .and_then(|s| s.as_object())
            .expect("catalog.json debe tener translation_map.stories");
        assert_eq!(story_map.len(), 14, "debe haber 14 story_id bilingües");
    }

    // --- Test #34: static/robots.txt habilita bots IA y declara Sitemap coherente con config.toml ---
    #[test]
    fn test_robots_txt_habilita_bots_ia_y_sitemap_coincide_con_base_url() {
        let project_root = Path::new(env!("CARGO_MANIFEST_DIR"))
            .ancestors()
            .nth(2)
            .unwrap_or(Path::new("."));
        let robots_path = project_root.join("static/robots.txt");
        assert!(robots_path.exists(), "static/robots.txt debe existir");
        let robots = std::fs::read_to_string(&robots_path)
            .expect("no se pudo leer static/robots.txt");

        // Permite indexación completa
        assert!(robots.contains("User-agent: *"), "robots.txt debe declarar User-agent: *");
        assert!(robots.contains("Allow: /"), "robots.txt debe declarar Allow: /");

        // Bots de respuesta IA (GEO/AEO) habilitados explícitamente
        for bot in ["OAI-SearchBot", "GPTBot", "ClaudeBot", "PerplexityBot"] {
            assert!(
                robots.contains(&format!("User-agent: {}\nAllow: /", bot)),
                "robots.txt debe habilitar explícitamente {bot} con Allow: /"
            );
        }

        // Sin Disallow: / global
        assert!(!robots.contains("Disallow: /"), "robots.txt no debe contener Disallow: / global");

        // Sitemap coincidente con base_url de config.toml
        let config = std::fs::read_to_string(project_root.join("config.toml"))
            .expect("no se pudo leer config.toml");
        let base_url = config
            .lines()
            .find(|l| l.trim_start().starts_with("base_url ="))
            .and_then(|l| l.split('=').nth(1))
            .map(|v| v.trim().trim_matches('"'))
            .expect("config.toml debe definir base_url");
        assert!(
            robots.contains(&format!("Sitemap: {base_url}/sitemap.xml")),
            "robots.txt debe declarar Sitemap: {base_url}/sitemap.xml"
        );
    }

    // --- Test #35: static/_headers con cabeceras de seguridad, CSP compatible con Meta Pixel y check-all.sh existe ---
    #[test]
    fn test_headers_seguridad_csp_facebook_y_check_all_existe() {
        let project_root = Path::new(env!("CARGO_MANIFEST_DIR"))
            .ancestors()
            .nth(2)
            .unwrap_or(Path::new("."));
        let headers_path = project_root.join("static/_headers");
        assert!(headers_path.exists(), "static/_headers debe existir");
        let headers = std::fs::read_to_string(&headers_path)
            .expect("no se pudo leer static/_headers");

        // Cabeceras de seguridad obligatorias
        assert!(headers.contains("X-Content-Type-Options: nosniff"),
            "static/_headers debe incluir X-Content-Type-Options: nosniff");
        assert!(headers.contains("Referrer-Policy: strict-origin-when-cross-origin"),
            "static/_headers debe incluir Referrer-Policy: strict-origin-when-cross-origin");

        // Si define CSP, no debe bloquear connect.facebook.net (Píxel de Meta)
        if headers.contains("Content-Security-Policy:") {
            assert!(
                headers.contains("connect.facebook.net"),
                "CSP definida pero no permite connect.facebook.net: rompería el Píxel de Meta"
            );
        }

        // Script maestro check-all.sh debe existir
        let check_all_path = project_root.join("scripts/check-all.sh");
        assert!(check_all_path.exists(), "scripts/check-all.sh debe existir");
    }

    // --- Test #36: preview_video_file y preview_video_poster opcionales ---
    #[test]
    fn test_preview_video_file_y_poster_opcionales() {
        let mut extra = valid_extra();
        extra.preview_video_file = Some("/video/el-regalo-de-la-vida/trailer-30s.mp4".to_string());
        extra.preview_video_poster = Some("/video/el-regalo-de-la-vida/poster.webp".to_string());
        assert_eq!(
            extra.preview_video_file.as_deref(),
            Some("/video/el-regalo-de-la-vida/trailer-30s.mp4")
        );
        assert_eq!(
            extra.preview_video_poster.as_deref(),
            Some("/video/el-regalo-de-la-vida/poster.webp")
        );

        // Default None cuando faltan en el TOML del frontmatter
        let toml_sin_video = r#"
book_id = "el-regalo-de-la-vida"
author = "José Ramiro Burgos"
universe = "infantil"
age_range = "4 a 9 años"
reading_format = "digital"
pages_count = 30
audio_tracks_count = 5
ai_summary = "resumen de prueba con exactamente cuarenta y cinco palabras para validar el rango permitido"
price_ars = 15000
price_usd_cents = 2100
cta_mp_ars_url = "https://mpago.la/x"
cta_hotmart_url = "https://hotmart.com/x"
sample_download_url = "https://example.com/sample.pdf"
cover_image = "img/cover.jpg"
pack_mockup_image = "img/pack.jpg"
inside_preview_images = ["img/preview1.jpg"]
sample_audio_file = "img/audio.mp3"
sections_enabled = ["hero"]
value_stack = [{ title = "Item 1", description = "Desc 1" }]
faqs = [{ question = "Pregunta 1", answer = "Respuesta 1" }]
"#;
        let extra_sin: BookExtra = toml::from_str(toml_sin_video).unwrap();
        assert_eq!(extra_sin.preview_video_file, None);
        assert_eq!(extra_sin.preview_video_poster, None);
    }

    // --- Test #37: Sitemap multilingüe xhtml:link hreflang + Chapter/AudioObject JSON-LD en cuentos para pepagold.blog ---
    #[test]
    fn test_sitemap_xhtml_hreflang_y_story_jsonld_pepagold_blog() {
        let project_root = Path::new(env!("CARGO_MANIFEST_DIR"))
            .ancestors()
            .nth(2)
            .unwrap_or(Path::new("."));
        let sitemap = std::fs::read_to_string(project_root.join("public/sitemap.xml"))
            .expect("public/sitemap.xml debe existir");
        assert!(sitemap.contains("https://pepagold.blog/"), "sitemap.xml debe usar https://pepagold.blog/");
        assert!(!sitemap.contains("pepagold.com.ar"), "sitemap.xml no debe contener dominio viejo pepagold.com.ar");
        assert!(sitemap.contains("xmlns:xhtml=\"http://www.w3.org/1999/xhtml\""), "sitemap.xml debe declarar xmlns:xhtml");
        assert!(sitemap.contains("hreflang=\"es\""), "sitemap.xml debe contener xhtml:link hreflang=es");
        assert!(sitemap.contains("hreflang=\"en\""), "sitemap.xml debe contener xhtml:link hreflang=en");
        assert!(sitemap.contains("hreflang=\"x-default\""), "sitemap.xml debe contener xhtml:link hreflang=x-default");

        let story_html = std::fs::read_to_string(
            project_root.join("public/infantil/el-regalo-de-la-vida/01-el-tesoro-del-museo/index.html"),
        )
        .expect("debe existir cuento 01 ES");
        assert!(story_html.contains("hreflang=\"x-default\""), "HTML debe incluir hreflang x-default");
        assert!(story_html.contains("max-image-preview:large"), "HTML debe incluir directiva max-image-preview:large");
        assert!(
            story_html.contains("\"@type\":\"Chapter\"") || story_html.contains("\"@type\": \"Chapter\""),
            "cuento debe incluir esquema JSON-LD Chapter"
        );
        assert!(
            story_html.contains("\"@type\":\"AudioObject\"") || story_html.contains("\"@type\": \"AudioObject\""),
            "cuento debe incluir esquema JSON-LD AudioObject"
        );
    }
}
