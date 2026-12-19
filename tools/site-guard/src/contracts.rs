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
    pub brand_name: String,
    pub author_name: String,
    pub default_locale: String,
    pub meta_pixel_id: String,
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
    pub ars: GatewayConfig,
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
    pub price_ars: u64,
    pub price_usd_cents: u32,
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
}
