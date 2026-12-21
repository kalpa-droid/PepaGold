#!/usr/bin/env bash
# =============================================================================
# scripts/vercel-build.sh
# Build determinista para Vercel (descarga Zola precompilado si no está en PATH,
# compila public/ y enriquece public/sitemap.xml con xhtml:link hreflang).
# =============================================================================
set -euo pipefail

ZOLA_VERSION="0.23.6"

if command -v zola >/dev/null 2>&1; then
  ZOLA_BIN="$(command -v zola)"
else
  echo "[vercel-build] Descargando Zola v${ZOLA_VERSION} (x86_64-unknown-linux-musl estático)..."
  TMP_ZOLA_DIR="$(mktemp -d)"
  curl -sSL "https://github.com/getzola/zola/releases/download/v${ZOLA_VERSION}/zola-v${ZOLA_VERSION}-x86_64-unknown-linux-musl.tar.gz" \
    | tar -xz -C "$TMP_ZOLA_DIR"
  chmod +x "$TMP_ZOLA_DIR/zola"
  ZOLA_BIN="$TMP_ZOLA_DIR/zola"
fi

echo "[vercel-build] Ejecutando $($ZOLA_BIN --version)..."
"$ZOLA_BIN" build

python3 scripts/enrich_sitemap.py
echo "[vercel-build] Build completado en public/"
