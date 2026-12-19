//! Compilador determinista del manifiesto editorial.
//! Sin reloj dinámico (generated_at ausente) para que el JSON sea 100 % determinista.
//! JSON-LD tipado con serde_json: cero concatenación manual de strings.

use crate::assets::format_price_ars;
use crate::assets::format_price_usd;
use crate::contracts::{
    BookFrontmatter, CommerceConfig, SiteConfig, ValidationError,
};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::fs;
use std::path::Path;

// ---------------------------------------------------------------------------
// Estructuras del manifiesto compilado
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CompiledBook {
    pub slug: String,
    pub book_id: String,
    pub universe: String,
    pub title: String,
    pub author: String,
    pub age_range: String,
    pub reading_format: String,
    pub audio_tracks_count: u32,
    pub tropes: Option<Vec<String>>,
    pub price_ars: u64,
    pub price_usd_cents: u32,
    pub price_ars_formatted: String,
    pub price_usd_formatted: String,
    pub cta_mp_ars_url: String,
    pub cta_hotmart_url: String,
    pub ai_summary: String,
    pub sections_enabled: Vec<String>,
    pub cover_image: String,
    pub json_ld: Value,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CompiledManifest {
    pub books: Vec<CompiledBook>,
    pub total: usize,
    pub catalog: Value,
}

// ---------------------------------------------------------------------------
// JSON-LD tipado (sin concatenación manual)
// ---------------------------------------------------------------------------

fn jsonld_organization(config: &SiteConfig) -> Value {
    let mut same_as: Vec<Value> = Vec::new();
    if !config.extra.instagram.is_empty() {
        same_as.push(json!(format!(
            "https://instagram.com/{}",
            config.extra.instagram
        )));
    }
    if !config.extra.facebook.is_empty() {
        same_as.push(json!(format!(
            "https://facebook.com/{}",
            config.extra.facebook
        )));
    }
    json!({
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": config.extra.brand_name,
        "url": config.base_url,
        "logo": null,
        "sameAs": same_as,
    })
}

fn jsonld_person(config: &SiteConfig) -> Value {
    json!({
        "@context": "https://schema.org",
        "@type": "Person",
        "name": config.extra.author_name,
        "url": config.base_url,
    })
}

fn jsonld_website(config: &SiteConfig) -> Value {
    json!({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": config.extra.brand_name,
        "url": config.base_url,
        "inLanguage": config.extra.default_locale,
    })
}

fn jsonld_book(book: &CompiledBook) -> Value {
    json!({
        "@context": "https://schema.org",
        "@type": "Book",
        "name": book.title,
        "author": {
            "@type": "Person",
            "name": book.author,
        },
        "isbn": null,
        "bookFormat": null,
        "numberOfPages": null,
        "inLanguage": "es-AR",
    })
}

fn jsonld_product_offer(
    book: &CompiledBook,
    commerce: &CommerceConfig,
) -> Value {
    let ars_offer = json!({
        "@type": "Offer",
        "price": book.price_ars_formatted,
        "priceCurrency": "ARS",
        "availability": "https://schema.org/InStock",
        "url": book.cta_mp_ars_url,
        "seller": {
            "@type": "Organization",
            "name": commerce.gateways.ars.name,
        },
    });

    let usd_offer = json!({
        "@type": "Offer",
        "price": book.price_usd_formatted,
        "priceCurrency": "USD",
        "availability": "https://schema.org/InStock",
        "url": book.cta_hotmart_url,
        "seller": {
            "@type": "Organization",
            "name": commerce.gateways.usd.name,
        },
    });

    json!({
        "@context": "https://schema.org",
        "@type": "Product",
        "name": book.title,
        "brand": {
            "@type": "Brand",
            "name": book.author,
        },
        "offers": [ars_offer, usd_offer],
    })
}

fn jsonld_breadcrumb(universe: &str, slug: &str) -> Value {
    json!({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": 1,
                "name": "Inicio",
                "item": null,
            },
            {
                "@type": "ListItem",
                "position": 2,
                "name": universe,
                "item": null,
            },
            {
                "@type": "ListItem",
                "position": 3,
                "name": slug,
                "item": null,
            },
        ],
    })
}

fn jsonld_audiobook(book: &CompiledBook) -> Value {
    json!({
        "@context": "https://schema.org",
        "@type": "Audiobook",
        "name": book.title,
        "author": {
            "@type": "Person",
            "name": book.author,
        },
    })
}

fn jsonld_faqpage(faqs: &[crate::contracts::FaqItem]) -> Value {
    let main_entity: Vec<Value> = faqs
        .iter()
        .enumerate()
        .map(|(i, faq)| {
            json!({
                "@type": "Question",
                "name": faq.question,
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": faq.answer,
                },
            })
        })
        .collect();

    json!({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": main_entity,
    })
}

// ---------------------------------------------------------------------------
// Validación de frontmatter Zola
// ---------------------------------------------------------------------------

fn validate_frontmatter(fm: &BookFrontmatter) -> Vec<ValidationError> {
    let mut errors: Vec<ValidationError> = Vec::new();

    if fm.title.trim().is_empty() {
        errors.push(ValidationError::new("title", "no puede estar vacío"));
    }

    if fm.extra.book_id.trim().is_empty() {
        errors.push(ValidationError::new("extra.book_id", "no puede estar vacío"));
    }

    if fm.extra.author.trim().is_empty() {
        errors.push(ValidationError::new("extra.author", "no puede estar vacío"));
    }

    if fm.extra.universe != "infantil" && fm.extra.universe != "juvenil" {
        errors.push(ValidationError::new(
            "extra.universe",
            "debe ser 'infantil' o 'juvenil'",
        ));
    }

    if fm.extra.age_range.trim().is_empty() {
        errors.push(ValidationError::new("extra.age_range", "no puede estar vacío"));
    }

    if fm.extra.reading_format.trim().is_empty() {
        errors.push(ValidationError::new(
            "extra.reading_format",
            "no puede estar vacío",
        ));
    }

    if fm.extra.pages_count == 0 {
        errors.push(ValidationError::new(
            "extra.pages_count",
            "debe ser mayor a 0",
        ));
    }

    if fm.extra.audio_tracks_count > 0 && fm.extra.sample_audio_file.is_none() {
        errors.push(ValidationError::new(
            "extra.audio_tracks_count",
            "debe tener sample_audio_file cuando audio_tracks_count > 0",
        ));
    }

    let ai_summary_words = fm.extra.ai_summary.split_whitespace().count();
    if ai_summary_words < 45 || ai_summary_words > 65 {
        errors.push(ValidationError::new(
            "extra.ai_summary",
            &format!(
                "debe tener entre 45 y 65 palabras (actual: {})",
                ai_summary_words
            ),
        ));
    }

    if fm.extra.price_ars == 0 {
        errors.push(ValidationError::new(
            "extra.price_ars",
            "debe ser mayor a 0",
        ));
    }

    if fm.extra.price_usd_cents == 0 {
        errors.push(ValidationError::new(
            "extra.price_usd_cents",
            "debe ser mayor a 0",
        ));
    }

    if !fm.extra.cta_mp_ars_url.starts_with("https://") {
        errors.push(ValidationError::new(
            "extra.cta_mp_ars_url",
            "debe comenzar con https://",
        ));
    }

    if !fm.extra.cta_hotmart_url.starts_with("https://") {
        errors.push(ValidationError::new(
            "extra.cta_hotmart_url",
            "debe comenzar con https://",
        ));
    }

    errors
}

// ---------------------------------------------------------------------------
// Lectura de un frontmatter Zola desde un archivo markdown
// ---------------------------------------------------------------------------

fn read_frontmatter(path: &Path) -> Result<BookFrontmatter, String> {
    let content = fs::read_to_string(path)
        .map_err(|e| format!("no se pudo leer {}: {}", path.display(), e))?;

    if !content.starts_with("+++\n") {
        return Err(format!(
            "el archivo {} no tiene frontmatter Zola (+++)",
            path.display()
        ));
    }

    let rest = &content["+++\n".len()..];
    let end_marker = rest
        .find("\n+++\n")
        .ok_or_else(|| format!("frontmatter sin cierre +++ en {}", path.display()))?;

    let toml_str = &rest[..end_marker];
    let fm: BookFrontmatter = toml::from_str(toml_str)
        .map_err(|e| format!("error parseando frontmatter de {}: {}", path.display(), e))?;

    Ok(fm)
}

// ---------------------------------------------------------------------------
// Compilación del manifiesto
// ---------------------------------------------------------------------------

pub fn compile_manifest(
    config: &SiteConfig,
    commerce: &CommerceConfig,
    project_root: &Path,
) -> Result<CompiledManifest, Vec<ValidationError>> {
    let mut errors: Vec<ValidationError> = Vec::new();
    let mut compiled_books: Vec<CompiledBook> = Vec::new();

    let content_dir = project_root.join("content");

    if content_dir.exists() {
        let read_content = |dir: &Path| -> Vec<_> {
            fs::read_dir(dir)
                .map(|rd| rd.filter_map(|e| e.ok()).collect())
                .unwrap_or_default()
        };

        for entry in read_content(&content_dir) {
            let path = entry.path();
            if !path.is_dir() {
                continue;
            }

            for sub in read_content(&path) {
                let sub_path = sub.path();
                if !sub_path.is_dir() {
                    continue;
                }

                for deep in read_content(&sub_path) {
                    let deep_path = deep.path();
                    if !deep_path.is_file() {
                        continue;
                    }
                    if deep_path.extension().map_or(false, |e| e == "md") {
                        // Solo fichas de libros reales: content/<universo>/<slug>/index.md
                        // Ignora explícitamente _index.md y páginas institucionales.
                        let file_name = deep_path
                            .file_name()
                            .and_then(|n| n.to_str())
                            .unwrap_or("");
                        if file_name != "index.md" {
                            continue;
                        }
                        match read_frontmatter(&deep_path) {
                            Ok(fm) => {
                                let fm_errors = validate_frontmatter(&fm);
                                if !fm_errors.is_empty() {
                                    errors.extend(fm_errors);
                                    continue;
                                }

                                let slug = deep_path
                                    .parent()
                                    .and_then(|p| p.file_name())
                                    .and_then(|s| s.to_str())
                                    .unwrap_or("")
                                    .to_string();

                                let json_ld = assemble_jsonld(
                                    &fm,
                                    &slug,
                                    config,
                                    commerce,
                                );

                                compiled_books.push(CompiledBook {
                                    slug,
                                    book_id: fm.extra.book_id.clone(),
                                    universe: fm.extra.universe.clone(),
                                    title: fm.title.clone(),
                                    author: fm.extra.author.clone(),
                                    age_range: fm.extra.age_range.clone(),
                                    reading_format: fm.extra.reading_format.clone(),
                                    audio_tracks_count: fm.extra.audio_tracks_count,
                                    tropes: fm.extra.tropes.clone(),
                                    price_ars: fm.extra.price_ars,
                                    price_usd_cents: fm.extra.price_usd_cents,
                                    price_ars_formatted: format_price_ars(fm.extra.price_ars),
                                    price_usd_formatted: format_price_usd(fm.extra.price_usd_cents),
                                    cta_mp_ars_url: fm.extra.cta_mp_ars_url.clone(),
                                    cta_hotmart_url: fm.extra.cta_hotmart_url.clone(),
                                    ai_summary: fm.extra.ai_summary.clone(),
                                    sections_enabled: fm.extra.sections_enabled.clone(),
                                    cover_image: fm.extra.cover_image.clone(),
                                    json_ld,
                                });
                            }
                            Err(e) => {
                                errors.push(ValidationError::new(
                                    "content",
                                    &format!("{}: {}", deep_path.display(), e),
                                ));
                            }
                        }
                    }
                }
            }
        }
    }

    compiled_books.sort_by(|a, b| a.slug.cmp(&b.slug));

    let total = compiled_books.len();

    // JSON-LD global
    let global_json_ld = json!({
        "Organization": jsonld_organization(config),
        "Person": jsonld_person(config),
        "WebSite": jsonld_website(config),
    });

    let catalog = json!({
        "brand": config.extra.brand_name,
        "author": config.extra.author_name,
        "base_url": config.base_url,
        "total_books": total,
        "books": compiled_books.iter().map(|b| {
            json!({
                "slug": b.slug,
                "book_id": &b.book_id,
                "universe": b.universe,
                "title": b.title,
                "author": b.author,
                "price_ars": b.price_ars_formatted,
                "price_usd": b.price_usd_formatted,
                "price_ars_formatted": b.price_ars_formatted,
                "price_usd_formatted": b.price_usd_formatted,
                "cta_mp_ars_url": b.cta_mp_ars_url.clone(),
                "cta_hotmart_url": b.cta_hotmart_url.clone(),
                "age_range": b.age_range,
                "reading_format": b.reading_format,
                "audio_tracks_count": b.audio_tracks_count,
                "tropes": b.tropes,
                "cover_image": b.cover_image,
                "json_ld": b.json_ld,
            })
        }).collect::<Vec<_>>(),
        "json_ld_global": global_json_ld,
    });

    if !errors.is_empty() {
        return Err(errors);
    }

    Ok(CompiledManifest {
        books: compiled_books,
        total,
        catalog,
    })
}

fn assemble_jsonld(
    fm: &BookFrontmatter,
    slug: &str,
    config: &SiteConfig,
    commerce: &CommerceConfig,
) -> Value {
    let book = CompiledBook {
        slug: slug.to_string(),
        book_id: fm.extra.book_id.clone(),
        universe: fm.extra.universe.clone(),
        title: fm.title.clone(),
        author: fm.extra.author.clone(),
        age_range: fm.extra.age_range.clone(),
        reading_format: fm.extra.reading_format.clone(),
        audio_tracks_count: fm.extra.audio_tracks_count,
        tropes: fm.extra.tropes.clone(),
        price_ars: fm.extra.price_ars,
        price_usd_cents: fm.extra.price_usd_cents,
        price_ars_formatted: format_price_ars(fm.extra.price_ars),
        price_usd_formatted: format_price_usd(fm.extra.price_usd_cents),
        cta_mp_ars_url: fm.extra.cta_mp_ars_url.clone(),
        cta_hotmart_url: fm.extra.cta_hotmart_url.clone(),
        ai_summary: fm.extra.ai_summary.clone(),
        sections_enabled: fm.extra.sections_enabled.clone(),
        cover_image: fm.extra.cover_image.clone(),
        json_ld: Value::Null, // placeholder, no usado aquí
    };

    let mut parts: Vec<Value> = Vec::new();

    parts.push(jsonld_book(&book));

    parts.push(jsonld_product_offer(&book, commerce));

    let universe_label = if fm.extra.universe == "infantil" {
        "Universo Infantil"
    } else {
        "Universo Juvenil"
    };
    parts.push(jsonld_breadcrumb(universe_label, slug));

    if fm.extra.audio_tracks_count > 0 {
        parts.push(jsonld_audiobook(&book));
    }

    if !fm.extra.faqs.is_empty() {
        parts.push(jsonld_faqpage(&fm.extra.faqs));
    }

    json!(parts)
}

// ---------------------------------------------------------------------------
// Escritura de archivos de salida
// ---------------------------------------------------------------------------

pub fn write_outputs(
    manifest: &CompiledManifest,
    config: &SiteConfig,
    commerce: &CommerceConfig,
    project_root: &Path,
) -> Result<(), String> {
    let static_dir = project_root.join("static");
    let data_dir = project_root.join("data");

    // Crear directorios si no existen
    fs::create_dir_all(&static_dir)
        .map_err(|e| format!("no se pudo crear static/: {}", e))?;
    fs::create_dir_all(&data_dir)
        .map_err(|e| format!("no se pudo crear data/: {}", e))?;

    // data/_generated_catalog.json (determinista, sin timestamp)
    let catalog_json = serde_json::to_string_pretty(&manifest.catalog)
        .map_err(|e| format!("error serializando catalog: {}", e))?;
    fs::write(data_dir.join("_generated_catalog.json"), catalog_json)
        .map_err(|e| format!("no se pudo escribir data/_generated_catalog.json: {}", e))?;

    // static/catalog.json
    let catalog_static_json = serde_json::to_string_pretty(&manifest.catalog)
        .map_err(|e| format!("error serializando catalog static: {}", e))?;
    fs::write(static_dir.join("catalog.json"), catalog_static_json)
        .map_err(|e| format!("no se pudo escribir static/catalog.json: {}", e))?;

    // static/llms.txt
    let mut llms_txt = String::new();
    llms_txt.push_str(&format!("## {}\n", config.extra.brand_name));
    llms_txt.push_str(&format!("Autor: {}\n", config.extra.author_name));
    llms_txt.push_str(&format!("Base URL: {}\n", config.base_url));
    llms_txt.push_str(&format!("Total de libros: {}\n\n", manifest.total));
    llms_txt.push_str("## Libros disponibles\n\n");
    if manifest.books.is_empty() {
        llms_txt.push_str("(ningún libro registrado aún)\n");
    }
    for book in &manifest.books {
        llms_txt.push_str(&format!(
            "- {} | {} | {} | {} | {}\n",
            book.slug,
            book.universe,
            book.title,
            book.price_ars_formatted,
            book.price_usd_formatted,
        ));
    }
    fs::write(static_dir.join("llms.txt"), llms_txt)
        .map_err(|e| format!("no se pudo escribir static/llms.txt: {}", e))?;

    // static/llms-full.txt
    let mut llms_full = String::new();
    llms_full.push_str(&format!("## {}\n", config.extra.brand_name));
    llms_full.push_str(&format!("Autor: {}\n", config.extra.author_name));
    llms_full.push_str(&format!("Base URL: {}\n", config.base_url));
    llms_full.push_str(&format!("Píxel Meta: {}\n", config.extra.meta_pixel_id));
    llms_full.push_str(&format!("Garantía: {} días\n", commerce.guarantee.days));
    llms_full.push_str(&format!("Entrega: {}\n", commerce.guarantee.delivery));
    llms_full.push_str(&format!("Total de libros: {}\n\n", manifest.total));
    llms_full.push_str("## Catálogo completo\n\n");
    if manifest.books.is_empty() {
        llms_full.push_str("(ningún libro registrado aún)\n");
    }
    for book in &manifest.books {
        llms_full.push_str(&format!(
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
    fs::write(static_dir.join("llms-full.txt"), llms_full)
        .map_err(|e| format!("no se pudo escribir static/llms-full.txt: {}", e))?;

    Ok(())
}
