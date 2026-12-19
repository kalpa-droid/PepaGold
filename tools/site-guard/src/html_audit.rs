//! Auditor post-build de archivos HTML generados.
//! Valida: JSON-LD válido, cero {{ / }} crudos, y <img ...> con alt no vacío.

use serde_json::Value;
use std::fs;
use std::path::Path;

// ---------------------------------------------------------------------------
// Estructuras de resultado
// ---------------------------------------------------------------------------

#[derive(Debug, Clone)]
pub struct AuditIssue {
    pub file: String,
    pub line: usize,
    pub message: String,
}

impl AuditIssue {
    pub fn new(file: &str, line: usize, message: &str) -> Self {
        AuditIssue {
            file: file.to_string(),
            line,
            message: message.to_string(),
        }
    }
}

// ---------------------------------------------------------------------------
// Extraer bloques JSON-LD de un HTML
// ---------------------------------------------------------------------------

fn extract_jsonld_blocks(html: &str) -> Vec<(usize, String)> {
    let mut blocks = Vec::new();
    let mut search_from = 0usize;

    while let Some(start) = html[search_from..]
        .find(r#"<script type="application/ld+json">"#)
    {
        let abs_start = search_from + start;
        let after_tag = abs_start + r#"<script type="application/ld+json">"#.len();
        if let Some(end) = html[after_tag..].find("</script>") {
            let json_str = &html[after_tag..after_tag + end];
            let line = html[..abs_start].matches('\n').count() + 1;
            blocks.push((line, json_str.to_string()));
            search_from = after_tag + end + "</script>".len();
        } else {
            break;
        }
    }
    blocks
}

// ---------------------------------------------------------------------------
// Verificar que no queden {{ o }} crudos (sin renderizar de Tera)
// ---------------------------------------------------------------------------

fn find_unrendered_braces(html: &str) -> Vec<(usize, String)> {
    let mut issues = Vec::new();
    for (i, line) in html.lines().enumerate() {
        let line_num = i + 1;
        if line.contains("{{") {
            issues.push((
                line_num,
                format!("llaves {{ sin renderizar en línea: {}", line.trim()),
            ));
        }
        if line.contains("}}") {
            issues.push((
                line_num,
                format!("llaves }} sin renderizar en línea: {}", line.trim()),
            ));
        }
    }
    issues
}

// ---------------------------------------------------------------------------
// Verificar que toda etiqueta <img ...> tenga alt no vacío
// ---------------------------------------------------------------------------

fn find_img_without_alt(html: &str) -> Vec<(usize, String)> {
    let mut issues = Vec::new();
    for (i, line) in html.lines().enumerate() {
        let line_num = i + 1;
        let mut search_from = 0usize;
        while let Some(img_start) = line[search_from..].find("<img") {
            let abs_img_start = search_from + img_start;
            let rest = &line[abs_img_start..];
            let end_tag = rest
                .find('>')
                .map(|e| abs_img_start + e)
                .unwrap_or(line.len());
            let img_tag = &line[abs_img_start..=end_tag];

            let has_alt = img_tag.contains("alt=\"") && {
                let alt_start = img_tag.find("alt=\"").unwrap() + 5;
                let alt_end = img_tag[alt_start..].find('"').unwrap_or(0);
                &img_tag[alt_start..alt_start + alt_end] != ""
            };

            if !has_alt {
                issues.push((
                    line_num,
                    format!("etiqueta <img> sin alt no vacío: {}", img_tag.trim()),
                ));
            }
            search_from = end_tag + 1;
        }
    }
    issues
}

// ---------------------------------------------------------------------------
// Auditar un único archivo HTML
// ---------------------------------------------------------------------------

pub fn audit_html_file(path: &Path) -> Result<(), Vec<AuditIssue>> {
    let mut issues: Vec<AuditIssue> = Vec::new();

    let content = fs::read_to_string(path)
        .map_err(|e| vec![AuditIssue::new(
            path.to_str().unwrap_or("desconocido"),
            0,
            &format!("no se pudo leer el archivo: {}", e),
        )])?;

    let file_name = path.to_str().unwrap_or("desconocido").to_string();

    // 1. Validar bloques JSON-LD
    for (line, json_str) in extract_jsonld_blocks(&content) {
        match serde_json::from_str::<Value>(&json_str) {
            Ok(_) => {}
            Err(e) => {
                issues.push(AuditIssue::new(
                    &file_name,
                    line,
                    &format!("JSON-LD inválido: {}", e),
                ));
            }
        }
    }

    // 2. Verificar llaves {{ / }} sin renderizar
    for (line, msg) in find_unrendered_braces(&content) {
        issues.push(AuditIssue::new(&file_name, line, &msg));
    }

    // 3. Verificar <img ...> con alt no vacío
    for (line, msg) in find_img_without_alt(&content) {
        issues.push(AuditIssue::new(&file_name, line, &msg));
    }

    if issues.is_empty() {
        Ok(())
    } else {
        Err(issues)
    }
}

// ---------------------------------------------------------------------------
// Auditar todos los HTML en un directorio public/
// ---------------------------------------------------------------------------

pub fn audit_public_dir(dir: &Path) -> Result<(), Vec<AuditIssue>> {
    let mut all_issues: Vec<AuditIssue> = Vec::new();

    if !dir.exists() {
        return Ok(()); // public/ no existe aún, no hay nada que auditar
    }

    for entry in walkdir::WalkDir::new(dir) {
        let entry = match entry {
            Ok(e) => e,
            Err(_) => continue,
        };
        let path = entry.path();
        if path.is_file()
            && path.extension().map_or(false, |e| e == "html")
        {
            if let Err(issues) = audit_html_file(path) {
                all_issues.extend(issues);
            }
        }
    }

    if all_issues.is_empty() {
        Ok(())
    } else {
        Err(all_issues)
    }
}

// ---------------------------------------------------------------------------
// Tests unitarios de html_audit
// ---------------------------------------------------------------------------

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Write;
    use std::path::PathBuf;

    fn write_temp_html(content: &str) -> PathBuf {
        let mut path = std::env::temp_dir();
        path.push(format!("test_audit_{}.html", std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos()));
        let mut file = fs::File::create(&path).unwrap();
        writeln!(file, "{}", content).unwrap();
        path
    }

    #[test]
    fn test_jsonld_valid() {
        let html = r#"<html><script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"Test"}</script></html>"#;
        let path = write_temp_html(html);
        let result = audit_html_file(&path);
        assert!(result.is_ok(), "JSON-LD válido no debería fallar: {:?}", result.err());
        let _ = fs::remove_file(&path);
    }

    #[test]
    fn test_jsonld_invalid() {
        let html = r#"<html><script type="application/ld+json">{not valid json}</script></html>"#;
        let path = write_temp_html(html);
        let result = audit_html_file(&path);
        assert!(result.is_err(), "JSON-LD inválido debería fallar");
        let issues = result.unwrap_err();
        assert!(issues.iter().any(|i| i.message.contains("JSON-LD inválido")));
        let _ = fs::remove_file(&path);
    }

    #[test]
    fn test_unrendered_braces() {
        let html = r#"<html><h1>{{ title }}</h1></html>"#;
        let path = write_temp_html(html);
        let result = audit_html_file(&path);
        assert!(result.is_err(), "llaves {{ sin renderizar debería fallar");
        let issues = result.unwrap_err();
        assert!(issues.iter().any(|i| i.message.contains("{{")));
        let _ = fs::remove_file(&path);
    }

    #[test]
    fn test_img_without_alt() {
        let html = r#"<html><img src="foo.png"/></html>"#;
        let path = write_temp_html(html);
        let result = audit_html_file(&path);
        assert!(result.is_err(), "img sin alt debería fallar");
        let issues = result.unwrap_err();
        assert!(issues.iter().any(|i| i.message.contains("sin alt no vacío")));
        let _ = fs::remove_file(&path);
    }

    #[test]
    fn test_img_with_alt_ok() {
        let html = r#"<html><img src="foo.png" alt="descripción"/></html>"#;
        let path = write_temp_html(html);
        let result = audit_html_file(&path);
        assert!(result.is_ok(), "img con alt no debería fallar: {:?}", result.err());
        let _ = fs::remove_file(&path);
    }

    #[test]
    fn test_clean_html_ok() {
        let html = r#"<html><body><h1>Hola</h1><img src="a.png" alt="a"/></body></html>"#;
        let path = write_temp_html(html);
        let result = audit_html_file(&path);
        assert!(result.is_ok(), "HTML limpio no debería fallar: {:?}", result.err());
        let _ = fs::remove_file(&path);
    }
}
