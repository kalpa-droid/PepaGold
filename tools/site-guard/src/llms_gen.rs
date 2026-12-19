//! Generador de archivos de índice para motores generativos (IA).
//! static/llms.txt (mapa conciso) y static/llms-full.txt (catálogo completo).

use crate::compiler::CompiledManifest;
use crate::contracts::SiteConfig;
use std::path::Path;

/// Genera el contenido de static/llms.txt (mapa conciso para IAs).
pub fn generate_llms_txt(config: &SiteConfig, manifest: &CompiledManifest) -> String {
    let mut out = String::new();
    out.push_str(&format!("## {}\n", config.extra.brand_name));
    out.push_str(&format!("Autor: {}\n", config.extra.author_name));
    out.push_str(&format!("Base URL: {}\n", config.base_url));
    out.push_str(&format!("Total de libros: {}\n\n", manifest.total));
    out.push_str("## Libros disponibles\n\n");
    if manifest.books.is_empty() {
        out.push_str("(ningún libro registrado aún)\n");
    }
    for book in &manifest.books {
        out.push_str(&format!(
            "- {} | {} | {} | {} | {}\n",
            book.slug,
            book.universe,
            book.title,
            book.price_ars_formatted,
            book.price_usd_formatted,
        ));
    }
    out
}

/// Genera el contenido de static/llms-full.txt (catálogo completo para IAs).
pub fn generate_llms_full_txt(
    config: &SiteConfig,
    commerce: &crate::contracts::CommerceConfig,
    manifest: &CompiledManifest,
) -> String {
    let mut out = String::new();
    out.push_str(&format!("## {}\n", config.extra.brand_name));
    out.push_str(&format!("Autor: {}\n", config.extra.author_name));
    out.push_str(&format!("Base URL: {}\n", config.base_url));
    out.push_str(&format!("Píxel Meta: {}\n", config.extra.meta_pixel_id));
    out.push_str(&format!("Garantía: {} días\n", commerce.guarantee.days));
    out.push_str(&format!("Entrega: {}\n", commerce.guarantee.delivery));
    out.push_str(&format!("Total de libros: {}\n\n", manifest.total));
    out.push_str("## Catálogo completo\n\n");
    if manifest.books.is_empty() {
        out.push_str("(ningún libro registrado aún)\n");
    }
    for book in &manifest.books {
        out.push_str(&format!(
            "- {}\n  Universo: {}\n  Título: {}\n  Autor: {}\n  Precio ARS: {}\n  Precio USD: {}\n  URL MP: {}\n  URL Hotmart: {}\n  IA Resumen: {}\n  Secciones: {:?}\n\n",
            book.slug,
            book.universe,
            book.title,
            book.author,
            book.price_ars_formatted,
            book.price_usd_formatted,
            book.cta_mp_ars_url,
            book.cta_hotmart_url,
            book.ai_summary,
            book.sections_enabled,
        ));
    }
    out
}

/// Escribe ambos archivos en static/.
pub fn write_llms_files(
    config: &SiteConfig,
    commerce: &crate::contracts::CommerceConfig,
    manifest: &CompiledManifest,
    static_dir: &Path,
) -> Result<(), String> {
    let llms_txt = generate_llms_txt(config, manifest);
    std::fs::write(static_dir.join("llms.txt"), llms_txt)
        .map_err(|e| format!("no se pudo escribir static/llms.txt: {}", e))?;

    let llms_full = generate_llms_full_txt(config, commerce, manifest);
    std::fs::write(static_dir.join("llms-full.txt"), llms_full)
        .map_err(|e| format!("no se pudo escribir static/llms-full.txt: {}", e))?;

    Ok(())
}

// ---------------------------------------------------------------------------
// Tests unitarios de llms_gen (incluidos en este módulo para cohesión)
// ---------------------------------------------------------------------------

#[cfg(test)]
mod tests {
    use super::*;
    use crate::contracts::{
        CommerceConfig, GatewayConfig, GatewaysConfig, GuaranteeConfig, PricingConfig, UtmConfig,
    };

    fn test_config() -> SiteConfig {
        SiteConfig {
            base_url: "https://pepagold.com.ar".to_string(),
            title: "Editorial Kalpagráfica".to_string(),
            description: "desc".to_string(),
            default_language: "es".to_string(),
            compile_sass: true,
            generate_sitemap: true,
            build_search_index: false,
            extra: crate::contracts::SiteExtra {
                brand_name: "Editorial Kalpagráfica".to_string(),
                author_name: "José Ramiro Burgos".to_string(),
                default_locale: "es_AR".to_string(),
                meta_pixel_id: "123456789".to_string(),
                enable_sticky_cta: true,
                enable_utm_passthrough: true,
                instagram: "kalpagrafica".to_string(),
                facebook: "kalpagrafica".to_string(),
            },
        }
    }

    fn test_commerce() -> CommerceConfig {
        CommerceConfig {
            gateways: GatewaysConfig {
                ars: GatewayConfig {
                    name: "Mercado Pago".to_string(),
                    label: "Comprar en Pesos Argentinos".to_string(),
                    currency: "ARS".to_string(),
                },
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

    fn empty_manifest() -> CompiledManifest {
        CompiledManifest {
            books: Vec::new(),
            total: 0,
            catalog: serde_json::json!({}),
        }
    }

    #[test]
    fn test_generate_llms_txt_empty() {
        let config = test_config();
        let commerce = test_commerce();
        let manifest = empty_manifest();
        let txt = generate_llms_txt(&config, &manifest);
        assert!(txt.contains("Editorial Kalpagráfica"));
        assert!(txt.contains("ningún libro registrado aún"));
        let _ = commerce;
    }

    #[test]
    fn test_generate_llms_full_txt_empty() {
        let config = test_config();
        let commerce = test_commerce();
        let manifest = empty_manifest();
        let txt = generate_llms_full_txt(&config, &commerce, &manifest);
        assert!(txt.contains("Editorial Kalpagráfica"));
        assert!(txt.contains("ningún libro registrado aún"));
        assert!(txt.contains("7 días"));
    }
}
