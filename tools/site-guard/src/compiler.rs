//! Compilador determinista del manifiesto editorial bilingüe (Categorías -> Libros -> Cuentos).
//! Sin reloj dinámico (generated_at ausente) y con BTreeMap para salida 100 % determinista.
//! JSON-LD tipado con serde_json: cero concatenación manual de strings.

use crate::assets::format_price_ars;
use crate::assets::format_price_usd;
use crate::contracts::{
    BookFrontmatter, CommerceConfig, FaqItem, SiteConfig, StoryFrontmatter, ValidationError,
};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::fs;
use std::path::Path;

// ---------------------------------------------------------------------------
// Estructuras del manifiesto compilado
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CompiledStory {
    pub story_id: String,
    pub book_id: String,
    pub universe: String,
    pub lang: String,
    pub locale: String,
    pub story_num: u32,
    pub slug: String,
    pub url: String,
    pub title: String,
    pub gift_subtitle: String,
    pub value_pill: String,
    pub value_desc: String,
    pub audio_file: String,
    pub cover_image: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CompiledBook {
    pub slug: String,
    pub book_id: String,
    pub universe: String,
    pub lang: String,
    pub locale: String,
    pub url: String,
    pub title: String,
    pub subtitle: Option<String>,
    pub author: String,
    pub publisher: Option<String>,
    pub publisher_logo: Option<String>,
    pub interactive_url: Option<String>,
    pub interactive_label: Option<String>,
    pub collection_tag: Option<String>,
    pub age_range: String,
    pub reading_format: String,
    pub pages_count: u32,
    pub audio_tracks_count: u32,
    pub tropes: Option<Vec<String>>,
    pub price_ars: u64,
    pub price_usd_cents: u32,
    pub price_ars_formatted: String,
    pub price_usd_formatted: String,
    pub cta_mp_ars_url: String,
    pub cta_hotmart_url: String,
    pub sample_download_url: String,
    pub ai_summary: String,
    pub sections_enabled: Vec<String>,
    pub cover_image: String,
    pub weight: u32,
    pub json_ld: Value,
    pub stories: Vec<CompiledStory>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CompiledManifest {
    pub books: Vec<CompiledBook>,
    pub books_en: Vec<CompiledBook>,
    pub stories: Vec<CompiledStory>,
    pub total: usize,
    pub total_stories: usize,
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
    let store = config.extra.store_name.as_deref().unwrap_or("PepaGold");
    json!({
        "@context": "https://schema.org",
        "@type": "OnlineStore",
        "name": format!("{store} Ebooks"),
        "alternateName": store,
        "url": config.base_url,
        "logo": format!("{}/icons/icon-512.png", config.base_url),
        "sameAs": same_as,
    })
}

fn jsonld_person(config: &SiteConfig) -> Value {
    json!({
        "@context": "https://schema.org",
        "@type": "Person",
        "name": config.extra.author_name,
        "url": format!("{}/sobre-el-autor/", config.base_url),
    })
}

fn jsonld_website(config: &SiteConfig) -> Value {
    let store = config.extra.store_name.as_deref().unwrap_or("PepaGold");
    json!({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": format!("{store} Ebooks"),
        "url": config.base_url,
        "inLanguage": ["es", "en"],
    })
}

fn jsonld_book(
    fm: &BookFrontmatter,
    base_url: &str,
    book_url_rel: &str,
    default_publisher: &str,
    locale: &str,
) -> Value {
    let publisher_name = fm.extra.publisher.as_deref().unwrap_or(default_publisher);
    let (min_age, max_age) = match fm.extra.universe.as_str() {
        "montessori" => (3, 7),
        "juvenil" => (13, 18),
        _ => (4, 9),
    };
    json!({
        "@context": "https://schema.org",
        "@type": "Book",
        "name": fm.title,
        "url": format!("{}{}", base_url, book_url_rel),
        "image": if fm.extra.pack_mockup_image.starts_with("https://") {
            fm.extra.pack_mockup_image.clone()
        } else {
            format!("{}{}", base_url, fm.extra.pack_mockup_image)
        },
        "description": fm.extra.ai_summary,
        "author": {
            "@type": "Person",
            "name": fm.extra.author,
        },
        "publisher": {
            "@type": "Organization",
            "name": publisher_name,
        },
        "bookFormat": "https://schema.org/EBook",
        "numberOfPages": fm.extra.pages_count,
        "inLanguage": locale,
        "audience": {
            "@type": "PeopleAudience",
            "suggestedMinAge": min_age,
            "suggestedMaxAge": max_age,
        },
    })
}

fn jsonld_product_offer(
    fm: &BookFrontmatter,
    base_url: &str,
    price_ars_formatted: &str,
    price_usd_formatted: &str,
    commerce: &CommerceConfig,
) -> Value {
    let mut offers: Vec<Value> = Vec::new();
    if !fm.extra.cta_mp_ars_url.is_empty() {
        if let Some(ars_gw) = &commerce.gateways.ars {
            offers.push(json!({
                "@type": "Offer",
                "price": price_ars_formatted,
                "priceCurrency": "ARS",
                "availability": "https://schema.org/InStock",
                "url": fm.extra.cta_mp_ars_url,
                "seller": {
                    "@type": "Organization",
                    "name": ars_gw.name,
                },
            }));
        }
    }

    offers.push(json!({
        "@type": "Offer",
        "price": price_usd_formatted,
        "priceCurrency": "USD",
        "availability": "https://schema.org/InStock",
        "url": fm.extra.cta_hotmart_url,
        "seller": {
            "@type": "Organization",
            "name": commerce.gateways.usd.name,
        },
    }));

    json!({
        "@context": "https://schema.org",
        "@type": "Product",
        "name": fm.title,
        "sku": fm.extra.book_id,
        "image": if fm.extra.pack_mockup_image.starts_with("https://") {
            fm.extra.pack_mockup_image.clone()
        } else {
            format!("{}{}", base_url, fm.extra.pack_mockup_image)
        },
        "description": fm.extra.ai_summary,
        "brand": {
            "@type": "Brand",
            "name": fm.extra.publisher.as_deref().unwrap_or("Editorial Kalpagráfica"),
        },
        "offers": offers,
    })
}

fn jsonld_breadcrumb(
    base_url: &str,
    universe: &str,
    universe_label: &str,
    book_title: &str,
    book_url_rel: &str,
    lang: &str,
) -> Value {
    let (home, home_url, cat_url) = if lang == "en" {
        ("Home", format!("{}/en/", base_url), format!("{}/en/{}/", base_url, universe))
    } else {
        ("Inicio", format!("{}/", base_url), format!("{}/{}/", base_url, universe))
    };
    json!({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            { "@type": "ListItem", "position": 1, "name": home, "item": home_url },
            { "@type": "ListItem", "position": 2, "name": universe_label, "item": cat_url },
            { "@type": "ListItem", "position": 3, "name": book_title, "item": format!("{}{}", base_url, book_url_rel) },
        ],
    })
}

fn jsonld_audiobook(title: &str, author: &str, locale: &str) -> Value {
    json!({
        "@context": "https://schema.org",
        "@type": "Audiobook",
        "name": title,
        "author": {
            "@type": "Person",
            "name": author,
        },
        "inLanguage": locale,
    })
}

fn jsonld_faqpage(faqs: &[FaqItem]) -> Value {
    let main_entity: Vec<Value> = faqs
        .iter()
        .map(|faq| {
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

fn assemble_jsonld(
    fm: &BookFrontmatter,
    book_url_rel: &str,
    lang: &str,
    locale: &str,
    config: &SiteConfig,
    commerce: &CommerceConfig,
) -> Value {
    let price_ars_formatted = format_price_ars(fm.extra.price_ars);
    let price_usd_formatted = format_price_usd(fm.extra.price_usd_cents);
    let mut parts: Vec<Value> = Vec::new();

    parts.push(jsonld_book(fm, &config.base_url, book_url_rel, &config.extra.brand_name, locale));
    parts.push(jsonld_product_offer(
        fm,
        &config.base_url,
        &price_ars_formatted,
        &price_usd_formatted,
        commerce,
    ));

    let universe_label = match (fm.extra.universe.as_str(), lang) {
        ("infantil", "en") => "Children's Stories",
        ("infantil", _) => "Cuentos Infantiles",
        ("juvenil", "en") => "Young Adult",
        ("montessori", "en") => "Montessori Literacy",
        ("montessori", _) => "Lectoescritura Montessori",
        ("juvenil", _) => "Universo Juvenil",
        (other, _) => other,
    };
    parts.push(jsonld_breadcrumb(
        &config.base_url,
        &fm.extra.universe,
        universe_label,
        &fm.title,
        book_url_rel,
        lang,
    ));

    if fm.extra.audio_tracks_count > 0 {
        parts.push(jsonld_audiobook(&fm.title, &fm.extra.author, locale));
    }
    if !fm.extra.faqs.is_empty() {
        parts.push(jsonld_faqpage(&fm.extra.faqs));
    }

    json!(parts)
}

fn assemble_story_jsonld(
    st: &CompiledStory,
    book_title: &str,
    book_url_rel: &str,
    config: &SiteConfig,
) -> Value {
    json!({
        "@context": "https://schema.org",
        "@type": "Chapter",
        "name": st.title,
        "alternativeHeadline": st.gift_subtitle,
        "position": st.story_num,
        "url": format!("{}{}", config.base_url, st.url),
        "image": format!("{}{}", config.base_url, st.cover_image),
        "inLanguage": st.locale,
        "isAccessibleForFree": true,
        "author": {
            "@type": "Person",
            "name": config.extra.author_name,
        },
        "publisher": {
            "@type": "Organization",
            "name": config.extra.brand_name,
        },
        "isPartOf": {
            "@type": "Book",
            "name": book_title,
            "url": format!("{}{}", config.base_url, book_url_rel),
        },
        "associatedMedia": {
            "@type": "AudioObject",
            "name": st.title,
            "contentUrl": format!("{}{}", config.base_url, st.audio_file),
            "encodingFormat": "audio/mpeg",
            "inLanguage": st.locale,
        }
    })
}

// ---------------------------------------------------------------------------
// Validación de frontmatter
// ---------------------------------------------------------------------------

fn validate_book_frontmatter(fm: &BookFrontmatter, path_label: &str) -> Vec<ValidationError> {
    let mut errors: Vec<ValidationError> = Vec::new();

    if fm.title.trim().is_empty() {
        errors.push(ValidationError::new("title", &format!("{path_label}: no puede estar vacío")));
    }
    if fm.extra.book_id.trim().is_empty() {
        errors.push(ValidationError::new("extra.book_id", &format!("{path_label}: no puede estar vacío")));
    }
    if fm.extra.author.trim().is_empty() {
        errors.push(ValidationError::new("extra.author", &format!("{path_label}: no puede estar vacío")));
    }
    if fm.extra.universe.trim().is_empty() {
        errors.push(ValidationError::new("extra.universe", &format!("{path_label}: no puede estar vacío")));
    }
    if fm.extra.age_range.trim().is_empty() {
        errors.push(ValidationError::new("extra.age_range", &format!("{path_label}: no puede estar vacío")));
    }
    if fm.extra.reading_format.trim().is_empty() {
        errors.push(ValidationError::new("extra.reading_format", &format!("{path_label}: no puede estar vacío")));
    }
    if fm.extra.pages_count == 0 {
        errors.push(ValidationError::new("extra.pages_count", &format!("{path_label}: debe ser mayor a 0")));
    }
    if fm.extra.audio_tracks_count > 0 && fm.extra.sample_audio_file.is_none() {
        errors.push(ValidationError::new(
            "extra.audio_tracks_count",
            &format!("{path_label}: debe tener sample_audio_file cuando audio_tracks_count > 0"),
        ));
    }
    let ai_summary_words = fm.extra.ai_summary.split_whitespace().count();
    if ai_summary_words < 45 || ai_summary_words > 65 {
        errors.push(ValidationError::new(
            "extra.ai_summary",
            &format!("{path_label}: debe tener entre 45 y 65 palabras (actual: {ai_summary_words})"),
        ));
    }
    if fm.extra.price_usd_cents == 0 {
        errors.push(ValidationError::new("extra.price_usd_cents", &format!("{path_label}: debe ser mayor a 0")));
    }
    if !fm.extra.cta_mp_ars_url.is_empty() && !fm.extra.cta_mp_ars_url.starts_with("https://") {
        errors.push(ValidationError::new("extra.cta_mp_ars_url", &format!("{path_label}: debe comenzar con https://")));
    }
    if !fm.extra.cta_hotmart_url.starts_with("https://") {
        errors.push(ValidationError::new("extra.cta_hotmart_url", &format!("{path_label}: debe comenzar con https://")));
    }

    errors
}

fn validate_story_frontmatter(fm: &StoryFrontmatter, path_label: &str) -> Vec<ValidationError> {
    let mut errors: Vec<ValidationError> = Vec::new();
    if fm.title.trim().is_empty() {
        errors.push(ValidationError::new("title", &format!("{path_label}: no puede estar vacío")));
    }
    if fm.extra.story_id.trim().is_empty() {
        errors.push(ValidationError::new("extra.story_id", &format!("{path_label}: no puede estar vacío")));
    }
    if fm.extra.book_id.trim().is_empty() {
        errors.push(ValidationError::new("extra.book_id", &format!("{path_label}: no puede estar vacío")));
    }
    if fm.extra.scenes.is_empty() {
        errors.push(ValidationError::new("extra.scenes", &format!("{path_label}: debe tener al menos 1 escena")));
    }
    if fm.extra.audio_file.trim().is_empty() {
        errors.push(ValidationError::new("extra.audio_file", &format!("{path_label}: audio_file requerido")));
    }
    errors
}

// ---------------------------------------------------------------------------
// Lectura de frontmatter TOML desde Markdown
// ---------------------------------------------------------------------------

fn extract_toml_frontmatter(path: &Path) -> Result<String, String> {
    let content = fs::read_to_string(path)
        .map_err(|e| format!("no se pudo leer {}: {}", path.display(), e))?;
    if !content.starts_with("+++\n") {
        return Err(format!("el archivo {} no tiene frontmatter Zola (+++)", path.display()));
    }
    let rest = &content["+++\n".len()..];
    let end_marker = rest
        .find("\n+++\n")
        .or_else(|| if rest.ends_with("\n+++") { Some(rest.len() - 4) } else { None })
        .ok_or_else(|| format!("frontmatter sin cierre +++ en {}", path.display()))?;
    Ok(rest[..end_marker].to_string())
}

fn read_book_weight(toml_str: &str) -> u32 {
    toml::from_str::<toml::Value>(toml_str)
        .ok()
        .and_then(|v| v.get("weight").and_then(|w| w.as_integer()))
        .map(|w| w.max(0) as u32)
        .unwrap_or(99)
}

fn read_dir_sorted(dir: &Path) -> Vec<std::path::PathBuf> {
    let mut entries: Vec<std::path::PathBuf> = fs::read_dir(dir)
        .map(|rd| rd.filter_map(|e| e.ok().map(|x| x.path())).collect())
        .unwrap_or_default();
    entries.sort();
    entries
}

fn book_url(lang: &str, universe: &str, slug: &str) -> String {
    if lang == "en" {
        format!("/en/{universe}/{slug}/")
    } else {
        format!("/{universe}/{slug}/")
    }
}

fn story_url(lang: &str, universe: &str, book_slug: &str, story_slug: &str) -> String {
    if lang == "en" {
        format!("/en/{universe}/{book_slug}/{story_slug}/")
    } else {
        format!("/{universe}/{book_slug}/{story_slug}/")
    }
}

fn book_to_json(b: &CompiledBook) -> Value {
    json!({
        "slug": b.slug,
        "book_id": b.book_id,
        "universe": b.universe,
        "lang": b.lang,
        "locale": b.locale,
        "url": b.url,
        "title": b.title,
        "subtitle": b.subtitle,
        "author": b.author,
        "publisher": b.publisher,
        "publisher_logo": b.publisher_logo,
        "interactive_url": b.interactive_url,
        "interactive_label": b.interactive_label,
        "collection_tag": b.collection_tag,
        "price_ars": b.price_ars_formatted,
        "price_usd": b.price_usd_formatted,
        "price_ars_formatted": b.price_ars_formatted,
        "price_usd_formatted": b.price_usd_formatted,
        "cta_mp_ars_url": b.cta_mp_ars_url,
        "cta_hotmart_url": b.cta_hotmart_url,
        "sample_download_url": b.sample_download_url,
        "age_range": b.age_range,
        "reading_format": b.reading_format,
        "pages_count": b.pages_count,
        "audio_tracks_count": b.audio_tracks_count,
        "tropes": b.tropes,
        "cover_image": b.cover_image,
        "weight": b.weight,
        "json_ld": b.json_ld,
        "stories": b.stories.iter().map(|s| json!({
            "story_id": s.story_id,
            "story_num": s.story_num,
            "slug": s.slug,
            "url": s.url,
            "title": s.title,
            "gift_subtitle": s.gift_subtitle,
            "value_pill": s.value_pill,
            "value_desc": s.value_desc,
            "audio_file": s.audio_file,
            "cover_image": s.cover_image,
        })).collect::<Vec<_>>(),
    })
}

fn build_categories_json(books: &[CompiledBook], lang: &str) -> Value {
    let mut map: BTreeMap<String, Vec<&CompiledBook>> = BTreeMap::new();
    for b in books {
        map.entry(b.universe.clone()).or_default().push(b);
    }
    let categories: Vec<Value> = map
        .into_iter()
        .map(|(cat_id, mut cat_books)| {
            cat_books.sort_by_key(|b| (b.weight, b.slug.clone()));
            let label = match (cat_id.as_str(), lang) {
                ("infantil", "en") => "Children's Stories & Audiobooks (Ages 4–9)",
                ("infantil", _) => "Cuentos y Audiolibros (4 a 9 años)",
                ("montessori", "en") => "Montessori Tactile Literacy (Ages 3–7)",
                ("montessori", _) => "Lectoescritura Montessori (3 a 7 años)",
                ("juvenil", "en") => "Young Adult (+13)",
                ("juvenil", _) => "Novela Juvenil (+13 años)",
                (other, _) => other,
            };
            json!({
                "id": cat_id,
                "label": label,
                "books": cat_books.iter().map(|b| book_to_json(b)).collect::<Vec<_>>(),
            })
        })
        .collect();
    json!(categories)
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
    let mut books_es: Vec<CompiledBook> = Vec::new();
    let mut books_en: Vec<CompiledBook> = Vec::new();
    let mut all_stories: Vec<CompiledStory> = Vec::new();

    let content_dir = project_root.join("content");

    if content_dir.exists() {
        for cat_dir in read_dir_sorted(&content_dir) {
            if !cat_dir.is_dir() {
                continue;
            }
            for book_dir in read_dir_sorted(&cat_dir) {
                if !book_dir.is_dir() {
                    continue;
                }
                let book_slug = book_dir
                    .file_name()
                    .and_then(|s| s.to_str())
                    .unwrap_or("")
                    .to_string();

                // Detectar libros tanto como Sección (_index.md / _index.en.md) como legado leaf bundle (index.md)
                let candidates: Vec<(&str, std::path::PathBuf)> = [
                    ("es", book_dir.join("_index.md")),
                    ("es", book_dir.join("index.md")),
                    ("en", book_dir.join("_index.en.md")),
                    ("en", book_dir.join("index.en.md")),
                ]
                .into_iter()
                .filter(|(_, p)| p.is_file())
                .collect();

                // Parsear primero los cuentos hijos (subcarpetas dentro del libro)
                let mut stories_es: Vec<CompiledStory> = Vec::new();
                let mut stories_en: Vec<CompiledStory> = Vec::new();

                for story_dir in read_dir_sorted(&book_dir) {
                    if !story_dir.is_dir() {
                        continue;
                    }
                    let fallback_slug = story_dir
                        .file_name()
                        .and_then(|s| s.to_str())
                        .unwrap_or("")
                        .to_string();

                    for (lang, file_name) in [("es", "index.md"), ("en", "index.en.md")] {
                        let sp = story_dir.join(file_name);
                        if !sp.is_file() {
                            continue;
                        }
                        let label = sp.display().to_string();
                        match extract_toml_frontmatter(&sp)
                            .and_then(|t| {
                                toml::from_str::<StoryFrontmatter>(&t)
                                    .map_err(|e| format!("error parseando cuento {label}: {e}"))
                            }) {
                            Ok(sfm) => {
                                let s_errors = validate_story_frontmatter(&sfm, &label);
                                if !s_errors.is_empty() {
                                    errors.extend(s_errors);
                                    continue;
                                }
                                let s_slug = sfm.slug.clone().unwrap_or_else(|| fallback_slug.clone());
                                let url = story_url(lang, &sfm.extra.universe, &book_slug, &s_slug);
                                let compiled = CompiledStory {
                                    story_id: sfm.extra.story_id.clone(),
                                    book_id: sfm.extra.book_id.clone(),
                                    universe: sfm.extra.universe.clone(),
                                    lang: lang.to_string(),
                                    locale: sfm.extra.locale.clone(),
                                    story_num: sfm.extra.story_num,
                                    slug: s_slug,
                                    url,
                                    title: sfm.title.clone(),
                                    gift_subtitle: sfm.extra.gift_subtitle.clone(),
                                    value_pill: sfm.extra.value_pill.clone(),
                                    value_desc: sfm.extra.value_desc.clone(),
                                    audio_file: sfm.extra.audio_file.clone(),
                                    cover_image: sfm.extra.cover_image.clone(),
                                };
                                all_stories.push(compiled.clone());
                                if lang == "en" {
                                    stories_en.push(compiled);
                                } else {
                                    stories_es.push(compiled);
                                }
                            }
                            Err(e) => errors.push(ValidationError::new("story", &e)),
                        }
                    }
                }

                stories_es.sort_by_key(|s| s.story_num);
                stories_en.sort_by_key(|s| s.story_num);

                for (lang, bp) in candidates {
                    let label = bp.display().to_string();
                    match extract_toml_frontmatter(&bp).and_then(|t| {
                        let weight = read_book_weight(&t);
                        toml::from_str::<BookFrontmatter>(&t)
                            .map(|fm| (fm, weight))
                            .map_err(|e| format!("error parseando libro {label}: {e}"))
                    }) {
                        Ok((fm, weight)) => {
                            let fm_errors = validate_book_frontmatter(&fm, &label);
                            if !fm_errors.is_empty() {
                                errors.extend(fm_errors);
                                continue;
                            }
                            let locale = fm
                                .extra
                                .locale
                                .clone()
                                .unwrap_or_else(|| if lang == "en" { "en-US".to_string() } else { "es-AR".to_string() });
                            let url = book_url(lang, &fm.extra.universe, &book_slug);
                            let json_ld = assemble_jsonld(&fm, &url, lang, &locale, config, commerce);
                            let attached_stories = if lang == "en" {
                                stories_en.clone()
                            } else {
                                stories_es.clone()
                            };
                            let book = CompiledBook {
                                slug: book_slug.clone(),
                                book_id: fm.extra.book_id.clone(),
                                universe: fm.extra.universe.clone(),
                                lang: lang.to_string(),
                                locale,
                                url,
                                title: fm.title.clone(),
                                subtitle: fm.extra.subtitle.clone(),
                                author: fm.extra.author.clone(),
                                publisher: fm.extra.publisher.clone(),
                                publisher_logo: fm.extra.publisher_logo.clone(),
                                interactive_url: fm.extra.interactive_url.clone(),
                                interactive_label: fm.extra.interactive_label.clone(),
                                collection_tag: fm.extra.collection_tag.clone(),
                                age_range: fm.extra.age_range.clone(),
                                reading_format: fm.extra.reading_format.clone(),
                                pages_count: fm.extra.pages_count,
                                audio_tracks_count: fm.extra.audio_tracks_count,
                                tropes: fm.extra.tropes.clone(),
                                price_ars: fm.extra.price_ars,
                                price_usd_cents: fm.extra.price_usd_cents,
                                price_ars_formatted: format_price_ars(fm.extra.price_ars),
                                price_usd_formatted: format_price_usd(fm.extra.price_usd_cents),
                                cta_mp_ars_url: fm.extra.cta_mp_ars_url.clone(),
                                cta_hotmart_url: fm.extra.cta_hotmart_url.clone(),
                                sample_download_url: fm.extra.sample_download_url.clone(),
                                ai_summary: fm.extra.ai_summary.clone(),
                                sections_enabled: fm.extra.sections_enabled.clone(),
                                cover_image: fm.extra.cover_image.clone(),
                                weight,
                                json_ld,
                                stories: attached_stories,
                            };
                            if lang == "en" {
                                books_en.push(book);
                            } else {
                                books_es.push(book);
                            }
                        }
                        Err(e) => errors.push(ValidationError::new("content", &e)),
                    }
                }
            }
        }
    }

    books_es.sort_by_key(|b| (b.weight, b.slug.clone()));
    books_en.sort_by_key(|b| (b.weight, b.slug.clone()));

    // Construir mapa determinista de traducciones ES <-> EN por book_id y story_id
    let mut book_translations: BTreeMap<String, BTreeMap<String, String>> = BTreeMap::new();
    for b in books_es.iter().chain(books_en.iter()) {
        book_translations
            .entry(b.book_id.clone())
            .or_default()
            .insert(b.lang.clone(), b.url.clone());
    }

    let mut story_translations: BTreeMap<String, BTreeMap<String, String>> = BTreeMap::new();
    for s in &all_stories {
        story_translations
            .entry(s.story_id.clone())
            .or_default()
            .insert(s.lang.clone(), s.url.clone());
    }

    let mut story_jsonld_by_lang: BTreeMap<String, BTreeMap<String, Value>> = BTreeMap::new();
    for b in books_es.iter().chain(books_en.iter()) {
        for s in &b.stories {
            story_jsonld_by_lang
                .entry(s.lang.clone())
                .or_default()
                .insert(
                    s.story_id.clone(),
                    assemble_story_jsonld(s, &b.title, &b.url, config),
                );
        }
    }

    let global_json_ld = json!({
        "Organization": jsonld_organization(config),
        "Person": jsonld_person(config),
        "WebSite": jsonld_website(config),
    });

    let total = books_es.len();
    let total_stories = all_stories.len();

    let catalog = json!({
        "brand": config.extra.brand_name,
        "author": config.extra.author_name,
        "base_url": config.base_url,
        "total_books": total,
        "total_books_en": books_en.len(),
        "total_stories": total_stories,
        "books": books_es.iter().map(book_to_json).collect::<Vec<_>>(),
        "books_by_lang": {
            "es": books_es.iter().map(book_to_json).collect::<Vec<_>>(),
            "en": books_en.iter().map(book_to_json).collect::<Vec<_>>(),
        },
        "categories_by_lang": {
            "es": build_categories_json(&books_es, "es"),
            "en": build_categories_json(&books_en, "en"),
        },
        "translation_map": {
            "books": book_translations,
            "stories": story_translations,
        },
        "story_json_ld": story_jsonld_by_lang,
        "json_ld_global": global_json_ld,
    });

    if !errors.is_empty() {
        return Err(errors);
    }

    Ok(CompiledManifest {
        books: books_es,
        books_en,
        stories: all_stories,
        total,
        total_stories,
        catalog,
    })
}

// ---------------------------------------------------------------------------
// Escritura de salidas deterministas
// ---------------------------------------------------------------------------

pub fn write_outputs(
    manifest: &CompiledManifest,
    _config: &SiteConfig,
    _commerce: &CommerceConfig,
    project_root: &Path,
) -> Result<(), String> {
    let static_dir = project_root.join("static");
    let data_dir = project_root.join("data");

    fs::create_dir_all(&static_dir)
        .map_err(|e| format!("no se pudo crear static/: {e}"))?;
    fs::create_dir_all(&data_dir)
        .map_err(|e| format!("no se pudo crear data/: {e}"))?;

    let catalog_json = serde_json::to_string_pretty(&manifest.catalog)
        .map_err(|e| format!("error serializando catalog: {e}"))?;
    fs::write(data_dir.join("_generated_catalog.json"), &catalog_json)
        .map_err(|e| format!("no se pudo escribir data/_generated_catalog.json: {e}"))?;
    fs::write(static_dir.join("catalog.json"), &catalog_json)
        .map_err(|e| format!("no se pudo escribir static/catalog.json: {e}"))?;

    Ok(())
}
