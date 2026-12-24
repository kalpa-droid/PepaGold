//! CLI del guardián determinista site-guard.
//! Argumentos vía std::env::args() (cero clap).
//! Códigos de salida estrictos: exit(1) ante cualquier error.

mod assets;
mod compiler;
mod contracts;
mod html_audit;
mod llms_gen;

use compiler::{compile_manifest, write_outputs};
use contracts::{CommerceConfig, SiteConfig, UiConfig, validate_ui_config};
use llms_gen::write_llms_files;
use std::fs;
use std::path::Path;

// ---------------------------------------------------------------------------
// Carga de configuración
// ---------------------------------------------------------------------------

fn load_site_config(project_root: &Path) -> Result<SiteConfig, String> {
    let config_path = project_root.join("config.toml");
    if !config_path.exists() {
        return Err(format!("config.toml no encontrado en {}", project_root.display()));
    }
    let content = fs::read_to_string(&config_path)
        .map_err(|e| format!("no se puede leer config.toml: {}", e))?;
    toml::from_str::<SiteConfig>(&content)
        .map_err(|e| format!("error parseando config.toml: {}", e))
}

fn load_commerce_config(project_root: &Path) -> Result<CommerceConfig, String> {
    let commerce_path = project_root.join("data/commerce.toml");
    if !commerce_path.exists() {
        return Err(format!(
            "data/commerce.toml no encontrado en {}",
            project_root.display()
        ));
    }
    let content = fs::read_to_string(&commerce_path)
        .map_err(|e| format!("no se puede leer data/commerce.toml: {}", e))?;
    toml::from_str::<CommerceConfig>(&content)
        .map_err(|e| format!("error parseando data/commerce.toml: {}", e))
}

// ---------------------------------------------------------------------------
// --pre-build
// ---------------------------------------------------------------------------

fn pre_build(project_root: &Path) -> Result<(), String> {
    println!("[site-guard] --pre-build iniciado");

    // 1. Cargar config.toml (obligatorio)
    let config = load_site_config(project_root)?;
    println!("[site-guard] config.toml cargado: {}", config.extra.brand_name);

    // 2. Cargar data/commerce.toml (obligatorio)
    let commerce = load_commerce_config(project_root)?;
    println!(
        "[site-guard] data/commerce.toml cargado: {}",
        commerce.gateways.usd.name
    );

    // 3. data/ui.toml: validación obligatoria (Lote 2)
    let ui_toml_path = project_root.join("data/ui.toml");
    let ui_content = fs::read_to_string(&ui_toml_path)
        .map_err(|e| format!("no se puede leer data/ui.toml: {}", e))?;
    let ui: UiConfig = toml::from_str(&ui_content)
        .map_err(|e| format!("error parseando data/ui.toml: {}", e))?;
    let ui_errors = validate_ui_config(&ui);
    if !ui_errors.is_empty() {
        for e in &ui_errors {
            println!("[site-guard] ERROR ui.toml: {} -> {}", e.field, e.message);
        }
        return Err("data/ui.toml tiene claves vacías o faltantes".to_string());
    }
    println!("[site-guard] data/ui.toml válido: todas las claves obligatorias presentes");

    // 3b. data/ui.en.toml: validación obligatoria bilingüe
    let ui_en_path = project_root.join("data/ui.en.toml");
    if ui_en_path.exists() {
        let ui_en_content = fs::read_to_string(&ui_en_path)
            .map_err(|e| format!("no se puede leer data/ui.en.toml: {}", e))?;
        let ui_en: UiConfig = toml::from_str(&ui_en_content)
            .map_err(|e| format!("error parseando data/ui.en.toml: {}", e))?;
        let ui_en_errors = validate_ui_config(&ui_en);
        if !ui_en_errors.is_empty() {
            for e in &ui_en_errors {
                println!("[site-guard] ERROR ui.en.toml: {} -> {}", e.field, e.message);
            }
            return Err("data/ui.en.toml tiene claves vacías o faltantes".to_string());
        }
        println!("[site-guard] data/ui.en.toml válido: todas las claves obligatorias presentes");
    }

    // 4. sass/_theme_*.scss: paridad --pg-* obligatoria (Lote 2)
    let sass_infantil = project_root.join("sass/_theme_infantil.scss");
    let sass_juvenil = project_root.join("sass/_theme_juvenil.scss");
    let inf_content = fs::read_to_string(&sass_infantil)
        .map_err(|e| format!("no se puede leer _theme_infantil.scss: {}", e))?;
    let juv_content = fs::read_to_string(&sass_juvenil)
        .map_err(|e| format!("no se puede leer _theme_juvenil.scss: {}", e))?;
    match assets::verify_sass_token_parity(&inf_content, &juv_content) {
        Ok(()) => println!("[site-guard] paridad Sass --pg-* OK"),
        Err(errors) => {
            for e in &errors {
                println!("[site-guard] ERROR Sass: {}", e);
            }
            return Err("paridad Sass --pg-* falló".to_string());
        }
    }

    // 4. Compilar manifiesto desde content/ (puede estar vacío)
    let manifest = match compile_manifest(&config, &commerce, project_root) {
        Ok(m) => m,
        Err(errors) => {
            for e in &errors {
                println!("[site-guard] ERROR validación: {} -> {}", e.field, e.message);
            }
            return Err(format!("errores de validación en content/: {} libro(s)", manifest_total_placeholder()));
        }
    };
    println!(
        "[site-guard] manifiesto compilado: {} libro(s)",
        manifest.total
    );

    // 5. Escribir salidas deterministas
    write_outputs(&manifest, &config, &commerce, project_root)
        .map_err(|e| format!("error escribiendo salidas: {}", e))?;
    println!("[site-guard] data/_generated_catalog.json escrito");
    println!("[site-guard] static/catalog.json escrito");

    // 6. Escribir llms.txt y llms-full.txt
    write_llms_files(&config, &commerce, &manifest, &project_root.join("static"))
        .map_err(|e| format!("error escribiendo llms: {}", e))?;
    println!("[site-guard] static/llms.txt y static/llms-full.txt escritos");

    println!("[site-guard] --pre-build completado con éxito");
    Ok(())
}

fn manifest_total_placeholder() -> usize {
    0
}

// ---------------------------------------------------------------------------
// Enriquecimiento de public/sitemap.xml con xhtml:link hreflang (Search Console)
// ---------------------------------------------------------------------------

fn xml_escape(s: &str) -> String {
    s.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
        .replace('\'', "&apos;")
}

fn enrich_multilingual_sitemap(project_root: &Path, public_dir: &Path) -> Result<(), String> {
    let sitemap_path = public_dir.join("sitemap.xml");
    let catalog_path = project_root.join("data/_generated_catalog.json");
    if !sitemap_path.exists() || !catalog_path.exists() {
        return Ok(());
    }

    let raw_xml = fs::read_to_string(&sitemap_path)
        .map_err(|e| format!("no se pudo leer sitemap.xml: {e}"))?;
    if raw_xml.contains("xmlns:xhtml=") {
        return Ok(());
    }

    let catalog_str = fs::read_to_string(&catalog_path)
        .map_err(|e| format!("no se pudo leer _generated_catalog.json: {e}"))?;
    let catalog: serde_json::Value = serde_json::from_str(&catalog_str)
        .map_err(|e| format!("JSON inválido en _generated_catalog.json: {e}"))?;

    let base_url = catalog
        .get("base_url")
        .and_then(|b| b.as_str())
        .unwrap_or("https://pepagold.blog")
        .trim_end_matches('/');

    let lastmod = "2026-12-22";

    // Mapa determinista: full_url -> (es_full_url, en_full_url)
    let mut pairs: std::collections::BTreeMap<String, (String, String)> =
        std::collections::BTreeMap::new();
    // Mapa de imágenes SEO para Google Images: full_url -> (image_full_url, image_title)
    let mut images: std::collections::BTreeMap<String, (String, String)> =
        std::collections::BTreeMap::new();

    let mut register_pair = |es_rel: &str, en_rel: &str| {
        let es_full = format!("{base_url}{es_rel}");
        let en_full = format!("{base_url}{en_rel}");
        pairs.insert(es_full.clone(), (es_full.clone(), en_full.clone()));
        pairs.insert(en_full.clone(), (es_full, en_full));
    };

    register_pair("/", "/en/");
    register_pair("/infantil/", "/en/infantil/");
    register_pair("/montessori/", "/en/montessori/");
    register_pair("/montessori/coleccion-mindy/practicar/", "/en/montessori/coleccion-mindy/practicar/");
    register_pair("/sobre-el-autor/", "/en/sobre-el-autor/");

    // Imágenes principales para portada y laboratorio Montessori
    images.insert(
        format!("{base_url}/"),
        (
            format!("{base_url}/img/el-regalo-de-la-vida/es/pack-mockup.webp"),
            "PepaGold Ebooks — Cuentos con valores, libros imprimibles para colorear y audiolibros".to_string(),
        ),
    );
    images.insert(
        format!("{base_url}/en/"),
        (
            format!("{base_url}/img/el-regalo-de-la-vida/en/pack-mockup.webp"),
            "PepaGold Ebooks — Printable Children's Storybooks, Coloring Pages & Audiobooks".to_string(),
        ),
    );
    images.insert(
        format!("{base_url}/montessori/coleccion-mindy/practicar/"),
        (
            format!("{base_url}/img/coleccion-mindy/es/pack-mockup.webp"),
            "Aprende Jugando — Abecedario Montessori, Manos Silábicas 3D y Juegos para Aprender a Leer".to_string(),
        ),
    );
    images.insert(
        format!("{base_url}/en/montessori/coleccion-mindy/practicar/"),
        (
            "https://res.cloudinary.com/pjp2thpt/image/upload/v1798070060/1.jpg".to_string(),
            "Mindy Montessori Phonics Lab — 30 Foldable Phonics Hands, Mosaics & Reading Flashcards".to_string(),
        ),
    );

    if let Some(tmap) = catalog.get("translation_map") {
        for group_key in ["books", "stories"] {
            if let Some(obj) = tmap.get(group_key).and_then(|g| g.as_object()) {
                for (_id, langs) in obj {
                    if let (Some(es), Some(en)) = (
                        langs.get("es").and_then(|v| v.as_str()),
                        langs.get("en").and_then(|v| v.as_str()),
                    ) {
                        register_pair(es, en);
                    }
                }
            }
        }
    }

    // Registrar portadas de libros y escenas de cuentos para Google Images
    if let Some(by_lang) = catalog.get("books_by_lang").and_then(|v| v.as_object()) {
        for (_lang, arr) in by_lang {
            if let Some(books) = arr.as_array() {
                for b in books {
                    if let (Some(url), Some(title), Some(cover)) = (
                        b.get("url").and_then(|v| v.as_str()),
                        b.get("title").and_then(|v| v.as_str()),
                        b.get("cover_image").and_then(|v| v.as_str()),
                    ) {
                        images.insert(
                            format!("{base_url}{url}"),
                            (format!("{base_url}{cover}"), title.to_string()),
                        );
                    }
                    if let Some(stories) = b.get("stories").and_then(|v| v.as_array()) {
                        for st in stories {
                            if let (Some(url), Some(title), Some(cover)) = (
                                st.get("url").and_then(|v| v.as_str()),
                                st.get("title").and_then(|v| v.as_str()),
                                st.get("cover_image").and_then(|v| v.as_str()),
                            ) {
                                images.insert(
                                    format!("{base_url}{url}"),
                                    (format!("{base_url}{cover}"), title.to_string()),
                                );
                            }
                        }
                    }
                }
            }
        }
    }

    let mut enriched = raw_xml.replace(
        "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">",
        "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\" xmlns:xhtml=\"http://www.w3.org/1999/xhtml\" xmlns:image=\"http://www.google.com/schemas/sitemap-image/1.1\">",
    );

    for (loc_url, (es_url, en_url)) in &pairs {
        let (priority, changefreq) = if loc_url == &format!("{base_url}/") || loc_url == &format!("{base_url}/en/") {
            ("1.0", "weekly")
        } else if loc_url.ends_with("/practicar/")
            || loc_url.ends_with("/el-regalo-de-la-vida/")
            || loc_url.ends_with("/las-siete-estrellas-de-navidad/")
            || loc_url.ends_with("/coleccion-mindy/")
        {
            ("0.9", "weekly")
        } else if loc_url.ends_with("/infantil/") || loc_url.ends_with("/montessori/") {
            ("0.85", "weekly")
        } else if loc_url.ends_with("/sobre-el-autor/") {
            ("0.7", "monthly")
        } else {
            ("0.8", "monthly")
        };

        let img_block = if let Some((img_loc, img_title)) = images.get(loc_url) {
            format!(
                "\n        <image:image>\n            <image:loc>{}</image:loc>\n            <image:title>{}</image:title>\n        </image:image>",
                xml_escape(img_loc),
                xml_escape(img_title)
            )
        } else {
            String::new()
        };

        let needle = format!("<loc>{loc_url}</loc>");
        let replacement = format!(
            "<loc>{loc_url}</loc>\n        <lastmod>{lastmod}</lastmod>\n        <changefreq>{changefreq}</changefreq>\n        <priority>{priority}</priority>\n        <xhtml:link rel=\"alternate\" hreflang=\"es\" href=\"{es_url}\"/>\n        <xhtml:link rel=\"alternate\" hreflang=\"en\" href=\"{en_url}\"/>\n        <xhtml:link rel=\"alternate\" hreflang=\"x-default\" href=\"{es_url}\"/>{img_block}"
        );
        enriched = enriched.replace(&needle, &replacement);
    }

    fs::write(&sitemap_path, enriched)
        .map_err(|e| format!("no se pudo escribir sitemap.xml enriquecido: {e}"))?;
    println!("[site-guard] public/sitemap.xml enriquecido con lastmod, priority, hreflang (es/en/x-default) e image:image");
    Ok(())
}

// ---------------------------------------------------------------------------
// --post-build
// ---------------------------------------------------------------------------

fn post_build(project_root: &Path) -> Result<(), String> {
    println!("[site-guard] --post-build iniciado");

    let public_dir = project_root.join("public");
    if !public_dir.exists() {
        println!("[site-guard] public/ no existe: SKIP (aún no se ha hecho zola build)");
        println!("[site-guard] --post-build completado (sin public/)");
        return Ok(());
    }

    enrich_multilingual_sitemap(project_root, &public_dir)?;

    match html_audit::audit_public_dir(&public_dir) {
        Ok(()) => {
            println!("[site-guard] auditoría de public/: 0 problemas");
            println!("[site-guard] --post-build completado con éxito");
            Ok(())
        }
        Err(issues) => {
            for issue in &issues {
                println!(
                    "[site-guard] ERROR en {} línea {}: {}",
                    issue.file, issue.line, issue.message
                );
            }
            Err(format!("auditoría de public/ falló con {} problema(s)", issues.len()))
        }
    }
}

// ---------------------------------------------------------------------------
// main
// ---------------------------------------------------------------------------

fn main() {
    let args: Vec<String> = std::env::args().collect();

    if args.len() < 2 {
        eprintln!("Uso: site-guard --pre-build | --post-build");
        std::process::exit(1);
    }

    let project_root = Path::new(env!("CARGO_MANIFEST_DIR"))
        .ancestors()
        .nth(2)
        .unwrap_or(Path::new("."))
        .to_path_buf();

    let command = &args[1];

    let result = match command.as_str() {
        "--pre-build" => pre_build(&project_root),
        "--post-build" => post_build(&project_root),
        _ => {
            eprintln!("Comando desconocido: {}", command);
            eprintln!("Uso: site-guard --pre-build | --post-build");
            std::process::exit(1);
        }
    };

    if let Err(e) = result {
        eprintln!("[site-guard] ERROR: {}", e);
        std::process::exit(1);
    }
}
