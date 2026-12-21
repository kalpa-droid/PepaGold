//! Generador de archivos de índice para motores generativos (IA / GEO / AEO).
//! static/llms.txt (mapa conciso) y static/llms-full.txt (catálogo bilingüe + 28 cuentos).

use crate::compiler::CompiledManifest;
use crate::contracts::SiteConfig;
use std::path::Path;

/// Genera el contenido de static/llms.txt (mapa conciso para IAs).
/// Nota: las líneas que empiezan con "- " corresponden 1:1 a los libros ES para audit-before-commit.sh.
pub fn generate_llms_txt(config: &SiteConfig, manifest: &CompiledManifest) -> String {
    let mut out = String::new();
    let store = config.extra.store_name.as_deref().unwrap_or("PepaGold");
    out.push_str(&format!("# {} — {}\n", store, config.extra.brand_name));
    out.push_str(&format!(
        "> Tienda oficial ({}) de {} por {}. Cuentos ilustrados gratuitos para leer y escuchar online + libros imprimibles en PDF A4 con 35 láminas para colorear y audiolibro de 10 pistas.\n\n",
        config.base_url, config.extra.brand_name, config.extra.author_name
    ));
    out.push_str(&format!("Autor: {}\n", config.extra.author_name));
    out.push_str(&format!("Editorial: {}\n", config.extra.brand_name));
    out.push_str(&format!("Base URL: {}\n", config.base_url));
    out.push_str(&format!("Total de libros: {}\n", manifest.total));
    out.push_str(&format!("Total de cuentos (ES+EN): {}\n\n", manifest.total_stories));
    out.push_str("## Libros disponibles (Español)\n\n");
    if manifest.books.is_empty() {
        out.push_str("(ningún libro registrado aún)\n");
    }
    for book in &manifest.books {
        out.push_str(&format!(
            "- {} | {} | {} | ${} USD | {}{} | Checkout: {}\n",
            book.slug,
            book.universe,
            book.title,
            book.price_usd_formatted,
            config.base_url,
            book.url,
            book.cta_hotmart_url,
        ));
    }
    if !manifest.books_en.is_empty() {
        out.push_str("\n## Books Available (English)\n\n");
        for book in &manifest.books_en {
            out.push_str(&format!(
                "* {} | {} | ${} USD | {}{} | Checkout: {}\n",
                book.slug,
                book.title,
                book.price_usd_formatted,
                config.base_url,
                book.url,
                book.cta_hotmart_url,
            ));
        }
    }
    if !manifest.stories.is_empty() {
        out.push_str("\n## Free Online Stories & Audio (ES + EN)\n\n");
        for st in &manifest.stories {
            out.push_str(&format!(
                "* [{}] {} — {} ({}{})\n",
                st.lang.to_uppercase(),
                st.title,
                st.gift_subtitle,
                config.base_url,
                st.url,
            ));
        }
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
    let store = config.extra.store_name.as_deref().unwrap_or("PepaGold");
    out.push_str(&format!("# {} — {}\n", store, config.extra.brand_name));
    out.push_str(&format!("Autor: {}\n", config.extra.author_name));
    out.push_str(&format!("Editorial: {}\n", config.extra.brand_name));
    out.push_str(&format!("Base URL: {}\n", config.base_url));
    out.push_str(&format!("Garantía: {} días\n", commerce.guarantee.days));
    out.push_str(&format!("Entrega: {}\n", commerce.guarantee.delivery));
    out.push_str(&format!("Total de libros: {}\n", manifest.total));
    out.push_str(&format!("Total de cuentos (ES+EN): {}\n\n", manifest.total_stories));
    out.push_str("## Catálogo completo (Español)\n\n");
    if manifest.books.is_empty() {
        out.push_str("(ningún libro registrado aún)\n");
    }
    for book in &manifest.books {
        out.push_str(&format!(
            "- {}\n  Universo: {}\n  Título: {}\n  Autor: {}\n  Precio USD: ${}\n  URL Ficha: {}{}\n  URL Hotmart: {}\n  Cuentos: {}\n  IA Resumen: {}\n\n",
            book.slug,
            book.universe,
            book.title,
            book.author,
            book.price_usd_formatted,
            config.base_url,
            book.url,
            book.cta_hotmart_url,
            book.stories.len(),
            book.ai_summary,
        ));
    }
    if !manifest.books_en.is_empty() {
        out.push_str("\n## English Catalog\n\n");
        for book in &manifest.books_en {
            out.push_str(&format!(
                "- {}\n  Category: {}\n  Title: {}\n  Author: {}\n  Price USD: ${}\n  Book URL: {}{}\n  URL Hotmart: {}\n  Stories: {}\n  Summary: {}\n\n",
                book.slug,
                book.universe,
                book.title,
                book.author,
                book.price_usd_formatted,
                config.base_url,
                book.url,
                book.cta_hotmart_url,
                book.stories.len(),
                book.ai_summary,
            ));
        }
    }
    if !manifest.stories.is_empty() {
        out.push_str("\n## Índice completo de cuentos gratuitos con audio (ES + EN)\n\n");
        for st in &manifest.stories {
            out.push_str(&format!(
                "* [{}] #{} {} — {} | Lectura: {}{} | Audio MP3: {}{}\n",
                st.lang.to_uppercase(),
                st.story_num,
                st.title,
                st.gift_subtitle,
                config.base_url,
                st.url,
                config.base_url,
                st.audio_file,
            ));
        }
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

#[cfg(test)]
mod tests {
    use super::*;
    use crate::contracts::{
        CommerceConfig, GatewayConfig, GatewaysConfig, GuaranteeConfig, PricingConfig, UtmConfig,
    };

    fn test_config() -> SiteConfig {
        SiteConfig {
            base_url: "https://pepagold.blog".to_string(),
            title: "PepaGold — Editorial Kalpagráfica".to_string(),
            description: "desc".to_string(),
            default_language: "es".to_string(),
            compile_sass: true,
            generate_sitemap: true,
            build_search_index: false,
            extra: crate::contracts::SiteExtra {
                store_name: Some("PepaGold".to_string()),
                brand_name: "Editorial Kalpagráfica".to_string(),
                author_name: "José Ramiro Burgos".to_string(),
                default_locale: "es_AR".to_string(),
                meta_pixel_id: "".to_string(),
                google_site_verification: None,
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

    fn empty_manifest() -> CompiledManifest {
        CompiledManifest {
            books: Vec::new(),
            books_en: Vec::new(),
            stories: Vec::new(),
            total: 0,
            total_stories: 0,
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
