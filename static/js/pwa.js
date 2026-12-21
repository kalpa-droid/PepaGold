/* pwa.js — Registers Service Worker and manages the Install App button in the top bar */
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

  var isStandalone =
    window.matchMedia("(display-mode: standalone)").matches ||
    window.navigator.standalone === true;

  if (isStandalone && installBtn) {
    installBtn.hidden = true;
    return;
  }

  window.addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault();
    deferredPrompt = e;
    if (installBtn) {
      installBtn.hidden = false;
      installBtn.classList.add("is-ready");
    }
  });

  window.addEventListener("appinstalled", function () {
    deferredPrompt = null;
    if (installBtn) installBtn.hidden = true;
  });

  if (installBtn) {
    var ua = window.navigator.userAgent || "";
    var isIos = /iphone|ipad|ipod/i.test(ua) && !window.MSStream;
    if (isIos && !isStandalone) {
      installBtn.hidden = false;
    }

    installBtn.addEventListener("click", function () {
      if (deferredPrompt) {
        deferredPrompt.prompt();
        deferredPrompt.userChoice.finally(function () {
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
