#!/usr/bin/env bash
# =============================================================================
# scripts/vercel-build.sh
# Build determinista para Vercel (soporta x86_64 y aarch64/ARM64 sin depender
# de Python en el contenedor de Node.js de Vercel).
# =============================================================================
set -euo pipefail

ZOLA_VERSION="0.23.6"

if command -v zola >/dev/null 2>&1 && [ "$(zola --version 2>/dev/null || true)" = "zola ${ZOLA_VERSION}" ]; then
  ZOLA_BIN="$(command -v zola)"
else
  ARCH="$(uname -m)"
  case "$ARCH" in
    aarch64|arm64)
      ZOLA_TARGET="aarch64-unknown-linux-gnu"
      ;;
    *)
      ZOLA_TARGET="x86_64-unknown-linux-musl"
      ;;
  esac
  echo "[vercel-build] Descargando Zola v${ZOLA_VERSION} (${ZOLA_TARGET})..."
  TMP_ZOLA_DIR="$(mktemp -d)"
  curl -fsSL "https://github.com/getzola/zola/releases/download/v${ZOLA_VERSION}/zola-v${ZOLA_VERSION}-${ZOLA_TARGET}.tar.gz" \
    | tar -xz -C "$TMP_ZOLA_DIR"
  chmod +x "$TMP_ZOLA_DIR/zola"
  ZOLA_BIN="$TMP_ZOLA_DIR/zola"
fi

echo "[vercel-build] Ejecutando $($ZOLA_BIN --version)..."
"$ZOLA_BIN" build

node scripts/enrich_sitemap.mjs
echo "[vercel-build] Build completado en public/"
