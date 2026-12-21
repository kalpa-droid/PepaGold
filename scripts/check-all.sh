#!/usr/bin/env bash
# =============================================================================
# scripts/check-all.sh
# Pipeline determinista de punta a punta — Lote 6 Final (PepaGoldLib)
#
# Ejecuta:
#   1. site-guard --pre-build
#   2. zola check
#   3. zola build
#   4. site-guard --post-build
#   5. cargo test (site-guard,incluye tests #34 y #35)
#   6. Verificación de artefactos finales en public/
#   7. scripts/audit-before-commit.sh
#
# Uso: bash scripts/check-all.sh   (desde /home/mappo/Proyectos/PepaGoldLib)
# =============================================================================
set -euo pipefail

ROOT_DIR="/home/mappo/Proyectos/PepaGoldLib"
cd "$ROOT_DIR"

echo "============================================================"
echo "  PEPAGOLDLIB — CHECK-ALL (Lote 6 Final)"
echo "  Cadena: site-guard --pre-build -> zola check -> zola build"
echo "          -> site-guard --post-build -> cargo test"
echo "          -> verificacion de artefactos public/"
echo "          -> scripts/audit-before-commit.sh"
echo "============================================================"

# ---------------------------------------------------------------------------
# 1. Pre-build: validación de contratos + generación de índices IA (llms)
# ---------------------------------------------------------------------------
echo "[1/7] Ejecutando site-guard --pre-build..."
cargo run --manifest-path tools/site-guard/Cargo.toml -- --pre-build

# ---------------------------------------------------------------------------
# 2. Zola check
# ---------------------------------------------------------------------------
echo "[2/7] Ejecutando zola check..."
zola check

# ---------------------------------------------------------------------------
# 3. Zola build
# ---------------------------------------------------------------------------
echo "[3/7] Ejecutando zola build..."
zola build

# ---------------------------------------------------------------------------
# 4. Post-build: auditoría del HTML generado en public/
# ---------------------------------------------------------------------------
echo "[4/7] Ejecutando site-guard --post-build..."
cargo run --manifest-path tools/site-guard/Cargo.toml -- --post-build

# ---------------------------------------------------------------------------
# 5. Tests unitarios de site-guard (incluye tests #34 y #35)
# ---------------------------------------------------------------------------
echo "[5/7] Ejecutando cargo test de site-guard..."
cargo test --manifest-path tools/site-guard/Cargo.toml

# ---------------------------------------------------------------------------
# 6. Verificación de artefactos finales en public/
# ---------------------------------------------------------------------------
echo "[6/7] Verificando artefactos finales en public/..."
for artifact in \
  public/sitemap.xml \
  public/robots.txt \
  public/_headers \
  public/llms.txt \
  public/llms-full.txt \
  public/catalog.json \
  public/favicon.svg \
  public/manifest.es.json \
  public/manifest.en.json \
  public/infantil/el-regalo-de-la-vida/index.html \
  public/en/infantil/el-regalo-de-la-vida/index.html \
  public/infantil/las-siete-estrellas-de-navidad/index.html \
  public/en/infantil/las-siete-estrellas-de-navidad/index.html; do
  if [ ! -s "$artifact" ]; then
    echo "FALLO: artefacto faltante o vacío: $artifact"
    exit 1
  fi
  echo "  OK: $artifact existe y no está vacío"
done

# ---------------------------------------------------------------------------
# 7. Auditoría antes de commit
# ---------------------------------------------------------------------------
echo "[7/7] Ejecutando scripts/audit-before-commit.sh..."
bash scripts/audit-before-commit.sh

echo ""
echo "OK: SUITE COMPLETA PEPAGOLDLIB VERIFICADA (0 ERRORES)"
echo "============================================================"
