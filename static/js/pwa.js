/* pwa.js — Registers Service Worker and manages the Install App button cleanly without re-prompting */
(function () {
  "use strict";

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(function () {});
    });
  }

  var installBtn = document.getElementById("pwa-install-btn");
  var iosModal = document.getElementById("ios-install-modal");
  var iosClose = document.getElementById("ios-install-close");
  var deferredPrompt = null;
  var INSTALLED_KEY = "pg_pwa_installed";

  var isStandalone =
    window.matchMedia("(display-mode: standalone)").matches ||
    window.matchMedia("(display-mode: fullscreen)").matches ||
    window.navigator.standalone === true;

  var wasInstalled = false;
  try {
    wasInstalled = localStorage.getItem(INSTALLED_KEY) === "1";
  } catch (e) {}

  if (isStandalone) {
    try { localStorage.setItem(INSTALLED_KEY, "1"); } catch (e) {}
    if (installBtn) installBtn.hidden = true;
    return;
  }

  if (wasInstalled && installBtn) {
    installBtn.hidden = true;
  }

  window.addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault();
    if (wasInstalled || isStandalone) return;
    deferredPrompt = e;
    if (installBtn) {
      installBtn.hidden = false;
      installBtn.classList.add("is-ready");
    }
  });

  window.addEventListener("appinstalled", function () {
    deferredPrompt = null;
    wasInstalled = true;
    try { localStorage.setItem(INSTALLED_KEY, "1"); } catch (e) {}
    if (installBtn) installBtn.hidden = true;
  });

  if (installBtn) {
    var ua = window.navigator.userAgent || "";
    var isIos = /iphone|ipad|ipod/i.test(ua) && !window.MSStream;
    if (isIos && !isStandalone && !wasInstalled) {
      installBtn.hidden = false;
    }

    installBtn.addEventListener("click", function () {
      if (deferredPrompt) {
        deferredPrompt.prompt();
        deferredPrompt.userChoice.then(function (choice) {
          if (choice && choice.outcome === "accepted") {
            wasInstalled = true;
            try { localStorage.setItem(INSTALLED_KEY, "1"); } catch (e) {}
            if (installBtn) installBtn.hidden = true;
          }
        }).finally(function () {
          deferredPrompt = null;
        });
      } else if (iosModal && typeof iosModal.showModal === "function") {
        iosModal.showModal();
      }
    });
  }

  if (iosClose && iosModal) {
    iosClose.addEventListener("click", function () { iosModal.close(); });
    iosModal.addEventListener("click", function (e) {
      if (e.target === iosModal) iosModal.close();
    });
  }
})();
