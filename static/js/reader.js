/* reader.js — Library drawer, lamp mode, fullscreen, scene navigation, audio player & carousel */
(function () {
  "use strict";

  // 1. Library Drawer
  var drawer = document.getElementById("library-drawer");
  var backdrop = document.getElementById("library-backdrop");
  var toggleBtn = document.getElementById("library-toggle");
  var closeBtn = document.getElementById("library-close");

  function openDrawer() {
    if (!drawer || !backdrop) return;
    drawer.hidden = false;
    backdrop.hidden = false;
    requestAnimationFrame(function () {
      drawer.classList.add("is-open");
      backdrop.classList.add("is-open");
    });
    if (toggleBtn) toggleBtn.setAttribute("aria-expanded", "true");
    document.body.classList.add("drawer-open");
    if (closeBtn) closeBtn.focus();
  }

  function closeDrawer() {
    if (!drawer || !backdrop) return;
    drawer.classList.remove("is-open");
    backdrop.classList.remove("is-open");
    if (toggleBtn) toggleBtn.setAttribute("aria-expanded", "false");
    document.body.classList.remove("drawer-open");
    window.setTimeout(function () {
      if (!drawer.classList.contains("is-open")) {
        drawer.hidden = true;
        backdrop.hidden = true;
      }
    }, 220);
  }

  if (toggleBtn) toggleBtn.addEventListener("click", function () {
    if (drawer && drawer.classList.contains("is-open")) closeDrawer();
    else openDrawer();
  });
  if (closeBtn) closeBtn.addEventListener("click", closeDrawer);
  if (backdrop) backdrop.addEventListener("click", closeDrawer);
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && drawer && drawer.classList.contains("is-open")) closeDrawer();
  });

  // 2. Night Reading Lamp Mode
  var lampBtn = document.getElementById("lamp-toggle");
  function syncLampBtn() {
    if (!lampBtn) return;
    var isNight = document.documentElement.getAttribute("data-lamp") === "night";
    lampBtn.setAttribute("aria-pressed", isNight ? "true" : "false");
  }
  if (lampBtn) {
    syncLampBtn();
    lampBtn.addEventListener("click", function () {
      var isNight = document.documentElement.getAttribute("data-lamp") === "night";
      if (isNight) {
        document.documentElement.removeAttribute("data-lamp");
        try { localStorage.setItem("pg_lamp_mode", "day"); } catch (e) {}
      } else {
        document.documentElement.setAttribute("data-lamp", "night");
        try { localStorage.setItem("pg_lamp_mode", "night"); } catch (e) {}
      }
      syncLampBtn();
    });
  }

  // 3. Fullscreen Zen Reader Mode (hides topbar & chrome; horizontal page + text only)
  var fsBtn = document.getElementById("fullscreen-toggle");
  if (fsBtn) {
    var fsExitBtn = document.createElement("button");
    fsExitBtn.type = "button";
    fsExitBtn.className = "zen-fs-exit";
    fsExitBtn.setAttribute("aria-label", document.body.getAttribute("data-lang") === "en" ? "Exit fullscreen" : "Salir de pantalla completa");
    fsExitBtn.innerHTML = "✕";
    fsExitBtn.hidden = true;
    document.body.appendChild(fsExitBtn);

    function setFullscreenState(active) {
      document.body.classList.toggle("is-fullscreen", active);
      fsExitBtn.hidden = !active;
      fsBtn.setAttribute("aria-pressed", active ? "true" : "false");
      // Let Three.js PopUpBookEngine recalculate aspect & camera immediately
      window.setTimeout(function () {
        window.dispatchEvent(new Event("resize"));
      }, 60);
    }

    function enterZenFullscreen() {
      setFullscreenState(true);
      if (document.documentElement.requestFullscreen && !document.fullscreenElement) {
        document.documentElement.requestFullscreen().catch(function () {});
      }
    }

    function exitZenFullscreen() {
      if (document.fullscreenElement && document.exitFullscreen) {
        document.exitFullscreen().catch(function () {});
      }
      setFullscreenState(false);
    }

    fsBtn.addEventListener("click", function () {
      if (document.body.classList.contains("is-fullscreen") || document.fullscreenElement) {
        exitZenFullscreen();
      } else {
        enterZenFullscreen();
      }
    });
    fsExitBtn.addEventListener("click", exitZenFullscreen);
    document.addEventListener("fullscreenchange", function () {
      if (document.body.classList.contains("is-mindy-fullscreen")) return;
      setFullscreenState(!!document.fullscreenElement);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && document.body.classList.contains("is-fullscreen")) {
        exitZenFullscreen();
      }
    });
  }

  // 3b. Mindy Interactive Lab Fullscreen Mode (active activity + its selector bar only)
  var mindyShell = document.getElementById("mindy-lab");
  var mindyFsBtns = Array.prototype.slice.call(document.querySelectorAll("[data-mindy-fs]"));
  if (mindyShell && mindyFsBtns.length) {
    var mindyIsEn = document.body.getAttribute("data-lang") === "en";
    var mindyEnterLabel = mindyIsEn ? "Fullscreen" : "Pantalla completa";
    var mindyExitLabel = mindyIsEn ? "Exit fullscreen" : "Salir de pantalla completa";

    function syncMindyFsButtons(active) {
      document.body.classList.toggle("is-mindy-fullscreen", active);
      mindyFsBtns.forEach(function (btn) {
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
        btn.setAttribute("title", active ? mindyExitLabel : mindyEnterLabel);
        btn.setAttribute("aria-label", active ? mindyExitLabel : mindyEnterLabel);
      });
    }

    function enterMindyFullscreen() {
      syncMindyFsButtons(true);
      if (document.documentElement.requestFullscreen && !document.fullscreenElement) {
        document.documentElement.requestFullscreen().catch(function () {});
      }
      window.scrollTo(0, 0);
    }

    function exitMindyFullscreen() {
      if (document.fullscreenElement && document.exitFullscreen) {
        document.exitFullscreen().catch(function () {});
      }
      syncMindyFsButtons(false);
    }

    mindyFsBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (document.body.classList.contains("is-mindy-fullscreen") || document.fullscreenElement) {
          exitMindyFullscreen();
        } else {
          enterMindyFullscreen();
        }
      });
    });
    document.addEventListener("fullscreenchange", function () {
      syncMindyFsButtons(!!document.fullscreenElement);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && document.body.classList.contains("is-mindy-fullscreen")) {
        exitMindyFullscreen();
      }
    });
  }

  // 4. Story Audio Player + MediaSession API
  var audio = document.getElementById("story-audio");
  var playBtn = document.getElementById("audio-play-btn");
  var seek = document.getElementById("audio-seek");
  var curEl = document.getElementById("audio-current");
  var durEl = document.getElementById("audio-duration");
  var speedBtn = document.getElementById("audio-speed-btn");
  var readerShell = document.querySelector(".reader-shell");
  var speeds = [0.9, 1, 1.15];
  var speedIdx = 1;

  function fmtTime(sec) {
    if (!isFinite(sec) || sec < 0) return "0:00";
    var m = Math.floor(sec / 60);
    var s = Math.floor(sec % 60);
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  if (audio && playBtn) {
    var iconPlay = playBtn.querySelector(".icon-play");
    var iconPause = playBtn.querySelector(".icon-pause");

    function updatePlayUi(playing) {
      if (iconPlay) iconPlay.hidden = playing;
      if (iconPause) iconPause.hidden = !playing;
      playBtn.setAttribute(
        "aria-label",
        playing ? playBtn.getAttribute("data-label-pause") : playBtn.getAttribute("data-label-play")
      );
      playBtn.classList.toggle("is-playing", playing);
    }

    playBtn.addEventListener("click", function () {
      if (audio.paused) {
        audio.play().catch(function () {});
      } else {
        audio.pause();
      }
    });

    audio.addEventListener("play", function () { updatePlayUi(true); });
    audio.addEventListener("pause", function () { updatePlayUi(false); });
    audio.addEventListener("ended", function () {
      updatePlayUi(false);
      var nextLink = document.getElementById("next-story-link");
      if (nextLink) nextLink.classList.add("is-pulse");
    });

    audio.addEventListener("loadedmetadata", function () {
      if (durEl) durEl.textContent = fmtTime(audio.duration);
    });

    audio.addEventListener("timeupdate", function () {
      if (curEl) curEl.textContent = fmtTime(audio.currentTime);
      if (seek && audio.duration) {
        seek.value = ((audio.currentTime / audio.duration) * 100).toFixed(2);
      }
    });

    if (seek) {
      seek.addEventListener("input", function () {
        if (audio.duration) {
          audio.currentTime = (parseFloat(seek.value) / 100) * audio.duration;
        }
      });
    }

    if (speedBtn) {
      speedBtn.addEventListener("click", function () {
        speedIdx = (speedIdx + 1) % speeds.length;
        audio.playbackRate = speeds[speedIdx];
        speedBtn.textContent = speeds[speedIdx] + "x";
      });
    }

    // MediaSession for lock-screen controls
    if ("mediaSession" in navigator && readerShell) {
      try {
        navigator.mediaSession.metadata = new MediaMetadata({
          title: readerShell.getAttribute("data-story-title") || "",
          artist: "José Ramiro Burgos",
          album: readerShell.getAttribute("data-book-title") || "Editorial Kalpagráfica",
          artwork: [
            { src: readerShell.getAttribute("data-cover") || "/icons/icon-512.png", sizes: "512x512", type: "image/webp" }
          ]
        });
        navigator.mediaSession.setActionHandler("play", function () { audio.play().catch(function () {}); });
        navigator.mediaSession.setActionHandler("pause", function () { audio.pause(); });
      } catch (e) {}
    }
  }

  // 5. Scene Navigation & Active Indicator
  var sceneCards = Array.prototype.slice.call(document.querySelectorAll("[data-scene-index]"));
  var scenePills = Array.prototype.slice.call(document.querySelectorAll("[data-scene-link]"));
  var prevSceneBtn = document.getElementById("scene-prev-btn");
  var nextSceneBtn = document.getElementById("scene-next-btn");
  var currentSceneIdx = 0;

  function highlightPill(idx) {
    currentSceneIdx = Math.max(0, Math.min(sceneCards.length - 1, idx));
    var targetAttr = sceneCards[currentSceneIdx]
      ? sceneCards[currentSceneIdx].getAttribute("data-scene-index")
      : "1";
    scenePills.forEach(function (pill) {
      pill.classList.toggle("is-active", pill.getAttribute("data-scene-link") === targetAttr);
    });
  }

  function scrollToScene(idx) {
    if (!sceneCards.length) return;
    var clamped = Math.max(0, Math.min(sceneCards.length - 1, idx));
    sceneCards[clamped].scrollIntoView({ behavior: "smooth", block: "center" });
    highlightPill(clamped);
  }

  if (sceneCards.length) {
    highlightPill(0);
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            var idx = sceneCards.indexOf(entry.target);
            if (idx !== -1) highlightPill(idx);
          }
        });
      }, { threshold: 0.45 });
      sceneCards.forEach(function (card) { io.observe(card); });
    }
    if (prevSceneBtn) prevSceneBtn.addEventListener("click", function () {
      if (window.PepaGoldPopUpBook) { window.PepaGoldPopUpBook.prev(); return; }
      scrollToScene(currentSceneIdx - 1);
    });
    if (nextSceneBtn) nextSceneBtn.addEventListener("click", function () {
      if (window.PepaGoldPopUpBook) { window.PepaGoldPopUpBook.next(); return; }
      scrollToScene(currentSceneIdx + 1);
    });

    document.addEventListener("keydown", function (e) {
      if (window.PepaGoldPopUpBook) return;
      var tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : "";
      if (tag === "input" || tag === "textarea" || tag === "select") return;
      if (drawer && drawer.classList.contains("is-open")) return;
      if (e.key === "ArrowRight") scrollToScene(currentSceneIdx + 1);
      else if (e.key === "ArrowLeft") scrollToScene(currentSceneIdx - 1);
    });
  }

  // 6. PDF Sample Showcase Lightbox (Zoom full-size with Prev/Next & keyboard arrows)
  var lb = document.getElementById("sample-lightbox");
  var zoomBtns = Array.prototype.slice.call(document.querySelectorAll(".ck-sample-zoom"));
  if (lb && zoomBtns.length) {
    var lbImg = document.getElementById("sample-lb-img");
    var lbTitle = document.getElementById("sample-lb-title");
    var lbCap = document.getElementById("sample-lb-caption");
    var lbPrev = document.getElementById("sample-lb-prev");
    var lbNext = document.getElementById("sample-lb-next");
    var lbClose = document.getElementById("sample-lb-close");
    var lbIdx = 0;

    function showSlide(i) {
      lbIdx = (i + zoomBtns.length) % zoomBtns.length;
      var btn = zoomBtns[lbIdx];
      if (lbImg) {
        lbImg.src = btn.getAttribute("data-zoom-src") || "";
        lbImg.alt = (btn.getAttribute("data-zoom-title") || "") + " — " + (btn.getAttribute("data-zoom-caption") || "");
      }
      if (lbTitle) lbTitle.textContent = btn.getAttribute("data-zoom-title") || "";
      if (lbCap) lbCap.textContent = btn.getAttribute("data-zoom-caption") || "";
    }

    zoomBtns.forEach(function (btn, i) {
      btn.addEventListener("click", function () {
        showSlide(i);
        if (typeof lb.showModal === "function") lb.showModal();
      });
    });

    if (lbPrev) lbPrev.addEventListener("click", function () { showSlide(lbIdx - 1); });
    if (lbNext) lbNext.addEventListener("click", function () { showSlide(lbIdx + 1); });
    if (lbClose) lbClose.addEventListener("click", function () { lb.close(); });
    lb.addEventListener("click", function (e) {
      if (e.target === lb) lb.close();
    });
    document.addEventListener("keydown", function (e) {
      if (!lb.open) return;
      if (e.key === "ArrowRight") showSlide(lbIdx + 1);
      else if (e.key === "ArrowLeft") showSlide(lbIdx - 1);
    });
  }

  // 7. Sticky Bottom Checkout Bar on Sales Pages (appears after scrolling past Hero CTA, hides at footer CTA)
  var stickyBar = document.getElementById("ck-sticky-bar");
  var heroBuyBox = document.getElementById("buy-box");
  var closingCta = document.getElementById("ck-closing-cta");
  if (stickyBar && heroBuyBox && "IntersectionObserver" in window) {
    var heroVisible = true;
    var closingVisible = false;
    function syncSticky() {
      var show = !heroVisible && !closingVisible;
      if (show) {
        stickyBar.hidden = false;
        requestAnimationFrame(function () { stickyBar.classList.add("is-visible"); });
      } else {
        stickyBar.classList.remove("is-visible");
      }
    }
    var stickyIo = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.target === heroBuyBox) heroVisible = entry.isIntersecting;
        else if (entry.target === closingCta) closingVisible = entry.isIntersecting;
      });
      syncSticky();
    }, { threshold: 0.1 });
    stickyIo.observe(heroBuyBox);
    if (closingCta) stickyIo.observe(closingCta);
  }

  // 8. Drawer trigger links ([data-open-drawer]) — keeps crawlable /infantil/ fallback for non-JS crawlers
  var openDrawerLinks = Array.prototype.slice.call(document.querySelectorAll("[data-open-drawer]"));
  openDrawerLinks.forEach(function (el) {
    el.addEventListener("click", function (e) {
      if (drawer && backdrop) {
        e.preventDefault();
        openDrawer();
      }
    });
  });

  // 9. Privacy-first Funnel Attribution for Hotmart (src & sck via sessionStorage, zero cookies / zero pixels)
  try {
    var params = new URLSearchParams(window.location.search);
    var extSrc = params.get("src") || "";
    if (!extSrc) {
      var utmParts = [params.get("utm_source"), params.get("utm_medium"), params.get("utm_campaign")]
        .filter(Boolean)
        .join("-");
      if (utmParts) extSrc = utmParts;
    }
    if (extSrc) {
      sessionStorage.setItem("pg_ext_src", extSrc.replace(/[^a-zA-Z0-9_-]/g, "").slice(0, 64));
    }

    var originLinks = Array.prototype.slice.call(document.querySelectorAll("[data-pg-origin]"));
    originLinks.forEach(function (link) {
      link.addEventListener("click", function () {
        var orig = link.getAttribute("data-pg-origin") || "";
        if (orig) {
          try { sessionStorage.setItem("pg_int_origin", orig.replace(/[^a-zA-Z0-9_-]/g, "").slice(0, 48)); } catch (err) {}
        }
      });
    });

    var checkoutBtns = Array.prototype.slice.call(document.querySelectorAll("a[data-pg-checkout]"));
    if (checkoutBtns.length) {
      var savedSrc = sessionStorage.getItem("pg_ext_src") || "";
      var savedOrigin = sessionStorage.getItem("pg_int_origin") || "";
      checkoutBtns.forEach(function (btn) {
        var baseSck = btn.getAttribute("data-pg-sck") || "checkout";
        var fullSck = savedOrigin ? (baseSck + "__" + savedOrigin) : baseSck;
        var u = new URL(btn.href);
        u.searchParams.set("sck", fullSck.slice(0, 80));
        if (savedSrc) u.searchParams.set("src", savedSrc);
        btn.href = u.toString();
      });
    }
  } catch (e) {}
})();
