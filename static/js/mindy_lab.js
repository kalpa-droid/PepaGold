/* mindy_lab.js — Aprende Jugando: 4 Clean Montessori Games (Spanish 1-3 + Learn English 4)
 * - Always renders Print (Andika) + Cursive (Playwrite ES) with Montessori blue vowels / red consonants
 * - True Montessori audio: entry name ("Vocal A" / "Consonante B"), pure isolated phoneme on tapping big letter,
 *   clean lowercase syllables ("ba, be, bi, bo, bu") on flipping 3D hand, and exact syllable on tapping each chip!
 * - Cryptographic non-repeating random Memory deals persisted across visits in localStorage.
 */
(function () {
  "use strict";

  const root = document.getElementById("mindy-lab");
  if (!root) return;

  const PAGE_LANG = root.dataset.lang === "en" ? "en" : "es";
  const DECK_URL = root.dataset.deckUrl || "/data/mindy-deck.json";
  const ASSET_V = "11";
  const VOWEL_RE = /[aeiouáéíóúüAEIOUÁÉÍÓÚÜ]/;
  const LETTER_RE = /[a-zA-ZñÑáéíóúüÁÉÍÓÚÜ]/;
  const RECENT_MEM_KEY = "pg_mindy_mem_bag_es_v2";
  const LAST_MEM_KEY = "pg_mindy_mem_last_es_v2";

  const state = {
    deck: null,
    activeMode: "manos",
    selectedLetter: "A",
    flipDemoTimer: null,
    // Memory
    memPairs: 6,
    memCards: [],
    memFlipped: [],
    memMatched: new Set(),
    memMoves: 0,
    memLocked: false,
    // Arma la Fila
    dedosLetter: "B",
    dedosTargets: [],
    dedosFound: [],
    dedosPool: [],
    // Aprende Inglés
    muralLetter: "ALL",
    muralList: [],
    muralIdx: 0,
  };

  // --- Montessori Colorizer: Vowels = Blue (.m-v), Consonants = Red (.m-c) ---
  function esc(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function colorizeWord(text) {
    let html = "";
    for (const ch of String(text)) {
      if (VOWEL_RE.test(ch)) {
        html += `<span class="m-v">${esc(ch)}</span>`;
      } else if (LETTER_RE.test(ch)) {
        html += `<span class="m-c">${esc(ch)}</span>`;
      } else {
        html += esc(ch);
      }
    }
    return html;
  }

  function renderBothScripts(word, extraClass) {
    const cls = extraClass ? ` ${extraClass}` : "";
    const colored = colorizeWord(word);
    return `<span class="m-word m-print${cls}">${colored}</span><span class="m-word m-cursive${cls}">${colored}</span>`;
  }

  function sylSlug(s) {
    return String(s).toLowerCase().replace(/ñ/g, "enie");
  }

  // --- Cryptographic Fisher-Yates shuffle (truly random on every visit & deal) ---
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

  // --- Neural Studio Audio Player + Soft Marimba Feedback ---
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

  function playAudioFile(src, fallbackText, fallbackLang) {
    audioEl.pause();
    audioEl.src = `${src}?v=${ASSET_V}`;
    audioEl.onerror = () => {
      if (!("speechSynthesis" in window) || !fallbackText) return;
      try {
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(fallbackText);
        u.lang = fallbackLang === "en" ? "en-US" : "es-MX";
        u.rate = 0.88;
        window.speechSynthesis.speak(u);
      } catch (_) {}
    };
    audioEl.play().catch(() => {});
  }

  function cardsForLetter(letter) {
    return state.deck.cards.filter((c) => c.letter === letter);
  }

  function handForLetter(letter) {
    return state.deck.hands.find((h) => h.letter === letter) || state.deck.hands[0];
  }

  // Reusable Montessori A-Z letter bar builder (used in Manos, Arma la Fila, and Aprende Inglés)
  function renderAzKeyboard(containerId, activeLetter, onSelect, includeAll) {
    const bar = document.getElementById(containerId);
    if (!bar) return;
    const allBtn = includeAll
      ? `<button type="button" class="az-key is-all${activeLetter === "ALL" ? " is-active" : ""}" data-letter="ALL" role="option" aria-selected="${activeLetter === "ALL"}">★</button>`
      : "";
    bar.innerHTML =
      allBtn +
      state.deck.hands
        .map((h) => {
          const active = h.letter === activeLetter ? " is-active" : "";
          const kind = h.is_vowel ? "is-vowel" : "is-cons";
          return `<button type="button" class="az-key ${kind}${active}" data-letter="${h.letter}" role="option" aria-selected="${h.letter === activeLetter}">${h.letter}</button>`;
        })
        .join("");

    bar.querySelectorAll(".az-key").forEach((btn) => {
      btn.addEventListener("click", () => onSelect(btn.dataset.letter));
    });
  }

  // =========================================================================
  // JUEGO 1: MANOS SILÁBICAS 3D (Solo 3D, giro desde la muñeca + 3 voces exactas)
  // =========================================================================
  function triggerAutoDiscoverFlip() {
    const scene = document.getElementById("fold-card-scene");
    if (!scene) return;
    clearTimeout(state.flipDemoTimer);
    scene.classList.remove("is-flipped");
    // Gentle 1-time discovery flip on entering a letter so children immediately see it rotates in 3D
    state.flipDemoTimer = setTimeout(() => {
      scene.classList.add("is-flipped");
      state.flipDemoTimer = setTimeout(() => {
        scene.classList.remove("is-flipped");
      }, 820);
    }, 260);
  }

  function renderManosStage(playEntryAudio, runAutoFlip) {
    const hand = handForLetter(state.selectedLetter);
    renderAzKeyboard("manos-az-bar", state.selectedLetter, (l) => {
      state.selectedLetter = l;
      renderManosStage(true, true);
    }, false);

    // Big clickable letter (plays PURE ISOLATED PHONEME!) + clickable syllable chips in Print + Cursive
    const disp = document.getElementById("manos-letter-display");
    const pair = `${hand.letter}${hand.lower}`;
    const sylChips = hand.is_vowel
      ? `<button type="button" class="syl-chip is-vowel" data-syl="${esc(hand.letter)}">${renderBothScripts(hand.letter, "is-syl")}</button>`
      : hand.syllables.map((s) => `<button type="button" class="syl-chip" data-syl="${esc(s)}">${renderBothScripts(s, "is-syl")}</button>`).join("");

    disp.innerHTML = `
      <button type="button" class="manos-big-letters-btn" id="manos-phoneme-btn" title="${PAGE_LANG === "en" ? "Tap to hear pure letter sound" : "Toca para escuchar cómo suena sola"}">
        ${renderBothScripts(pair, "is-xl")}
      </button>
      <div class="manos-syl-row">${sylChips}</div>
    `;

    // Tapping big "Bb" plays ONLY the pure isolated Montessori phoneme sound!
    const phonemeBtn = document.getElementById("manos-phoneme-btn");
    if (phonemeBtn) {
      phonemeBtn.addEventListener("click", () => {
        phonemeBtn.classList.add("is-pulse");
        setTimeout(() => phonemeBtn.classList.remove("is-pulse"), 400);
        playAudioFile(hand.audio_phoneme_es || `/audio/coleccion-mindy/es/phoneme-${hand.slug}.mp3`, hand.lower, "es");
      });
    }

    // Tapping any syllable chip ("Ba", "Be", "Bi", "Bo", "Bu") plays ONLY that syllable!
    disp.querySelectorAll(".syl-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const s = chip.dataset.syl;
        chip.classList.add("is-pulse");
        setTimeout(() => chip.classList.remove("is-pulse"), 400);
        playAudioFile(`/audio/coleccion-mindy/es/syl-${sylSlug(s)}.mp3`, s.toLowerCase(), "es");
      });
    });

    // Update transparent RGBA 3D Hand faces
    const frontImg = document.getElementById("manos-front-img");
    const backImg = document.getElementById("manos-back-img");
    frontImg.src = `${hand.front_img}?v=${ASSET_V}`;
    frontImg.alt = `Mano Silábica ${pair}`;
    backImg.src = `${hand.back_img}?v=${ASSET_V}`;
    backImg.alt = `Mano Fotos ${pair}`;

    if (runAutoFlip) {
      triggerAutoDiscoverFlip();
    } else {
      clearTimeout(state.flipDemoTimer);
      document.getElementById("fold-card-scene").classList.remove("is-flipped");
    }

    // Real vocabulary cards below: 2-sided 3D flip cards!
    // Front (visible on entry) = Real unclipped object photo
    // Back (on tap) = Flips 3D to show Print + Cursive Montessori word + native Spanish voice!
    const grid = document.getElementById("manos-words-grid");
    const list = cardsForLetter(hand.letter);
    grid.innerHTML = list
      .map((c) => `
        <button type="button" class="manos-word-card is-flippable ${c.is_vowel ? "is-vowel" : "is-cons"}" data-card-id="${c.id}" aria-label="${esc(c.word_es)}">
          <span class="mwc-inner">
            <span class="mwc-face mwc-front mwc-photo-face">
              <img src="${c.photo_img}?v=${ASSET_V}" alt="${esc(c.word_es)}" width="320" height="280" loading="lazy">
              <span class="mwc-cue">↻</span>
            </span>
            <span class="mwc-face mwc-back mwc-word-face">
              <span class="mw-labels is-big-front">${renderBothScripts(c.word_es)}</span>
            </span>
          </span>
        </button>
      `)
      .join("");

    grid.querySelectorAll(".manos-word-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const card = state.deck.cards.find((x) => x.id === btn.dataset.cardId);
        if (!card) return;
        btn.classList.toggle("is-flipped");
        playAudioFile(card.audio_es, card.word_es, "es");
      });
    });

    // On entering a letter, announce "Vocal A" or "Consonante B"
    if (playEntryAudio) {
      playAudioFile(hand.audio_name_es || `/audio/coleccion-mindy/es/name-${hand.slug}.mp3`, hand.letter, "es");
    }
  }

  // =========================================================================
  // JUEGO 2: MEMOTEST BARAJA (6 | 12 | 16, bolsa aleatoria sin repetir entre partidas)
  // =========================================================================
  function drawUniqueMemoryCards(allCards, count) {
    let bag = [];
    let lastIds = [];
    try {
      const rawBag = JSON.parse(localStorage.getItem(RECENT_MEM_KEY) || "[]");
      if (Array.isArray(rawBag)) bag = rawBag;
      const rawLast = JSON.parse(localStorage.getItem(LAST_MEM_KEY) || "[]");
      if (Array.isArray(rawLast)) lastIds = rawLast;
    } catch (_) {}

    const byId = new Map(allCards.map((c) => [c.id, c]));
    bag = bag.filter((id) => byId.has(id));
    if (bag.length < count) {
      const lastSet = new Set(lastIds);
      const freshRefill = shuffle(allCards.map((c) => c.id).filter((id) => !bag.includes(id) && !lastSet.has(id)));
      const tailRefill = shuffle(allCards.map((c) => c.id).filter((id) => !bag.includes(id) && lastSet.has(id)));
      bag = [...bag, ...freshRefill, ...tailRefill];
    }
    const pickedIds = bag.slice(0, count);
    const remaining = bag.slice(count);
    try {
      localStorage.setItem(RECENT_MEM_KEY, JSON.stringify(remaining));
      localStorage.setItem(LAST_MEM_KEY, JSON.stringify(pickedIds));
    } catch (_) {}
    return pickedIds.map((id) => byId.get(id)).filter(Boolean);
  }

  function startMemoryGame() {
    const pairs = state.memPairs;
    const chosen = drawUniqueMemoryCards(state.deck.cards, pairs);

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
    renderMemoryBoard(pairs);
  }

  function renderMemoryBoard(totalPairs) {
    const grid = document.getElementById("mem-grid");
    grid.className = `mem-grid is-pairs-${totalPairs}`;
    document.getElementById("mem-pairs-stat").textContent = `${state.memMatched.size} / ${totalPairs}`;
    document.getElementById("mem-moves-stat").textContent = `${state.memMoves} ${PAGE_LANG === "en" ? "turns" : "intentos"}`;

    grid.innerHTML = state.memCards
      .map((item, idx) => {
        const isMatched = state.memMatched.has(item.pairId);
        const isFlipped = isMatched || state.memFlipped.includes(idx);
        const c = item.card;
        return `
          <button type="button"
                  class="mem-card${isFlipped ? " is-flipped" : ""}${isMatched ? " is-matched" : ""}"
                  data-idx="${idx}"
                  aria-label="${isFlipped ? esc(c.word_es) : "Carta Mindy"}">
            <span class="mem-card-inner">
              <span class="mem-face mem-back">
                <img src="${state.deck.back_img}" alt="Patrón Infinito" width="320" height="522">
              </span>
              <span class="mem-face mem-front">
                <span class="mem-clean-front ${c.is_vowel ? "is-vowel" : "is-cons"}">
                  <img src="${c.photo_img}?v=${ASSET_V}" alt="${esc(c.word_es)}" width="320" height="280" loading="lazy">
                  <span class="mcf-words">${renderBothScripts(c.word_es)}</span>
                </span>
              </span>
            </span>
          </button>
        `;
      })
      .join("");

    grid.querySelectorAll(".mem-card").forEach((btn) => {
      btn.addEventListener("click", () => onMemoryFlip(parseInt(btn.dataset.idx, 10), totalPairs));
    });
  }

  function onMemoryFlip(idx, totalPairs) {
    if (state.memLocked) return;
    const item = state.memCards[idx];
    if (!item || state.memMatched.has(item.pairId) || state.memFlipped.includes(idx)) return;

    state.memFlipped.push(idx);
    playAudioFile(item.card.audio_es, item.card.word_es, "es");

    const btn = document.querySelector(`#mem-grid .mem-card[data-idx="${idx}"]`);
    if (btn) btn.classList.add("is-flipped");

    if (state.memFlipped.length === 2) {
      state.memLocked = true;
      state.memMoves += 1;
      document.getElementById("mem-moves-stat").textContent = `${state.memMoves} ${PAGE_LANG === "en" ? "turns" : "intentos"}`;

      const [i1, i2] = state.memFlipped;
      const c1 = state.memCards[i1];
      const c2 = state.memCards[i2];

      if (c1.pairId === c2.pairId) {
        state.memMatched.add(c1.pairId);
        document.getElementById("mem-pairs-stat").textContent = `${state.memMatched.size} / ${totalPairs}`;
        setTimeout(() => {
          [i1, i2].forEach((k) => {
            const el = document.querySelector(`#mem-grid .mem-card[data-idx="${k}"]`);
            if (el) el.classList.add("is-matched");
          });
          playChime(state.memMatched.size === totalPairs ? "win" : "match");
          state.memFlipped = [];
          state.memLocked = false;
        }, 400);
      } else {
        setTimeout(() => {
          [i1, i2].forEach((k) => {
            const el = document.querySelector(`#mem-grid .mem-card[data-idx="${k}"]`);
            if (el) el.classList.remove("is-flipped");
          });
          state.memFlipped = [];
          state.memLocked = false;
        }, 1020);
      }
    }
  }

  // =========================================================================
  // JUEGO 3: ARMA LA FILA (Botones A-Z, sin mascota ni textos confusos)
  // =========================================================================
  function startDedosGame(letter, shouldSpeak) {
    state.dedosLetter = letter || state.dedosLetter;
    const hand = handForLetter(state.dedosLetter);

    renderAzKeyboard("dedos-az-bar", state.dedosLetter, (l) => {
      startDedosGame(l, true);
    }, false);

    const matches = shuffle(cardsForLetter(hand.letter)).slice(0, 5);
    const distractors = shuffle(state.deck.cards.filter((c) => c.letter !== hand.letter)).slice(0, 4);

    state.dedosTargets = matches;
    state.dedosFound = [];
    state.dedosPool = shuffle([...matches, ...distractors]);
    renderDedosBoard();

    if (shouldSpeak) {
      playAudioFile(hand.audio_name_es || `/audio/coleccion-mindy/es/name-${hand.slug}.mp3`, hand.letter, "es");
    }
  }

  function renderDedosBoard() {
    const hand = handForLetter(state.dedosLetter);
    document.getElementById("dedos-progress-stat").textContent = `${state.dedosFound.length} / ${state.dedosTargets.length}`;

    const palm = document.getElementById("dedos-palm");
    palm.className = `dedos-palm ${hand.is_vowel ? "is-vowel" : "is-cons"}`;
    palm.innerHTML = `<div class="dp-letters">${renderBothScripts(hand.letter + hand.lower, "is-lg")}</div>`;
    palm.onclick = () => {
      playAudioFile(hand.audio_phoneme_es || `/audio/coleccion-mindy/es/phoneme-${hand.slug}.mp3`, hand.lower, "es");
    };

    const slots = document.getElementById("dedos-slots");
    slots.innerHTML = state.dedosTargets
      .map((_, i) => {
        const foundCard = state.dedosFound[i];
        if (foundCard) {
          return `
            <div class="dedo-slot is-filled">
              <img src="${foundCard.photo_img}?v=${ASSET_V}" alt="${esc(foundCard.word_es)}" width="160" height="140">
              <span class="dedo-slot-word">${renderBothScripts(foundCard.word_es)}</span>
            </div>
          `;
        }
        return `<div class="dedo-slot is-empty"><span class="dedo-num">${i + 1}</span></div>`;
      })
      .join("");

    const pool = document.getElementById("dedos-pool");
    const foundIds = new Set(state.dedosFound.map((c) => c.id));
    pool.innerHTML = state.dedosPool
      .map((c) => {
        const done = foundIds.has(c.id);
        return `
          <button type="button"
                  class="dedos-card ${c.is_vowel ? "is-vowel" : "is-cons"}${done ? " is-picked" : ""}"
                  data-cid="${c.id}"
                  ${done ? "disabled" : ""}>
            <img src="${c.photo_img}?v=${ASSET_V}" alt="${esc(c.word_es)}" width="240" height="210" loading="lazy">
            <span class="dc-word">${renderBothScripts(c.word_es)}</span>
          </button>
        `;
      })
      .join("");

    pool.querySelectorAll(".dedos-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const card = state.deck.cards.find((x) => x.id === btn.dataset.cid);
        if (!card) return;
        playAudioFile(card.audio_es, card.word_es, "es");

        if (card.letter === state.dedosLetter) {
          state.dedosFound.push(card);
          const rem = state.dedosTargets.length - state.dedosFound.length;
          playChime(rem === 0 ? "win" : "match");
          renderDedosBoard();
        } else {
          btn.classList.add("is-nudge");
          setTimeout(() => btn.classList.remove("is-nudge"), 480);
        }
      });
    });
  }

  // =========================================================================
  // JUEGO 4: APRENDE INGLÉS (Carta grande con giro 3D: Frente ES -> Reverso EN)
  // =========================================================================
  function applyMuralLetter(letterVal, shouldSpeak) {
    state.muralLetter = letterVal;
    renderAzKeyboard("mural-az-bar", state.muralLetter, (l) => {
      applyMuralLetter(l, true);
    }, true);

    state.muralList = letterVal === "ALL" ? state.deck.cards.slice() : cardsForLetter(letterVal);
    state.muralIdx = 0;
    renderMuralCard(shouldSpeak);
  }

  function renderMuralCard(shouldSpeak) {
    if (!state.muralList.length) return;
    const card = state.muralList[state.muralIdx];
    const scene = document.getElementById("mural-flip-scene");
    if (scene) scene.classList.remove("is-flipped");

    document.getElementById("mural-counter").textContent = `${state.muralIdx + 1} / ${state.muralList.length}`;
    const kindCls = card.is_vowel ? "is-vowel" : "is-cons";
    const frameFront = document.getElementById("mural-poster-frame");
    const frameBack = document.getElementById("mural-poster-frame-back");
    if (frameFront) frameFront.className = `flip-flashcard-face flip-flashcard-front mural-poster-frame ${kindCls}`;
    if (frameBack) frameBack.className = `flip-flashcard-face flip-flashcard-back mural-poster-frame ${kindCls}`;

    const imgFront = document.getElementById("mural-poster-img");
    const imgBack = document.getElementById("mural-poster-img-back");
    if (imgFront) {
      imgFront.src = `${card.photo_img}?v=${ASSET_V}`;
      imgFront.alt = card.word_es;
    }
    if (imgBack) {
      imgBack.src = `${card.photo_img}?v=${ASSET_V}`;
      imgBack.alt = card.word_en;
    }

    const wordsEs = document.getElementById("mural-poster-words-es");
    if (wordsEs) {
      wordsEs.innerHTML = `<div class="mural-word-es">${renderBothScripts(card.word_es, "is-poster")}</div>`;
    }
    const wordsEn = document.getElementById("mural-poster-words-en");
    if (wordsEn) {
      wordsEn.innerHTML = `
        <div class="mural-word-es">${renderBothScripts(card.word_en, "is-poster")}</div>
        <div class="mural-word-en">${esc(card.word_es)}</div>
      `;
    }

    if (shouldSpeak) {
      playAudioFile(card.audio_es, card.word_es, "es");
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

    // Manos 3D: tapping the hand flips from the wrist and plays clean syllables ("ba, be, bi, bo, bu" or vowel)
    const flipHandAction = () => {
      clearTimeout(state.flipDemoTimer);
      document.getElementById("fold-card-scene").classList.toggle("is-flipped");
      const hand = handForLetter(state.selectedLetter);
      playAudioFile(hand.audio_syls_es || `/audio/coleccion-mindy/es/syls-${hand.slug}.mp3`, hand.syllables.join(", "), "es");
    };
    const scene = document.getElementById("fold-card-scene");
    scene.addEventListener("click", flipHandAction);
    scene.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        flipHandAction();
      }
    });

    const stepLetter = (delta) => {
      const idx = state.deck.hands.findIndex((h) => h.letter === state.selectedLetter);
      const nextIdx = (idx + delta + state.deck.hands.length) % state.deck.hands.length;
      state.selectedLetter = state.deck.hands[nextIdx].letter;
      renderManosStage(true, true);
    };
    document.getElementById("manos-prev-letter").addEventListener("click", () => stepLetter(-1));
    document.getElementById("manos-next-letter").addEventListener("click", () => stepLetter(1));

    // Memotest: 6 | 12 | 16 + New Deal
    document.querySelectorAll("#mem-size-seg .mc-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.memPairs = parseInt(btn.dataset.memPairs, 10) || 6;
        document.querySelectorAll("#mem-size-seg .mc-btn").forEach((b) => b.classList.toggle("is-active", b === btn));
        startMemoryGame();
      });
    });
    document.getElementById("mem-restart").addEventListener("click", startMemoryGame);

    // Arma la Fila: Random letter
    document.getElementById("dedos-random-btn").addEventListener("click", () => {
      const others = state.deck.hands.filter((h) => h.letter !== state.dedosLetter);
      const pick = others[cryptoRandInt(others.length)];
      startDedosGame(pick.letter, true);
    });

    // Aprende Inglés: Shuffle, Prev/Next, Audio
    document.getElementById("mural-shuffle").addEventListener("click", () => {
      state.muralList = shuffle(state.muralList);
      state.muralIdx = 0;
      renderMuralCard(true);
    });
    document.getElementById("mural-prev").addEventListener("click", () => {
      state.muralIdx = (state.muralIdx - 1 + state.muralList.length) % state.muralList.length;
      renderMuralCard(true);
    });
    document.getElementById("mural-next").addEventListener("click", () => {
      state.muralIdx = (state.muralIdx + 1) % state.muralList.length;
      renderMuralCard(true);
    });
    const flipMuralCard = () => {
      const scene = document.getElementById("mural-flip-scene");
      if (!scene) return;
      const nowFlipped = scene.classList.toggle("is-flipped");
      const card = state.muralList[state.muralIdx];
      if (!card) return;
      if (nowFlipped) {
        playAudioFile(card.audio_en, card.word_en, "en");
      } else {
        playAudioFile(card.audio_es, card.word_es, "es");
      }
    };
    const muralScene = document.getElementById("mural-flip-scene");
    if (muralScene) {
      muralScene.addEventListener("click", (e) => {
        if (e.target.closest("button")) return;
        flipMuralCard();
      });
      muralScene.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          flipMuralCard();
        }
      });
    }
    document.getElementById("mural-speak-en").addEventListener("click", (e) => {
      e.stopPropagation();
      const card = state.muralList[state.muralIdx];
      if (card) playAudioFile(card.audio_en, card.word_en, "en");
    });
    document.getElementById("mural-speak-es").addEventListener("click", (e) => {
      e.stopPropagation();
      const card = state.muralList[state.muralIdx];
      if (card) playAudioFile(card.audio_es, card.word_es, "es");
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
    .then((deck) => {
      state.deck = deck;
      renderManosStage(false, true);
      startMemoryGame();
      startDedosGame("B", false);
      applyMuralLetter("ALL", false);
      bindEvents();
    })
    .catch((err) => {
      console.error("[mindy-lab] Failed to load deck:", err);
    });
})();
