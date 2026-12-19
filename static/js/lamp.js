/*! lamp.js — Experiencia inmersiva "El Ritual de la Lámpara"
   Controla --pg-lamp (brillo), --pg-scroll-progress (fondo continuo) y persiste pg_lamp_level en localStorage.
   Sin dependencias externas. Respeta prefers-reduced-motion.
*/
(function () {
  'use strict';

  var root = document.documentElement;
  var range = document.querySelector('.lamp-range');
  var floatBtn = document.querySelector('.lamp-float-toggle');
  var nightMask = document.querySelector('.lamp-night-mask');
  var bulb = document.querySelector('.lamp-bulb');
  var filament = document.querySelector('.lamp-filament');
  var cord = document.querySelector('.lamp-cord');
  var pull = document.querySelector('.lamp-pull');

  var LAMP_KEY = 'pg_lamp_level';
  var LAMP_MIN = 18;
  var LAMP_MAX = 100;
  var LAMP_DEFAULT = 72;

  // ---------- Nivel de lámpara (persistido en localStorage) ----------
  var saved = localStorage.getItem(LAMP_KEY);
  var level = saved ? parseFloat(saved, 10) : LAMP_DEFAULT;
  if (Number.isNaN(level) || level < LAMP_MIN || level > LAMP_MAX) {
    level = LAMP_DEFAULT;
  }

  function setLevel(val) {
    level = Math.min(LAMP_MAX, Math.max(LAMP_MIN, val));
    var ratio = (level / 100).toFixed(2);
    root.style.setProperty('--pg-lamp', ratio);
    if (range) { range.value = level; }
    if (bulb) { bulb.style.opacity = ratio; }
    if (filament) { filament.style.opacity = Math.min(1, parseFloat(ratio) + 0.15); }
    localStorage.setItem(LAMP_KEY, String(level));
  }

  function toggleLamp() {
    var cur = parseFloat(root.style.getPropertyValue('--pg-lamp') || '0.72', 10);
    setLevel(cur > 0.5 ? LAMP_MIN : LAMP_MAX);
  }

  if (range) {
    range.addEventListener('input', function (e) { setLevel(parseFloat(e.target.value, 10)); });
  }
  if (floatBtn) { floatBtn.addEventListener('click', toggleLamp); }
  if (cord) { cord.addEventListener('click', toggleLamp); }
  if (pull) { pull.addEventListener('click', toggleLamp); }

  // Inicializar al cargar
  setLevel(level);

  // ---------- Progreso de scroll para el fondo continuo ----------
  var ticking = false;
  function updateScroll() {
    if (!ticking) {
      window.requestAnimationFrame(function () {
        var scrollTop = window.pageYOffset || document.documentElement.scrollTop;
        var docHeight = document.documentElement.scrollHeight - window.innerHeight;
        var progress = docHeight > 0 ? Math.min(1, Math.max(0, scrollTop / docHeight)) : 0;
        root.style.setProperty('--pg-scroll-progress', progress.toFixed(3));
        ticking = false;
      });
      ticking = true;
    }
  }
  window.addEventListener('scroll', updateScroll, { passive: true });
  window.addEventListener('resize', updateScroll, { passive: true });
  updateScroll();

  // ---------- Respiración cálida del halo (solo si no reduce-motion) ----------
  var prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  if (!prefersReduced.matches && nightMask) {
    var dir = 1;
    var base = 0.30;
    function breathe() {
      if (prefersReduced.matches) return;
      var cur = parseFloat(root.style.getPropertyValue('--pg-lamp') || '0.72', 10);
      var pulse = base + Math.sin(Date.now() / 1800) * 0.04;
      nightMask.style.setProperty('--lamp-halo-opacity', (pulse * cur).toFixed(3));
      window.requestAnimationFrame(breathe);
    }
    window.requestAnimationFrame(breathe);
  }
})();
