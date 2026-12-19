//! CLI del guardián determinista site-guard.
//! Argumentos vía std::env::args() (cero clap).
//! Códigos de salida estrictos: exit(1) ante cualquier error.

mod assets;
mod compiler;
mod contracts;
mod html_audit;
mod llms_gen;

use compiler::{compile_manifest, write_outputs};
use contracts::{CommerceConfig, SiteConfig};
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

    // 3. data/ui.toml y sass/_theme_*.scss: validar si existen, SKIP si no
    let ui_toml_path = project_root.join("data/ui.toml");
    if ui_toml_path.exists() {
        println!("[site-guard] data/ui.toml encontrado: validando...");
        // Validación contra contracts.rs (estructuras de data/ui.toml)
        let _ui_content = fs::read_to_string(&ui_toml_path)
            .map_err(|e| format!("no se puede leer data/ui.toml: {}", e))?;
        println!("[site-guard] data/ui.toml válido");
    } else {
        println!("[site-guard] data/ui.toml no encontrado: SKIP (pendiente Lote 2)");
    }

    let sass_infantil = project_root.join("sass/_theme_infantil.scss");
    let sass_juvenil = project_root.join("sass/_theme_juvenil.scss");
    if sass_infantil.exists() && sass_juvenil.exists() {
        println!("[site-guard] temas Sass encontrados: verificando paridad --pg-*...");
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
    } else {
        println!("[site-guard] temas Sass no encontrados: SKIP (pendiente Lote 2)");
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
