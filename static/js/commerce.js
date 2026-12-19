// commerce.js — Progressive Enhancement puro, vanilla JS, < 60 líneas, sin dependencias.
// Lee UTMs de la URL, los persiste en sessionStorage y decora enlaces de checkout sin romper el href.
// Silencioso y no bloqueante si falta window.fbq (AdBlock / navegador interno IG/FB).

(function () {
  var body = document.body;
  var utmKeysAttr = body.getAttribute("data-pg-utm-keys") || "";
  var utmKeys = utmKeysAttr.split(",").filter(Boolean);
  var allowed = ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "fbclid", "src"];

  // 1. Capturar UTMs de la URL actual y persistir en sessionStorage
  function captureUtms() {
    var params = new URLSearchParams(window.location.search);
    var stored = {};
    utmKeys.forEach(function (k) {
      if (allowed.indexOf(k) === -1) return;
      var v = params.get(k);
      if (v) {
        stored[k] = v;
        sessionStorage.setItem("pg_" + k, v);
      }
    });
    return stored;
  }

  // 2. Recuperar UTMs guardados en sessionStorage
  function savedUtms() {
    var out = {};
    utmKeys.forEach(function (k) {
      if (allowed.indexOf(k) === -1) return;
      var v = sessionStorage.getItem("pg_" + k);
      if (v) out[k] = v;
    });
    return out;
  }

  // 3. Anexar UTMs guardados a una URL destino
  function attachUtms(urlStr) {
    var saved = savedUtms();
    var keys = Object.keys(saved);
    if (keys.length === 0) return urlStr;
    var url = new URL(urlStr, window.location.origin);
    keys.forEach(function (k) { url.searchParams.set(k, saved[k]); });
    return url.toString();
  }

  // 4. Disparar evento de Meta Pixel si existe window.fbq
  function fbTrack(event, data) {
    if (typeof window.fbq === "function") {
      try { window.fbq("track", event, data || {}); } catch (e) { /* silencioso */ }
    }
  }

  captureUtms();

  // ViewContent automático en ficha de libro
  var viewContentEl = document.querySelector("[data-pg-view-content]");
  if (viewContentEl) {
    var contentIds = viewContentEl.getAttribute("data-pg-content-ids") || "";
    var value = viewContentEl.getAttribute("data-pg-value") || "0";
    var currency = viewContentEl.getAttribute("data-pg-currency") || "ARS";
    fbTrack("ViewContent", {
      content_ids: contentIds ? contentIds.split(",") : [],
      content_type: "product",
      value: parseFloat(value) || 0,
      currency: currency
    });
  }

  // Clic en enlaces de checkout: anexar UTMs + InitiateCheckout
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[data-pg-checkout]");
    if (!a) return;
    var href = a.getAttribute("href");
    if (href) {
      a.setAttribute("href", attachUtms(href));
    }
    fbTrack("InitiateCheckout", {
      currency: a.getAttribute("data-pg-currency") || "ARS",
      value: parseFloat(a.getAttribute("data-pg-value") || "0") || 0
    });
  }, true);

  // Clic en enlaces o formularios de lead
  document.addEventListener("click", function (e) {
    var el = e.target.closest && e.target.closest("[data-pg-lead]");
    if (!el) return;
    fbTrack("Lead", {});
  }, true);

  document.addEventListener("submit", function (e) {
    var form = e.target.closest && e.target.closest("form[data-pg-lead]");
    if (!form) return;
    fbTrack("Lead", {});
  }, true);

})();
