/* mindy_lab_en.js — 100% Native English Montessori Phonics Lab (Science of Reading)
 * - ZERO Spanish mixed in. Exact same calm, clutter-free minimalism as the Spanish Lab.
 * - Game 1: Phonics Hands 3D (30 Hands across Pink / Blue / Green Series, single warm skin tone,
 *           wrist-hinge 3D flip + 1-time auto-discovery flip, Sound Buttons, 5 2-sided flip cards below)
 * - Game 2: Phonics Memory (140 Cards, Infinite Pattern back, New Deal + 6 | 12 | 16, non-repeating random)
 * - Game 3: Build the Family (3 Series color pills + pattern buttons + 5-slot row + 9 cards)
 * - Game 4: Flip & Read Deck (140 2-Sided Phonics Cards: Front = Sound Buttons / Magic-e / Heart Words;
 *           Back = Illustration + Elkonin Sound Boxes + Decodable Sentence + Native en-US Audio)
 */
(function () {
  "use strict";

  const root = document.getElementById("mindy-lab");
  if (!root || root.dataset.lang !== "en") return;

  const DECK_URL = root.dataset.deckUrl || "/data/mindy-phonics-en.json?v=9";
  const ASSET_V = "9";
  const RECENT_MEM_KEY = "pg_mindy_recent_mem_en_v1";

  // Fixed single warm hand tone (zero skin-tone selector clutter)
  const WARM_SKIN = {
    fill: "#EAC0A2",
    fill2: "#DFAD8C",
    stroke: "#C99674",
  };

  const SERIES_COLORS = {
    pink: "#E91E63",
    blue: "#1E88E5",
    green: "#2E7D32",
  };

  const MONTESSORI_EN = {
    c: "#D32F2F", // Simple Consonant (Red)
    v: "#1565C0", // Simple Vowel (Blue)
    g: "#2E7D32", // Digraph / Vowel Team / R-Controlled (Green)
    s: "#8A949E", // Silent letter (Gray)
  };

  const SUIT_META = {
    a: "Short A · /æ/",
    e: "Short E · /ɛ/",
    i: "Short I · /ɪ/",
    o: "Short O · /ɒ-ɑ/",
    u: "Short U · /ʌ/",
    long: "Long Vowel",
    heart: "Heart Word",
  };

  const state = {
    data: null,
    activeMode: "manos",
    // Game 1: Phonics Hands
    handSeries: "pink",
    handId: "a-at",
    flipDemoTimer: null,
    // Game 2: Memory
    memPairs: 6,
    memCards: [],
    memFlipped: [],
    memMatched: new Set(),
    memMoves: 0,
    memLocked: false,
    // Game 3: Build the Family
    famSeries: "pink",
    famHandId: "a-at",
    famTargets: [],
    famFound: [],
    famPool: [],
    // Game 4: Flip & Read 140 Deck
    deckSuit: "all",
    deckList: [],
    deckIdx: 0,
  };

  function esc(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function cryptoRandInt(max) {
    if (window.crypto && window.crypto.getRandomValues) {
      const buf = new Uint32Array(1);
      window.crypto.getRandomValues(buf);
      return buf[0] % max;
    }
    return Math.floor(Math.random() * max);
  }

  function shuffle(arr) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = cryptoRandInt(i + 1);
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }

  // --- Neural Studio Audio Player + Soft Marimba Chime ---
  const audioEl = new Audio();
  let audioCtx = null;

  function playChime(type) {
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!audioCtx) audioCtx = new AC();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const now = audioCtx.currentTime;
      const notes = type === "win" ? [523.25, 659.25, 783.99, 1046.5] : type === "match" ? [523.25, 659.25] : [392.0];
      notes.forEach((freq, i) => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = "sine";
        osc.frequency.setValueAtTime(freq, now + i * 0.09);
        gain.gain.setValueAtTime(0.001, now + i * 0.09);
        gain.gain.exponentialRampToValueAtTime(0.075, now + i * 0.09 + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.001, now + i * 0.09 + 0.24);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now + i * 0.09);
        osc.stop(now + i * 0.09 + 0.26);
      });
    } catch (_) {}
  }

  function playAudio(src, fallbackText) {
    audioEl.pause();
    audioEl.src = `${src}?v=${ASSET_V}`;
    audioEl.onerror = () => {
      if (!("speechSynthesis" in window) || !fallbackText) return;
      try {
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(fallbackText);
        u.lang = "en-US";
        u.rate = 0.88;
        window.speechSynthesis.speak(u);
      } catch (_) {}
    };
    audioEl.play().catch(() => {});
  }

  // --- Montessori English Color Tokenizers (Print + Cursive) ---
  function colorizeTokens(tokens) {
    return tokens
      .map(([txt, type]) => {
        const cls = type === "v" ? "m-v" : type === "g" ? "m-g" : type === "s" ? "m-s" : "m-c";
        return `<span class="${cls}">${esc(txt)}</span>`;
      })
      .join("");
  }

  function renderTokensBothScripts(tokens, extraClass = "") {
    const html = colorizeTokens(tokens);
    const cls = extraClass ? ` ${extraClass}` : "";
    return `<span class="m-word m-print${cls}">${html}</span><span class="m-word m-cursive${cls}">${html}</span>`;
  }

  function renderVisualArt(item, sizeClass = "") {
    if (item.photo_img) {
      return `<img class="en-art-photo ${sizeClass}" src="${item.photo_img}?v=${ASSET_V}" alt="${esc(item.w)}" width="240" height="210" loading="lazy">`;
    }
    return `<span class="en-art-emoji ${sizeClass}" role="img" aria-label="${esc(item.w)}">${item.icon}</span>`;
  }

  // =========================================================================
  // SVG HAND GEOMETRY (Single Warm Skin Tone, Front = Decoding, Back = Self-Check)
  // =========================================================================
  const FINGERS = [
    { bx: 134, by: 308, tx: 54, ty: 218, hw: 23, ang: -41.6, wordAngA: 48.4, wordAngB: -48.4 },
    { bx: 166, by: 228, tx: 116, ty: 86, hw: 21, ang: -19.4, wordAngA: 70.6, wordAngB: -70.6 },
    { bx: 232, by: 210, tx: 228, ty: 56, hw: 22, ang: -1.5, wordAngA: -91.5, wordAngB: -88.5 },
    { bx: 294, by: 222, tx: 334, ty: 82, hw: 21, ang: 15.9, wordAngA: -74.1, wordAngB: 74.1 },
    { bx: 338, by: 266, tx: 418, ty: 160, hw: 19, ang: 37.0, wordAngA: -53.0, wordAngB: 53.0 },
  ];

  function buildOpenHandPath(pad = 0) {
    function fingerPts(f) {
      const dx = f.tx - f.bx;
      const dy = f.ty - f.by;
      const len = Math.hypot(dx, dy);
      const ux = dx / len;
      const uy = dy / len;
      const nx = -uy;
      const ny = ux;
      const w = f.hw + pad;
      const tx = f.tx + ux * pad;
      const ty = f.ty + uy * pad;
      const blx = f.bx - nx * w;
      const bly = f.by - ny * w;
      const tlx = tx - nx * w;
      const tly = ty - ny * w;
      const trx = tx + nx * w;
      const try_ = ty + ny * w;
      const brx = f.bx + nx * w;
      const bry = f.by + ny * w;
      const cap = w * 1.18;
      return {
        blx, bly, tlx, tly, trx, try_, brx, bry,
        c1x: tlx + ux * cap, c1y: tly + uy * cap,
        c2x: trx + ux * cap, c2y: try_ + uy * cap,
      };
    }

    const pts = FINGERS.map(fingerPts);
    const wl = 164 - pad;
    const wr = 316 + pad;
    const segs = [
      `M ${wl.toFixed(1)},430`,
      `C ${(156 - pad).toFixed(1)},392 ${(142 - pad).toFixed(1)},362 ${pts[0].blx.toFixed(1)},${pts[0].bly.toFixed(1)}`,
    ];
    pts.forEach((p, idx) => {
      segs.push(`L ${p.tlx.toFixed(1)},${p.tly.toFixed(1)}`);
      segs.push(`C ${p.c1x.toFixed(1)},${p.c1y.toFixed(1)} ${p.c2x.toFixed(1)},${p.c2y.toFixed(1)} ${p.trx.toFixed(1)},${p.try_.toFixed(1)}`);
      segs.push(`L ${p.brx.toFixed(1)},${p.bry.toFixed(1)}`);
      if (idx < pts.length - 1) {
        const next = pts[idx + 1];
        const mx = (p.brx + next.blx) / 2;
        const my = (p.bry + next.bly) / 2 + (idx === 0 ? 12 : 8);
        segs.push(`Q ${mx.toFixed(1)},${my.toFixed(1)} ${next.blx.toFixed(1)},${next.bly.toFixed(1)}`);
      }
    });
    segs.push(`C ${(342 + pad).toFixed(1)},346 ${(326 + pad).toFixed(1)},390 ${wr.toFixed(1)},430 Z`);
    return segs.join(" ");
  }

  function renderWordSVG(tokens, x, y, rotDeg, showButtons) {
    const totalChars = tokens.reduce((acc, t) => acc + t[0].length, 0);
    const fontSize = totalChars >= 6 ? 17 : 20;
    const charW = fontSize * 0.6;
    const totalW = totalChars * charW;
    let cursor = -totalW / 2;
    const letters = [];
    const btns = [];

    tokens.forEach(([txt, type, btn]) => {
      const w = txt.length * charW;
      const cx = cursor + w / 2;
      const color = MONTESSORI_EN[type] || "#1A1C1E";
      letters.push(`<text x="${cx.toFixed(1)}" y="5" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="${fontSize}" fill="${color}">${esc(txt)}</text>`);
      if (showButtons && btn !== "none") {
        if (btn === "dot") {
          btns.push(`<circle cx="${cx.toFixed(1)}" cy="13.5" r="2.7" fill="${color}" />`);
        } else if (btn === "dash") {
          const dw = Math.max(12, w * 0.82);
          btns.push(`<line x1="${(cx - dw / 2).toFixed(1)}" y1="13.5" x2="${(cx + dw / 2).toFixed(1)}" y2="13.5" stroke="${color}" stroke-width="3.2" stroke-linecap="round" />`);
        }
      }
      cursor += w;
    });

    return `
      <g transform="translate(${x.toFixed(1)}, ${y.toFixed(1)}) rotate(${rotDeg.toFixed(1)})">
        <rect x="${(-totalW / 2 - 6).toFixed(1)}" y="${(-fontSize + 3).toFixed(1)}" width="${(totalW + 12).toFixed(1)}" height="${(fontSize + (showButtons ? 15 : 8)).toFixed(1)}" rx="6" fill="rgba(255,255,255,0.74)" />
        ${letters.join("")}
        ${btns.join("")}
      </g>`;
  }

  function renderPalmSVG(hand, x, y, includeSent) {
    const fullTxt = hand.palmTok.map((t) => t[0]).join("");
    const fontSize = fullTxt.length >= 5 ? 42 : fullTxt.length >= 4 ? 48 : 56;
    const tspans = hand.palmTok
      .map(([txt, type]) => `<tspan fill="${MONTESSORI_EN[type] || "#1A1C1E"}">${esc(txt)}</tspan>`)
      .join("");
    return `
      <g transform="translate(${x}, ${y})">
        <text x="0" y="6" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="${fontSize}">${tspans}</text>
        <text x="0" y="30" text-anchor="middle" font-family="Inter, sans-serif" font-weight="700" font-size="13" fill="#4B5563">${esc(hand.ipa)}</text>
        ${includeSent ? `<text x="0" y="54" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="11.5" fill="#1F2937">${esc(hand.sent)}</text>` : ""}
      </g>`;
  }

  function buildHandFrontSVG(hand) {
    const borderColor = SERIES_COLORS[hand.series] || "#E91E63";
    const handPath = buildOpenHandPath(0);
    const cutPath = buildOpenHandPath(11);
    const uid = `f-${hand.id}`;
    const fingersSvg = hand.fingers
      .map((fg, i) => {
        const g = FINGERS[i];
        const wx = g.bx + (g.tx - g.bx) * 0.4;
        const wy = g.by + (g.ty - g.by) * 0.4;
        const px = g.bx + (g.tx - g.bx) * 0.94;
        const py = g.by + (g.ty - g.by) * 0.94;
        const tabColor = MONTESSORI_EN[fg.tabT] || "#D32F2F";
        const tabFs = fg.tab.length >= 4 ? 14 : fg.tab.length === 3 ? 17 : 21;
        return `
          <g class="en-finger-hit" data-word-audio="${esc(fg.audio)}" data-word="${esc(fg.w)}">
            ${renderWordSVG(fg.tok, wx, wy, g.wordAngA, true)}
            <g transform="translate(${px.toFixed(1)}, ${py.toFixed(1)}) rotate(${g.ang.toFixed(1)})">
              <rect x="-23" y="-24" width="46" height="44" rx="11" fill="#FFFFFF" stroke="${borderColor}" stroke-width="2.2" />
              <text x="0" y="6" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="${tabFs}" fill="${tabColor}">${esc(fg.tab)}</text>
            </g>
          </g>`;
      })
      .join("");

    return `
      <svg class="en-hand-svg" viewBox="0 0 480 445" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Phonics Hand ${esc(hand.palm)} front">
        <defs>
          <linearGradient id="skin-${uid}" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="${WARM_SKIN.fill}" />
            <stop offset="100%" stop-color="${WARM_SKIN.fill2}" />
          </linearGradient>
        </defs>
        <path d="${cutPath}" fill="none" stroke="${borderColor}" stroke-width="2.2" stroke-dasharray="6 5" opacity="0.82" />
        <path d="${handPath}" fill="url(#skin-${uid})" stroke="${WARM_SKIN.stroke}" stroke-width="1.5" />
        ${renderPalmSVG(hand, 238, 336, false)}
        ${fingersSvg}
      </svg>`;
  }

  function buildHandBackSVG(hand) {
    const borderColor = SERIES_COLORS[hand.series] || "#E91E63";
    const handPath = buildOpenHandPath(0);
    const cutPath = buildOpenHandPath(11);
    const uid = `b-${hand.id}`;
    const fingersSvg = hand.fingers
      .map((fg, i) => {
        const g = FINGERS[i];
        const wx = 480 - (g.bx + (g.tx - g.bx) * 0.4);
        const wy = g.by + (g.ty - g.by) * 0.4;
        const px = 480 - (g.bx + (g.tx - g.bx) * 0.94);
        const py = g.by + (g.ty - g.by) * 0.94;
        return `
          <g class="en-finger-hit" data-word-audio="${esc(fg.audio)}" data-word="${esc(fg.w)}">
            ${renderWordSVG(fg.tok, wx, wy, g.wordAngB, false)}
            <g transform="translate(${px.toFixed(1)}, ${py.toFixed(1)}) rotate(${(-g.ang).toFixed(1)})">
              <rect x="-25" y="-25" width="50" height="48" rx="11" fill="#FFFFFF" stroke="${borderColor}" stroke-width="2.2" />
              <text x="0" y="10" text-anchor="middle" font-size="27">${fg.icon}</text>
            </g>
          </g>`;
      })
      .join("");

    return `
      <svg class="en-hand-svg" viewBox="0 0 480 445" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Phonics Hand ${esc(hand.palm)} back">
        <defs>
          <linearGradient id="skin-${uid}" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="${WARM_SKIN.fill}" />
            <stop offset="100%" stop-color="${WARM_SKIN.fill2}" />
          </linearGradient>
        </defs>
        <g transform="translate(480,0) scale(-1,1)">
          <path d="${cutPath}" fill="none" stroke="${borderColor}" stroke-width="2.2" stroke-dasharray="6 5" opacity="0.82" />
          <path d="${handPath}" fill="url(#skin-${uid})" stroke="${WARM_SKIN.stroke}" stroke-width="1.5" />
        </g>
        ${renderPalmSVG(hand, 242, 336, true)}
        ${fingersSvg}
      </svg>`;
  }

  // =========================================================================
  // GAME 1: PHONICS HANDS 3D
  // =========================================================================
  function handsBySeries(series) {
    return state.data.hands.filter((h) => h.series === series);
  }

  function currentHand() {
    return state.data.hands.find((h) => h.id === state.handId) || state.data.hands[0];
  }

  function triggerHandAutoFlip() {
    const scene = document.getElementById("en-fold-hand-scene");
    if (!scene) return;
    clearTimeout(state.flipDemoTimer);
    scene.classList.remove("is-flipped");
    state.flipDemoTimer = setTimeout(() => {
      scene.classList.add("is-flipped");
      state.flipDemoTimer = setTimeout(() => {
        scene.classList.remove("is-flipped");
      }, 820);
    }, 260);
  }

  function renderPatternBar(barId, series, activeId, onPick) {
    const bar = document.getElementById(barId);
    if (!bar) return;
    const list = handsBySeries(series);
    bar.innerHTML = list
      .map(
        (h) => `
        <button type="button" class="az-key en-pat-key is-${series}${h.id === activeId ? " is-active" : ""}" data-hid="${h.id}" role="option" aria-selected="${h.id === activeId}">
          ${esc(h.palm)}
        </button>`
      )
      .join("");
    bar.querySelectorAll(".az-key").forEach((b) => {
      b.addEventListener("click", () => onPick(b.dataset.hid));
    });
  }

  function renderHandsStage(playEntryAudio, runAutoFlip) {
    const hand = currentHand();
    state.handSeries = hand.series;

    document.querySelectorAll("#en-hands-series .series-pill").forEach((b) => {
      b.classList.toggle("is-active", b.dataset.series === state.handSeries);
    });
    renderPatternBar("en-hands-patterns", state.handSeries, state.handId, (hid) => {
      state.handId = hid;
      renderHandsStage(true, true);
    });

    // Header: Big tappable rime/digraph + 5 word chips (Print + Cursive Montessori)
    const hdr = document.getElementById("en-hand-header");
    hdr.innerHTML = `
      <button type="button" class="manos-big-letters-btn" id="en-hand-rime-btn" title="Tap to hear sound">
        ${renderTokensBothScripts(hand.palmTok, "is-xl")}
      </button>
      <div class="manos-syl-row">
        ${hand.fingers
          .map(
            (fg) =>
              `<button type="button" class="syl-chip en-word-chip" data-audio="${esc(fg.audio)}" data-word="${esc(fg.w)}">${renderTokensBothScripts(fg.tok, "is-syl")}</button>`
          )
          .join("")}
      </div>
    `;
    document.getElementById("en-hand-rime-btn").addEventListener("click", () => {
      playAudio(hand.audio_rime, hand.palm.replace("-", ""));
    });
    hdr.querySelectorAll(".en-word-chip").forEach((ch) => {
      ch.addEventListener("click", () => {
        playAudio(ch.dataset.audio, ch.dataset.word);
      });
    });

    // 3D Warm Hand SVG Front + Back
    const frontEl = document.getElementById("en-hand-front-svg");
    const backEl = document.getElementById("en-hand-back-svg");
    frontEl.innerHTML = buildHandFrontSVG(hand);
    backEl.innerHTML = buildHandBackSVG(hand);

    if (runAutoFlip) {
      triggerHandAutoFlip();
    } else {
      clearTimeout(state.flipDemoTimer);
      document.getElementById("en-fold-hand-scene").classList.remove("is-flipped");
    }

    // 5 Interactive 2-Sided 3D Flip Word Cards below the hand!
    const grid = document.getElementById("en-hand-words-grid");
    grid.innerHTML = hand.fingers
      .map(
        (fg, idx) => `
        <button type="button" class="manos-word-card is-flippable is-series-${hand.series}" data-fidx="${idx}" aria-label="${esc(fg.w)}">
          <span class="mwc-inner">
            <span class="mwc-face mwc-front">
              <span class="mw-labels is-big-front">${renderTokensBothScripts(fg.tok)}</span>
              <span class="en-mini-dots">${renderSoundDotsInline(fg.tok)}</span>
              <span class="mwc-cue">↻</span>
            </span>
            <span class="mwc-face mwc-back">
              ${renderVisualArt(fg, "is-mini")}
              <span class="mw-labels">${renderTokensBothScripts(fg.tok)}</span>
            </span>
          </span>
        </button>`
      )
      .join("");

    grid.querySelectorAll(".manos-word-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const fg = hand.fingers[parseInt(btn.dataset.fidx, 10)];
        if (!fg) return;
        btn.classList.toggle("is-flipped");
        playAudio(fg.audio, fg.w);
      });
    });

    if (playEntryAudio) {
      playAudio(hand.audio_rime, hand.palm.replace("-", ""));
    }
  }

  function renderSoundDotsInline(tok) {
    return tok
      .filter((t) => t[2] && t[2] !== "none")
      .map(([, type, btn]) => {
        const cls = type === "v" ? "is-v" : type === "g" ? "is-g" : "is-c";
        return btn === "dash"
          ? `<span class="en-sb-dash ${cls}"></span>`
          : `<span class="en-sb-dot ${cls}"></span>`;
      })
      .join("");
  }

  // =========================================================================
  // GAME 2: PHONICS MEMORY (140 Cards, Infinite Pattern, 6 | 12 | 16, non-repeating)
  // =========================================================================
  function getRecentMemIds() {
    try {
      const arr = JSON.parse(localStorage.getItem(RECENT_MEM_KEY) || "[]");
      return Array.isArray(arr) ? arr : [];
    } catch (_) {
      return [];
    }
  }

  function saveRecentMemIds(ids) {
    try {
      const merged = [...ids, ...getRecentMemIds().filter((id) => !ids.includes(id))].slice(0, 48);
      localStorage.setItem(RECENT_MEM_KEY, JSON.stringify(merged));
    } catch (_) {}
  }

  function startMemoryGame() {
    const pairs = state.memPairs;
    // Exclude abstract Heart Words from visual memory so every card is concrete & memorable
    const pool = state.data.cards.filter((c) => c.suit !== "heart");
    const recent = new Set(getRecentMemIds());
    const fresh = shuffle(pool.filter((c) => !recent.has(c.id)));
    const fallback = shuffle(pool.filter((c) => recent.has(c.id)));
    const chosen = [...fresh, ...fallback].slice(0, pairs);
    saveRecentMemIds(chosen.map((c) => c.id));

    const deck = [];
    chosen.forEach((c) => {
      deck.push({ uid: `${c.id}-a`, pairId: c.id, card: c });
      deck.push({ uid: `${c.id}-b`, pairId: c.id, card: c });
    });

    state.memCards = shuffle(deck);
    state.memFlipped = [];
    state.memMatched = new Set();
    state.memMoves = 0;
    state.memLocked = false;
    document.getElementById("en-mem-win").hidden = true;
    renderMemoryBoard(pairs);
  }

  function renderMemoryBoard(totalPairs) {
    const grid = document.getElementById("en-mem-grid");
    grid.className = `mem-grid is-pairs-${totalPairs}`;
    document.getElementById("en-mem-pairs-stat").textContent = `${state.memMatched.size} / ${totalPairs}`;
    document.getElementById("en-mem-moves-stat").textContent = `${state.memMoves} turns`;

    grid.innerHTML = state.memCards
      .map((item, idx) => {
        const isMatched = state.memMatched.has(item.pairId);
        const isFlipped = isMatched || state.memFlipped.includes(idx);
        const c = item.card;
        return `
          <button type="button"
                  class="mem-card${isFlipped ? " is-flipped" : ""}${isMatched ? " is-matched" : ""}"
                  data-idx="${idx}"
                  aria-label="${isFlipped ? esc(c.w) : "Phonics card"}">
            <span class="mem-card-inner">
              <span class="mem-face mem-back">
                <img src="${state.data.back_img}" alt="Infinite Pattern" width="320" height="522">
              </span>
              <span class="mem-face mem-front">
                <span class="mem-clean-front en-suit-${c.suit}">
                  ${renderVisualArt(c, "is-mem")}
                  <span class="mcf-words">${renderSimpleEnWord(c.w)}</span>
                </span>
              </span>
            </span>
          </button>`;
      })
      .join("");

    grid.querySelectorAll(".mem-card").forEach((btn) => {
      btn.addEventListener("click", () => onMemoryFlip(parseInt(btn.dataset.idx, 10), totalPairs));
    });
  }

  function renderSimpleEnWord(word) {
    const vowels = /[aeiou]/i;
    const html = Array.from(word)
      .map((ch) => (vowels.test(ch) ? `<span class="m-v">${esc(ch)}</span>` : `<span class="m-c">${esc(ch)}</span>`))
      .join("");
    return `<span class="m-word m-print">${html}</span><span class="m-word m-cursive">${html}</span>`;
  }

  function onMemoryFlip(idx, totalPairs) {
    if (state.memLocked) return;
    const item = state.memCards[idx];
    if (!item || state.memMatched.has(item.pairId) || state.memFlipped.includes(idx)) return;

    state.memFlipped.push(idx);
    playAudio(item.card.audio_word, item.card.w);
    const btn = document.querySelector(`#en-mem-grid .mem-card[data-idx="${idx}"]`);
    if (btn) btn.classList.add("is-flipped");

    if (state.memFlipped.length === 2) {
      state.memLocked = true;
      state.memMoves += 1;
      document.getElementById("en-mem-moves-stat").textContent = `${state.memMoves} turns`;
      const [i1, i2] = state.memFlipped;
      const c1 = state.memCards[i1];
      const c2 = state.memCards[i2];

      if (c1.pairId === c2.pairId) {
        state.memMatched.add(c1.pairId);
        state.memFlipped = [];
        state.memLocked = false;
        playChime(state.memMatched.size === totalPairs ? "win" : "match");
        document.getElementById("en-mem-pairs-stat").textContent = `${state.memMatched.size} / ${totalPairs}`;
        document.querySelectorAll(`#en-mem-grid .mem-card[data-idx="${i1}"], #en-mem-grid .mem-card[data-idx="${i2}"]`).forEach((el) => {
          el.classList.add("is-matched");
        });
        if (state.memMatched.size === totalPairs) {
          const winEl = document.getElementById("en-mem-win");
          winEl.hidden = false;
          winEl.innerHTML = `<strong>Great job!</strong> You matched all ${totalPairs} pairs in ${state.memMoves} turns.`;
        }
      } else {
        setTimeout(() => {
          state.memFlipped = [];
          state.memLocked = false;
          document.querySelectorAll(`#en-mem-grid .mem-card[data-idx="${i1}"], #en-mem-grid .mem-card[data-idx="${i2}"]`).forEach((el) => {
            el.classList.remove("is-flipped");
          });
        }, 780);
      }
    }
  }

  // =========================================================================
  // GAME 3: BUILD THE FAMILY (5 Rhyming Cards Row)
  // =========================================================================
  function startFamilyGame(handId, shouldSpeak) {
    const hand = state.data.hands.find((h) => h.id === handId) || state.data.hands[0];
    state.famHandId = hand.id;
    state.famSeries = hand.series;
    state.famTargets = hand.fingers.map((fg, i) => ({ ...fg, fid: `${hand.id}-${i}`, isTarget: true }));
    state.famFound = [];

    // 4 distractors from OTHER hands
    const otherFingers = [];
    state.data.hands.forEach((h) => {
      if (h.id !== hand.id) {
        h.fingers.forEach((fg, i) => otherFingers.push({ ...fg, fid: `${h.id}-${i}`, isTarget: false }));
      }
    });
    const distractors = shuffle(otherFingers).slice(0, 4);
    state.famPool = shuffle([...state.famTargets, ...distractors]);

    document.querySelectorAll("#en-fam-series .series-pill").forEach((b) => {
      b.classList.toggle("is-active", b.dataset.series === state.famSeries);
    });
    renderPatternBar("en-fam-patterns", state.famSeries, state.famHandId, (hid) => {
      startFamilyGame(hid, true);
    });

    document.getElementById("en-fam-win").hidden = true;
    renderFamilyBoard(hand);
    if (shouldSpeak) {
      playAudio(hand.audio_rime, hand.palm.replace("-", ""));
    }
  }

  function renderFamilyBoard(hand) {
    document.getElementById("en-fam-progress").textContent = `${state.famFound.length} / 5`;

    const slotsEl = document.getElementById("en-fam-slots");
    slotsEl.innerHTML =
      `<button type="button" class="dedos-target-badge is-series-${hand.series}" id="en-fam-target-btn" title="Tap to hear sound">
        ${renderTokensBothScripts(hand.palmTok)}
      </button>` +
      Array.from({ length: 5 }, (_, i) => {
        const f = state.famFound[i];
        return f
          ? `<div class="dedos-slot is-filled">${renderVisualArt(f, "is-slot")}<span>${esc(f.w)}</span></div>`
          : `<div class="dedos-slot">${i + 1}</div>`;
      }).join("");

    document.getElementById("en-fam-target-btn").addEventListener("click", () => {
      playAudio(hand.audio_rime, hand.palm.replace("-", ""));
    });

    const foundIds = new Set(state.famFound.map((x) => x.fid));
    const poolEl = document.getElementById("en-fam-pool");
    poolEl.innerHTML = state.famPool
      .map((item) => {
        const done = foundIds.has(item.fid);
        return `
          <button type="button" class="dedos-card${done ? " is-picked" : ""}" data-fid="${item.fid}" ${done ? "disabled" : ""}>
            ${renderVisualArt(item, "is-pool")}
            <span class="dc-word">${renderTokensBothScripts(item.tok)}</span>
          </button>`;
      })
      .join("");

    poolEl.querySelectorAll(".dedos-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const item = state.famPool.find((x) => x.fid === btn.dataset.fid);
        if (!item) return;
        playAudio(item.audio, item.w);
        if (item.isTarget) {
          state.famFound.push(item);
          const rem = 5 - state.famFound.length;
          playChime(rem === 0 ? "win" : "match");
          renderFamilyBoard(hand);
          if (rem === 0) {
            const winEl = document.getElementById("en-fam-win");
            winEl.hidden = false;
            winEl.innerHTML = `<strong>Family complete!</strong> You built all 5 words in <strong>${esc(hand.palm)}</strong>.`;
          }
        } else {
          btn.classList.add("is-nudge");
          setTimeout(() => btn.classList.remove("is-nudge"), 480);
        }
      });
    });
  }

  // =========================================================================
  // GAME 4: FLIP & READ DECK (140 2-Sided Phonics Cards)
  // =========================================================================
  function countPhonemes(graphemes) {
    let total = 0;
    graphemes.forEach(([txt, type]) => {
      if (type === "vce") total += 2;
      else if (txt === "one") total += 3;
      else total += 1;
    });
    return total;
  }

  function renderPhonicsGraphemes(graphemes, suit) {
    return graphemes
      .map(([txt, type, isRime]) => {
        if (type === "vce") {
          const [v, c, e] = txt.split("_");
          const stroke = suit === "long" ? "#00838F" : "#1A73E8";
          return `
            <span class="en-vce-group">
              <span class="en-vce-row">
                <span class="en-g-unit is-rime"><span class="en-g-ltr">${esc(v)}</span><span class="en-sb-slot"></span></span>
                <span class="en-g-unit is-rime"><span class="en-g-ltr">${esc(c)}</span><span class="en-sb-slot"><span class="sb-dot"></span></span></span>
                <span class="en-g-unit is-rime"><span class="en-g-ltr is-silent">${esc(e)}</span><span class="en-sb-slot"></span></span>
              </span>
              <span class="en-vce-arc">
                <svg viewBox="0 0 100 18"><path d="M 8 2 Q 50 22 92 2" fill="none" stroke="${stroke}" stroke-width="4.5" stroke-linecap="round"/></svg>
              </span>
            </span>`;
        }
        const unitCls = type === "heart" ? "is-heart" : isRime ? "is-rime" : "";
        const btnHtml =
          type === "dot"
            ? '<span class="sb-dot"></span>'
            : type === "dash"
            ? '<span class="sb-dash"></span>'
            : '<span class="sb-heart">♥</span>';
        return `
          <span class="en-g-unit ${unitCls}">
            <span class="en-g-ltr">${esc(txt)}</span>
            <span class="en-sb-slot">${btnHtml}</span>
          </span>`;
      })
      .join("");
  }

  function applyDeckSuit(suitVal, shouldSpeak) {
    state.deckSuit = suitVal;
    document.querySelectorAll("#en-deck-suits .suit-pill").forEach((b) => {
      b.classList.toggle("is-active", b.dataset.suit === suitVal);
    });
    state.deckList = suitVal === "all" ? state.data.cards.slice() : state.data.cards.filter((c) => c.suit === suitVal);
    state.deckIdx = 0;
    renderDeckCard(shouldSpeak);
  }

  function renderDeckCard(shouldSpeak) {
    if (!state.deckList.length) return;
    const c = state.deckList[state.deckIdx];
    const scene = document.getElementById("en-deck-card");
    scene.className = `flip-flashcard-scene en-phonics-card-scene en-suit-${c.suit}`;
    document.getElementById("en-deck-counter").textContent = `${state.deckIdx + 1} / ${state.deckList.length}`;

    const phonemeCount = countPhonemes(c.g);
    const elkoninHtml = Array.from({ length: phonemeCount }, (_, i) => `<span class="en-elk-box">${i + 1}</span>`).join("");
    const hintText = c.suit === "heart" ? "Sound out · Learn ♥ part by heart" : "Tap each sound · Blend to read";

    const frontEl = document.getElementById("en-deck-front");
    frontEl.innerHTML = `
      <div class="en-pc-top">
        <span class="en-fam-badge">${esc(c.fam)}</span>
        <span class="en-lvl-pill">${esc(c.lvl)}</span>
      </div>
      <div class="en-pc-stage">
        <div class="en-phonics-word${c.w.length >= 5 ? " is-compact" : ""}">
          ${renderPhonicsGraphemes(c.g, c.suit)}
        </div>
        <div class="en-pc-cursive">${esc(c.w)}</div>
        <div class="en-pc-hint">${hintText}</div>
      </div>
      <div class="en-pc-bottom">
        <button type="button" class="btn-ghost btn-sm en-speak-word-btn">🔊 Word</button>
        <span class="flip-hint-pill">${SUIT_META[c.suit]} · ↻ Flip</span>
      </div>
    `;

    const backEl = document.getElementById("en-deck-back");
    backEl.innerHTML = `
      <div class="en-pc-top">
        <span class="en-fam-badge">${esc(c.fam)}</span>
        <span class="en-lvl-pill">Check &amp; Read</span>
      </div>
      <div class="en-pc-back-body">
        <div class="en-pc-art">${renderVisualArt(c, "is-deck")}</div>
        <div class="en-pc-back-word">${esc(c.w)}</div>
        <div class="en-elkonin-wrap">
          <span class="en-elkonin-lbl">Tap &amp; Spell (${phonemeCount} ${phonemeCount === 1 ? "sound" : "sounds"})</span>
          <div class="en-elkonin-boxes">${elkoninHtml}</div>
        </div>
        <div class="en-sentence-box">${c.s}</div>
      </div>
      <div class="en-pc-bottom">
        <button type="button" class="btn-solid btn-sm en-speak-sent-btn">🔊 Sentence</button>
        <span class="flip-hint-pill">↺ Front</span>
      </div>
    `;

    frontEl.querySelector(".en-speak-word-btn").addEventListener("click", (e) => {
      e.stopPropagation();
      playAudio(c.audio_word, c.w);
    });
    backEl.querySelector(".en-speak-sent-btn").addEventListener("click", (e) => {
      e.stopPropagation();
      playAudio(c.audio_sent, c.s.replace(/<[^>]+>/g, ""));
    });

    if (shouldSpeak) {
      playAudio(c.audio_word, c.w);
    }
  }

  // =========================================================================
  // TABS & EVENTS
  // =========================================================================
  function switchMode(mode) {
    if (!["manos", "memoria", "dedos", "murales"].includes(mode)) return;
    state.activeMode = mode;
    document.querySelectorAll(".mindy-tab").forEach((t) => {
      const active = t.dataset.mode === mode;
      t.classList.toggle("is-active", active);
      t.setAttribute("aria-selected", String(active));
    });
    document.querySelectorAll(".mindy-panel").forEach((p) => {
      const active = p.id === `panel-${mode}`;
      p.classList.toggle("is-active", active);
      p.hidden = !active;
    });
  }

  function bindEvents() {
    document.querySelectorAll(".mindy-tab").forEach((tab) => {
      tab.addEventListener("click", () => switchMode(tab.dataset.mode));
    });

    // Game 1: Series buttons + 3D Hand wrist-flip + prev/next
    document.querySelectorAll("#en-hands-series .series-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        const list = handsBySeries(btn.dataset.series);
        if (list.length) {
          state.handId = list[0].id;
          renderHandsStage(true, true);
        }
      });
    });

    const flipHand = () => {
      clearTimeout(state.flipDemoTimer);
      const scene = document.getElementById("en-fold-hand-scene");
      const nowBack = scene.classList.toggle("is-flipped");
      const hand = currentHand();
      if (nowBack) {
        playAudio(hand.audio_hand, hand.fingers.map((f) => f.w).join(", "));
      } else {
        playAudio(hand.audio_rime, hand.palm.replace("-", ""));
      }
    };
    const handScene = document.getElementById("en-fold-hand-scene");
    handScene.addEventListener("click", (e) => {
      const hit = e.target.closest(".en-finger-hit");
      if (hit && hit.dataset.wordAudio) {
        e.stopPropagation();
        playAudio(hit.dataset.wordAudio, hit.dataset.word);
        return;
      }
      flipHand();
    });
    handScene.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        flipHand();
      }
    });

    const stepHand = (delta) => {
      const idx = state.data.hands.findIndex((h) => h.id === state.handId);
      const next = state.data.hands[(idx + delta + state.data.hands.length) % state.data.hands.length];
      state.handId = next.id;
      renderHandsStage(true, true);
    };
    document.getElementById("en-hand-prev").addEventListener("click", () => stepHand(-1));
    document.getElementById("en-hand-next").addEventListener("click", () => stepHand(1));

    // Game 2: Memory 6 | 12 | 16 + New Deal
    document.querySelectorAll("#en-mem-size-seg .mc-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.memPairs = parseInt(btn.dataset.memPairs, 10) || 6;
        document.querySelectorAll("#en-mem-size-seg .mc-btn").forEach((b) => b.classList.toggle("is-active", b === btn));
        startMemoryGame();
      });
    });
    document.getElementById("en-mem-restart").addEventListener("click", startMemoryGame);

    // Game 3: Build the Family
    document.querySelectorAll("#en-fam-series .series-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        const list = handsBySeries(btn.dataset.series);
        if (list.length) startFamilyGame(list[0].id, true);
      });
    });
    document.getElementById("en-fam-random").addEventListener("click", () => {
      const others = state.data.hands.filter((h) => h.id !== state.famHandId);
      const pick = others[cryptoRandInt(others.length)];
      startFamilyGame(pick.id, true);
    });

    // Game 4: Flip & Read 140 Deck
    document.querySelectorAll("#en-deck-suits .suit-pill").forEach((btn) => {
      btn.addEventListener("click", () => applyDeckSuit(btn.dataset.suit, true));
    });
    document.getElementById("en-deck-shuffle").addEventListener("click", () => {
      state.deckList = shuffle(state.deckList);
      state.deckIdx = 0;
      renderDeckCard(true);
    });
    document.getElementById("en-deck-prev").addEventListener("click", () => {
      state.deckIdx = (state.deckIdx - 1 + state.deckList.length) % state.deckList.length;
      renderDeckCard(true);
    });
    document.getElementById("en-deck-next").addEventListener("click", () => {
      state.deckIdx = (state.deckIdx + 1) % state.deckList.length;
      renderDeckCard(true);
    });

    const flipDeckCard = () => {
      const scene = document.getElementById("en-deck-card");
      const nowBack = scene.classList.toggle("is-flipped");
      const c = state.deckList[state.deckIdx];
      if (!c) return;
      if (nowBack) {
        playAudio(c.audio_sent, c.s.replace(/<[^>]+>/g, ""));
      } else {
        playAudio(c.audio_word, c.w);
      }
    };
    const deckScene = document.getElementById("en-deck-card");
    deckScene.addEventListener("click", (e) => {
      if (e.target.closest("button")) return;
      flipDeckCard();
    });
    deckScene.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        flipDeckCard();
      }
    });

    const applyHash = () => {
      const h = (window.location.hash || "").replace("#", "").trim().toLowerCase();
      if (["manos", "memoria", "dedos", "murales"].includes(h)) switchMode(h);
    };
    window.addEventListener("hashchange", applyHash);
    applyHash();
  }

  const initialHash = (window.location.hash || "").replace("#", "").trim().toLowerCase();
  if (["manos", "memoria", "dedos", "murales"].includes(initialHash)) {
    switchMode(initialHash);
  }

  fetch(DECK_URL)
    .then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    })
    .then((data) => {
      state.data = data;
      renderHandsStage(false, true);
      startMemoryGame();
      startFamilyGame("a-at", false);
      applyDeckSuit("all", false);
      bindEvents();
    })
    .catch((err) => {
      console.error("[mindy-lab-en] Failed to load English Phonics dataset:", err);
    });
})();
