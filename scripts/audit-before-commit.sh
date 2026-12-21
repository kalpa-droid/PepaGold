#!/usr/bin/env bash
# =============================================================================
# scripts/audit-before-commit.sh
# Auditoría determinista de 10 segundos antes de cada commit local.
# Diseñada para ser PROGRESIVA: no falla en Lote 0 por carpetas o parciales
# que recién se crean en los Lotes 1 a 4.
#
# Uso: bash scripts/audit-before-commit.sh
#   (ejecutar desde /home/mappo/Proyectos/PepaGoldLib)
# =============================================================================
set -euo pipefail

ROOT_DIR="/home/mappo/Proyectos/PepaGoldLib"
PEPAGOLD_DIR="/home/mappo/Proyectos/PepaGold"

echo "============================================================"
echo "  AUDITORÍA ANTES DE COMMIT — Lote 0 (progresiva)"
echo "============================================================"

# ---------------------------------------------------------------------------
# 1. PepaGold intacto (solo lectura estricta)
# ---------------------------------------------------------------------------
echo -n "[1/5] Verificando que PepaGold esté intacto... "
if git -C "$PEPAGOLD_DIR" status --porcelain >/dev/null 2>&1; then
    CHANGES=$(git -C "$PEPAGOLD_DIR" status --porcelain | wc -l)
    if [ "$CHANGES" -ne 0 ]; then
        echo "FALLO"
        echo "ERROR: /home/mappo/Proyectos/PepaGold tiene $CHANGES archivo(s) modificado(s)."
        echo "       PepaGold es SOLO LECTURA. Abortando commit."
        exit 1
    fi
    echo "OK (sin cambios en PepaGold)"
else
    echo "OK (no es repo git o no accesible — verificación omitida en Lote 0)"
fi

# ---------------------------------------------------------------------------
# 2. Si existe public/, auditar cero TODO/FIXME y llaves {{ sin renderizar
# ---------------------------------------------------------------------------
echo -n "[2/5] Verificando public/ (TODO/FIXME/{{ sin renderizar)... "
if [ -d "$ROOT_DIR/public" ]; then
    FAIL=0
    if grep -rnwE 'TODO|FIXME' "$ROOT_DIR/public" >/dev/null 2>&1; then
        echo "FALLO"
        echo "ERROR: Se encontraron TODO/FIXME en public/:"
        grep -rnwE 'TODO|FIXME' "$ROOT_DIR/public"
        FAIL=1
    fi
    if grep -rn --binary-files=without-match '{{' "$ROOT_DIR/public" >/dev/null 2>&1; then
        echo "FALLO"
        echo "ERROR: Se encontraron llaves {{ sin renderizar en public/:"
        grep -rn --binary-files=without-match '{{' "$ROOT_DIR/public"
        FAIL=1
    fi
    if [ "$FAIL" -eq 0 ]; then
        echo "OK"
    else
        exit 1
    fi
else
    echo "OK (public/ no existe aún — verificación omitida en Lote 0)"
fi

# ---------------------------------------------------------------------------
# 3. Si existe tools/site-guard/Cargo.toml, auditar crates autorizados y sin use *
# ---------------------------------------------------------------------------
echo -n "[3/5] Verificando tools/site-guard/Cargo.toml... "
if [ -f "$ROOT_DIR/tools/site-guard/Cargo.toml" ]; then
    FAIL=0
    # Crates autorizadas: serde, serde_json, toml, walkdir
    if grep -E '^\s*(serde|serde_json|toml|walkdir)\s*=' "$ROOT_DIR/tools/site-guard/Cargo.toml" >/dev/null 2>&1; then
        :
    fi
    # Detectar dependencias no autorizadas (líneas con = que no sean las 4 autorizadas ni claves de sección)
    NON_AUTH=$(grep -E '^\s*[a-zA-Z0-9_-]+\s*=' "$ROOT_DIR/tools/site-guard/Cargo.toml" \
        | grep -vE '^\s*(serde|serde_json|toml|walkdir|name|version|edition)\s*=' || true)
    if [ -n "$NON_AUTH" ]; then
        echo "FALLO"
        echo "ERROR: Dependencias no autorizadas en tools/site-guard/Cargo.toml:"
        echo "$NON_AUTH"
        FAIL=1
    fi
    # Auditar cero "use *" en tools/site-guard/src/
    if [ -d "$ROOT_DIR/tools/site-guard/src" ]; then
        if grep -rn 'use \*' "$ROOT_DIR/tools/site-guard/src" >/dev/null 2>&1; then
            echo "FALLO"
            echo "ERROR: Se encontró 'use *' (glob import) en tools/site-guard/src/:"
            grep -rn 'use \*' "$ROOT_DIR/tools/site-guard/src"
            FAIL=1
        fi
    fi
    if [ "$FAIL" -eq 0 ]; then
        echo "OK"
    else
        exit 1
    fi
else
    echo "OK (tools/site-guard/Cargo.toml no existe aún — verificación omitida en Lote 0)"
fi

# ---------------------------------------------------------------------------
# 4. Si existen content/ y static/llms.txt, auditar paridad de conteo de libros
# ---------------------------------------------------------------------------
echo -n "[4/5] Verificando paridad content/ ↔ static/llms.txt... "
if [ -d "$ROOT_DIR/content" ] && [ -f "$ROOT_DIR/static/llms.txt" ]; then
    FAIL=0
    BOOKS_CONTENT=$(find "$ROOT_DIR/content" -mindepth 3 -maxdepth 3 -type f \( -name "_index.md" -o -name "index.md" \) 2>/dev/null | wc -l)
    BOOKS_LLMS=$(grep -cE '^- ' "$ROOT_DIR/static/llms.txt" 2>/dev/null || echo "0")
    if [ "$BOOKS_CONTENT" -ne "$BOOKS_LLMS" ]; then
        echo "FALLO"
        echo "ERROR: Discrepancia en conteo de libros:"
        echo "       content/: $BOOKS_CONTENT libro(s)"
        echo "       static/llms.txt: $BOOKS_LLMS libro(s)"
        FAIL=1
    fi
    if [ "$FAIL" -eq 0 ]; then
        echo "OK ($BOOKS_CONTENT libro(s) en content/ y $BOOKS_LLMS en llms.txt)"
    else
        exit 1
    fi
else
    echo "OK (content/ o static/llms.txt no existen aún — verificación omitida en Lote 0)"
fi

# ---------------------------------------------------------------------------
# 5. Salida final
# ---------------------------------------------------------------------------
echo -n "[5/5] Resultado final... "
echo "OK (todas las verificaciones aplicables pasaron)"
echo "============================================================"
echo "  AUDITORÍA COMPLETADA — 0 errores"
echo "============================================================"
exit 0
