//! Formateo de precios con aritmética entera y verificación de assets físicos.
//! Cero f64 / f32 para dinero.

use crate::contracts::{BookExtra, ValidationError};
use std::path::Path;

/// Formatea centavos de dólar como "21.00" usando solo aritmética entera.
pub fn format_price_usd(cents: u32) -> String {
    let dollars = cents / 100;
    let cents_rem = cents % 100;
    format!("{}.{:02}", dollars, cents_rem)
}

/// Formatea pesos argentinos con separador de miles "." usando solo aritmética entera.
pub fn format_price_ars(ars: u64) -> String {
    if ars == 0 {
        return "0".to_string();
    }
    let mut parts = Vec::new();
    let mut n = ars;
    while n >= 1000 {
        parts.push(format!("{:03}", n % 1000));
        n /= 1000;
    }
    parts.push(n.to_string());
    parts.reverse();
    parts.join(".")
}

/// Verifica que los assets físicos de un libro existan bajo static/ y pesen > 0 bytes.
pub fn verify_book_assets(
    project_root: &Path,
    book: &BookExtra,
) -> Result<(), Vec<ValidationError>> {
    let mut errors: Vec<ValidationError> = Vec::new();

    let static_dir = project_root.join("static");
    let paths_to_check: Vec<(&str, &str)> = vec![
        ("extra.cover_image", &book.cover_image),
        ("extra.pack_mockup_image", &book.pack_mockup_image),
    ];

    for (field, path_str) in paths_to_check {
        if path_str.starts_with("https://") {
            continue;
        }
        let clean_path = path_str.strip_prefix('/').unwrap_or(path_str);
        let full_path = static_dir.join(clean_path);
        if !full_path.exists() {
            errors.push(ValidationError::new(
                field,
                &format!("archivo no encontrado en static/: {}", path_str),
            ));
        } else if let Ok(metadata) = std::fs::metadata(&full_path) {
            if metadata.len() == 0 {
                errors.push(ValidationError::new(
                    field,
                    &format!("archivo con 0 bytes en static/: {}", path_str),
                ));
            }
        }
    }

    for (i, preview) in book.inside_preview_images.iter().enumerate() {
        let clean_path = preview.strip_prefix('/').unwrap_or(preview);
        let full_path = static_dir.join(clean_path);
        if !full_path.exists() {
            errors.push(ValidationError::new(
                &format!("extra.inside_preview_images[{}]", i),
                &format!("archivo no encontrado en static/: {}", preview),
            ));
        } else if let Ok(metadata) = std::fs::metadata(&full_path) {
            if metadata.len() == 0 {
                errors.push(ValidationError::new(
                    &format!("extra.inside_preview_images[{}]", i),
                    &format!("archivo con 0 bytes en static/: {}", preview),
                ));
            }
        }
    }

    if let Some(audio) = &book.sample_audio_file {
        let clean_path = audio.strip_prefix('/').unwrap_or(audio);
        let full_path = static_dir.join(clean_path);
        if !full_path.exists() {
            errors.push(ValidationError::new(
                "extra.sample_audio_file",
                &format!("archivo no encontrado en static/: {}", audio),
            ));
        } else if let Ok(metadata) = std::fs::metadata(&full_path) {
            if metadata.len() == 0 {
                errors.push(ValidationError::new(
                    "extra.sample_audio_file",
                    &format!("archivo con 0 bytes en static/: {}", audio),
                ));
            }
        }
    }

    // Validación física de los assets de video (tráiler y póster) bajo static/
    for (field, video) in [
        ("extra.preview_video_file", &book.preview_video_file),
        ("extra.preview_video_poster", &book.preview_video_poster),
    ] {
        if let Some(video_path) = video {
            let clean_path = video_path.strip_prefix('/').unwrap_or(video_path);
            let full_path = static_dir.join(clean_path);
            if !full_path.exists() {
                errors.push(ValidationError::new(
                    field,
                    &format!("archivo de video no encontrado en static/: {}", video_path),
                ));
            } else if let Ok(metadata) = std::fs::metadata(&full_path) {
                if metadata.len() == 0 {
                    errors.push(ValidationError::new(
                        field,
                        &format!("archivo de video con 0 bytes en static/: {}", video_path),
                    ));
                }
            }
        }
    }

    if errors.is_empty() {
        Ok(())
    } else {
        Err(errors)
    }
}

/// Extrae todos los nombres --pg-* definidos en un archivo SCSS.
pub fn extract_pg_token_names(scss: &str) -> Vec<String> {
    let mut names: Vec<String> = Vec::new();
    for line in scss.lines() {
        // Buscar patrones como --pg-nombre: valor o --pg-nombre
        let trimmed = line.trim();
        if trimmed.contains("--pg-") {
            // Extraer tokens que empiezan con --pg-
            let mut start = 0;
            while let Some(idx) = trimmed[start..].find("--pg-") {
                let abs_idx = start + idx;
                let end = trimmed[abs_idx..]
                    .find(|c: char| !c.is_alphanumeric() && c != '-')
                    .map(|e| abs_idx + e)
                    .unwrap_or(trimmed.len());
                let token = &trimmed[abs_idx..end];
                if !token.is_empty() {
                    names.push(token.to_string());
                }
                start = end;
            }
        }
    }
    names
}

/// Verifica paridad 1:1 de tokens --pg-* entre los temas infantil y juvenil.
pub fn verify_sass_token_parity(
    infantil_scss: &str,
    juvenil_scss: &str,
) -> Result<(), Vec<String>> {
    let mut infantil_tokens: Vec<String> =
        extract_pg_token_names(infantil_scss);
    let mut juvenil_tokens: Vec<String> =
        extract_pg_token_names(juvenil_scss);

    infantil_tokens.sort();
    infantil_tokens.dedup();
    juvenil_tokens.sort();
    juvenil_tokens.dedup();

    let mut errors: Vec<String> = Vec::new();

    for token in &infantil_tokens {
        if !juvenil_tokens.contains(token) {
            errors.push(format!(
                "Token --pg-* '{}' presente en infantil pero ausente en juvenil",
                token
            ));
        }
    }

    for token in &juvenil_tokens {
        if !infantil_tokens.contains(token) {
            errors.push(format!(
                "Token --pg-* '{}' presente en juvenil pero ausente en infantil",
                token
            ));
        }
    }

    if errors.is_empty() {
        Ok(())
    } else {
        Err(errors)
    }
}

// ---------------------------------------------------------------------------
// Tests unitarios de assets.rs
// ---------------------------------------------------------------------------

#[cfg(test)]
mod tests {
    use super::*;
    use crate::contracts::{BookExtra, FaqItem, ValueStackItem};
    use std::fs;
    use std::path::PathBuf;

    fn valid_book_extra() -> BookExtra {
        BookExtra {
            book_id: "test-book".to_string(),
            author: "Autor Test".to_string(),
            universe: "infantil".to_string(),
            age_range: "4 a 9 años".to_string(),
            reading_format: "digital".to_string(),
            pages_count: 30,
            audio_tracks_count: 5,
            ai_summary: "Resumen de prueba con exactamente cuarenta y cinco palabras para validar el rango permitido de cuarenta y cinco a sesenta y cinco palabras en el contrato del libro de prueba.".to_string(),
            price_ars: 15000,
            price_usd_cents: 2100,
            cta_mp_ars_url: "https://mpago.la/x".to_string(),
            cta_hotmart_url: "https://hotmart.com/x".to_string(),
            sample_download_url: "https://example.com/sample.pdf".to_string(),
            cover_image: "img/cover.jpg".to_string(),
            pack_mockup_image: "img/pack.jpg".to_string(),
            inside_preview_images: vec!["img/preview1.jpg".to_string()],
            sample_audio_file: Some("img/audio.mp3".to_string()),
            sections_enabled: vec!["hero".to_string()],
            value_stack: vec![ValueStackItem {
                title: "Item 1".to_string(),
                description: "Desc 1".to_string(),
            }],
            faqs: vec![FaqItem {
                question: "Pregunta 1".to_string(),
                answer: "Respuesta 1".to_string(),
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
    fn test_format_price_usd_cents() {
        assert_eq!(format_price_usd(2100), "21.00");
        assert_eq!(format_price_usd(2199), "21.99");
        assert_eq!(format_price_usd(5), "0.05");
        assert_eq!(format_price_usd(0), "0.00");
        assert_eq!(format_price_usd(100), "1.00");
        assert_eq!(format_price_usd(12345), "123.45");
    }

    #[test]
    fn test_format_price_ars() {
        assert_eq!(format_price_ars(21000), "21.000");
        assert_eq!(format_price_ars(1500), "1.500");
        assert_eq!(format_price_ars(99), "99");
        assert_eq!(format_price_ars(0), "0");
        assert_eq!(format_price_ars(1234567), "1.234.567");
        assert_eq!(format_price_ars(1000), "1.000");
    }

    #[test]
    fn test_verify_book_assets_all_exist() {
        // Crear directorio temporal con assets (con contenido > 0 bytes)
        let tmp = std::env::temp_dir().join(format!("test_assets_{}", std::process::id()));
        fs::create_dir_all(tmp.join("static/img")).unwrap();
        fs::write(tmp.join("static/img/cover.jpg"), b"fake-image-content").unwrap();
        fs::write(tmp.join("static/img/pack.jpg"), b"fake-image-content").unwrap();
        fs::write(tmp.join("static/img/preview1.jpg"), b"fake-image-content").unwrap();
        fs::write(tmp.join("static/img/audio.mp3"), b"fake-audio-content").unwrap();

        let book = valid_book_extra();
        let result = verify_book_assets(&tmp, &book);
        assert!(result.is_ok(), "todos los assets existen: {:?}", result.err());

        // limpiar
        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn test_verify_book_assets_missing_cover() {
        let tmp = std::env::temp_dir().join(format!("test_assets_missing_{}", std::process::id()));
        fs::create_dir_all(tmp.join("static/img")).unwrap();
        // No crear cover.jpg -> debe fallar
        fs::File::create(tmp.join("static/img/pack.jpg")).unwrap();

        let mut book = valid_book_extra();
        book.cover_image = "img/cover_faltante.jpg".to_string();

        let result = verify_book_assets(&tmp, &book);
        assert!(result.is_err(), "asset faltante debería fallar");
        let errors = result.unwrap_err();
        assert!(errors.iter().any(|e| e.field.contains("cover_image")));

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn test_verify_book_assets_zero_bytes() {
        let tmp = std::env::temp_dir().join(format!("test_assets_zero_{}", std::process::id()));
        fs::create_dir_all(tmp.join("static/img")).unwrap();
        fs::File::create(tmp.join("static/img/cover.jpg")).unwrap(); // 0 bytes
        fs::File::create(tmp.join("static/img/pack.jpg")).unwrap();

        let mut book = valid_book_extra();
        let result = verify_book_assets(&tmp, &book);
        assert!(result.is_err(), "archivo de 0 bytes debería fallar");
        let errors = result.unwrap_err();
        assert!(errors.iter().any(|e| e.field.contains("cover_image")));

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn test_verify_sass_token_parity_ok() {
        let infantil = "--pg-color-primary: #ff0000;\n--pg-bg-card: #ffffff;\n--pg-accent-cta: #00ff00;";
        let juvenil = "--pg-color-primary: #0000ff;\n--pg-bg-card: #000000;\n--pg-accent-cta: #ff00ff;";
        let result = verify_sass_token_parity(infantil, juvenil);
        assert!(result.is_ok(), "paridad OK: {:?}", result.err());
    }

    #[test]
    fn test_verify_sass_token_parity_missing_in_juvenil() {
        let infantil = "--pg-color-primary: #ff0000;\n--pg-extra-token: #111111;";
        let juvenil = "--pg-color-primary: #0000ff;";
        let result = verify_sass_token_parity(infantil, juvenil);
        assert!(result.is_err(), "falta token en juvenil debería fallar");
        let errors = result.unwrap_err();
        assert!(errors.iter().any(|e| e.contains("--pg-extra-token")));
    }

    #[test]
    fn test_verify_sass_token_parity_extra_in_juvenil() {
        let infantil = "--pg-color-primary: #ff0000;";
        let juvenil = "--pg-color-primary: #0000ff;\n--pg-extra-token: #222222;";
        let result = verify_sass_token_parity(infantil, juvenil);
        assert!(result.is_err(), "token extra en juvenil debería fallar");
        let errors = result.unwrap_err();
        assert!(errors.iter().any(|e| e.contains("--pg-extra-token")));
    }
}
