/* mindy_lab.js — Colección Mindy Interactive Montessori Lab (4 Games + Neural ES/EN Voices + Montessori Colorizer) */
(function () {
  "use strict";

  const root = document.getElementById("mindy-lab");
  if (!root) return;

  const PAGE_LANG = root.dataset.lang === "en" ? "en" : "es";
  const DECK_URL = root.dataset.deckUrl || "/data/mindy-deck.json";
  const VOWEL_RE = /[aeiouáéíóúüAEIOUÁÉÍÓÚÜ]/;
  const LETTER_RE = /[a-zA-ZñÑáéíóúüÁÉÍÓÚÜ]/;

  const I18N = {
    es: {
      tapCardsTitle: (l) => `Fichas reales de la letra ${l} — toca cualquiera para escuchar`,
      foldModeOn: "📖 Volver a vista Libro Abierto",
      foldModeOff: "🔄 Modo Llavero Fold-Over 3D",
      turns: "intentos",
      memStart: "¡Voltea dos cartas con Patrón Infinito para encontrar los pares Montessori!",
      memMatch: (w) => `¡Excelente! Encontraste el par de «${w}».`,
      memWin: (m) => `🎉 ¡Lo lograste en ${m} intentos! Mindy celebra tu memoria visual.`,
      memTry: "Observa bien las fotos y sus colores Montessori. ¡Sigue buscando!",
      dedosPrompt: (l, syls) => `Encuentra las 5 cartas de la mano ${l}${l.toLowerCase()} (${syls}) y completa los 5 dedos.`,
      dedosRight: (w, rem) => rem > 0 ? `¡Muy bien! «${w}» pertenece a esta mano. Faltan ${rem}.` : `🎉 ¡Completaste los 5 dedos! Excelente asociación fonológica.`,
      dedosHint: (w, l) => `«${w}» trabaja la letra ${l}. Busca una carta de la mano actual.`,
      allLetters: "Todas las letras (147)",
      vowelsOnly: "Solo Vocales (Azules · 25)",
      letterLabel: (l) => `Letra ${l}`,
    },
    en: {
      tapCardsTitle: (l) => `Real cards for Spanish letter ${l} — tap any card to listen`,
      foldModeOn: "📖 Back to Open Book View",
      foldModeOff: "🔄 Fold-Over 3D Keychain Mode",
      turns: "turns",
      memStart: "Flip two Infinite Pattern cards to find matching Montessori pairs!",
      memMatch: (w) => `Great match! You found "${w}".`,
      memWin: (m) => `🎉 You finished in ${m} turns! Mindy celebrates your focus.`,
      memTry: "Look closely at the real photos and Montessori colors. Keep going!",
      dedosPrompt: (l, syls) => `Find the 5 real cards for Spanish hand ${l}${l.toLowerCase()} (${syls}) to fill all 5 fingers.`,
      dedosRight: (w, rem) => rem > 0 ? `Spot on! "${w}" fits this hand. ${rem} left.` : `🎉 You completed all 5 fingers! Wonderful phonological matching.`,
      dedosHint: (w, l) => `"${w}" belongs to letter ${l}. Try a card matching the current hand.`,
      allLetters: "All letters (147)",
      vowelsOnly: "Vowels only (Blue · 25)",
      letterLabel: (l) => `Letter ${l}`,
    },
  };
  const T = I18N[PAGE_LANG];

  const state = {
    deck: null,
    voiceMode: PAGE_LANG, // 'es' | 'en' | 'both' | 'mute'
    scriptMode: "both",   // 'both' | 'print' | 'cursive'
    activeMode: "manos",  // 'manos' | 'memoria' | 'dedos' | 'murales'
    selectedLetter: "A",
    foldMode: false,
    // Memory
    memCards: [],
    memFlipped: [],
    memMatched: new Set(),
    memMoves: 0,
    memLocked: false,
    // 5 Fingers
    dedosLetter: "A",
    dedosTargets: [],
    dedosFound: [],
    dedosPool: [],
    // Murales
    muralList: [],
    muralIdx: 0,
  };

  // --- Montessori Colorizer: Vowels = Blue (.m-v), Consonants = Red (.m-c) ---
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

  function esc(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function renderScriptPair(word, extraClass) {
    const cls = extraClass ? ` ${extraClass}` : "";
    const colored = colorizeWord(word);
    if (state.scriptMode === "print") {
      return `<span class="m-word m-print${cls}">${colored}</span>`;
    }
    if (state.scriptMode === "cursive") {
      return `<span class="m-word m-cursive${cls}">${colored}</span>`;
    }
    return `<span class="m-word m-print${cls}">${colored}</span><span class="m-word m-cursive${cls}">${colored}</span>`;
  }

  // --- Neural Studio Audio Engine (with Web Speech graceful fallback + soft chime) ---
  const audioEl = new Audio();
  let audioQueue = [];
  let audioCtx = null;

  function playChime(type) {
    if (state.voiceMode === "mute") return;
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
        gain.gain.exponentialRampToValueAtTime(0.08, now + i * 0.09 + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.001, now + i * 0.09 + 0.24);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now + i * 0.09);
        osc.stop(now + i * 0.09 + 0.26);
      });
    } catch (_) {
      /* ignore audio context restrictions */
    }
  }

  function speakFallback(text, langCode) {
    if (!("speechSynthesis" in window)) return;
    try {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = langCode === "en" ? "en-US" : "es-MX";
      u.rate = 0.9;
      window.speechSynthesis.speak(u);
    } catch (_) {
      /* ignore */
    }
  }

  function playNextInQueue() {
    if (!audioQueue.length) return;
    const item = audioQueue.shift();
    audioEl.src = item.src;
    audioEl.onended = () => {
      if (audioQueue.length) setTimeout(playNextInQueue, 180);
    };
    audioEl.onerror = () => {
      speakFallback(item.text, item.lang);
      if (audioQueue.length) setTimeout(playNextInQueue, 650);
    };
    audioEl.play().catch(() => {
      speakFallback(item.text, item.lang);
    });
  }

  function speakItem(esSrc, enSrc, esText, enText, forceLang) {
    const mode = forceLang || state.voiceMode;
    if (mode === "mute") return;
    audioEl.pause();
    audioQueue = [];
    if (mode === "es") {
      audioQueue.push({ src: esSrc, text: esText, lang: "es" });
    } else if (mode === "en") {
      audioQueue.push({ src: enSrc, text: enText, lang: "en" });
    } else {
      audioQueue.push({ src: esSrc, text: esText, lang: "es" });
      audioQueue.push({ src: enSrc, text: enText, lang: "en" });
    }
    playNextInQueue();
  }

  function speakCard(card, forceLang) {
    speakItem(card.audio_es, card.audio_en, card.word_es, card.word_en, forceLang);
  }

  function speakHand(hand, forceLang) {
    speakItem(hand.audio_es, hand.audio_en, `Letra ${hand.letter}`, `Letter ${hand.letter}`, forceLang);
  }

  // --- Helpers ---
  function shuffle(arr) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }

  function cardsForLetter(letter) {
    return state.deck.cards.filter((c) => c.letter === letter);
  }

  function handForLetter(letter) {
    return state.deck.hands.find((h) => h.letter === letter) || state.deck.hands[0];
  }

  function displayWordForCard(card) {
    if (state.voiceMode === "en") return card.word_en;
    return card.word_es;
  }

  // =========================================================================
  // MODO 1: MANOS SILÁBICAS A-Z
  // =========================================================================
  function renderAzBar() {
    const bar = document.getElementById("manos-az-bar");
    bar.innerHTML = state.deck.hands
      .map((h) => {
        const active = h.letter === state.selectedLetter ? " is-active" : "";
        const kind = h.is_vowel ? "is-vowel" : "is-cons";
        return `<button type="button" class="az-key ${kind}${active}" data-letter="${h.letter}" role="option" aria-selected="${h.letter === state.selectedLetter}">${h.letter}</button>`;
      })
      .join("");

    bar.querySelectorAll(".az-key").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.selectedLetter = btn.dataset.letter;
        renderManosStage(true);
      });
    });
  }

  function renderManosStage(shouldSpeak) {
    const hand = handForLetter(state.selectedLetter);
    renderAzBar();

    // Letter display header (print + cursive + interactive syllable chips)
    const disp = document.getElementById("manos-letter-display");
    const pair = `${hand.letter}${hand.lower}`;
    const list = cardsForLetter(hand.letter);
    const sylChips = hand.is_vowel
      ? `<button type="button" class="syl-chip is-vowel" data-syl-idx="0">${colorizeWord(hand.letter)}</button>`
      : hand.syllables.map((s, idx) => `<button type="button" class="syl-chip" data-syl-idx="${idx}" data-syl="${esc(s)}">${colorizeWord(s)}</button>`).join("");

    disp.innerHTML = `
      <div class="manos-big-letters">${renderScriptPair(pair, "is-xl")}</div>
      <div class="manos-syl-row">${sylChips}</div>
    `;

    disp.querySelectorAll(".syl-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const syl = chip.dataset.syl;
        const idx = parseInt(chip.dataset.sylIdx || "0", 10);
        const match = (syl && list.find((c) => c.syllable.toLowerCase() === syl.toLowerCase())) || list[idx] || list[0];
        if (!match) return;
        speakCard(match);
        const cardBtn = document.querySelector(`#manos-words-grid .manos-word-card[data-card-id="${match.id}"]`);
        if (cardBtn) {
          cardBtn.classList.add("is-pulse");
          setTimeout(() => cardBtn.classList.remove("is-pulse"), 500);
        }
      });
    });

    // Transparent RGBA Cutout Spread & Fold images (cache-busted v6)
    const spreadImg = document.getElementById("manos-spread-img");
    const frontImg = document.getElementById("manos-front-img");
    const backImg = document.getElementById("manos-back-img");
    spreadImg.src = `${hand.spread_img}?v=6`;
    spreadImg.alt = `Mano Silábica ${pair}`;
    frontImg.src = `${hand.front_img}?v=6`;
    frontImg.alt = `Anverso sílabas ${pair}`;
    backImg.src = `${hand.back_img}?v=6`;
    backImg.alt = `Reverso fotos ${pair}`;

    // Reset flip state to front when changing letter
    const scene = document.getElementById("fold-card-scene");
    scene.classList.remove("is-flipped");

    // Vocabulary cards for this letter
    const titleEl = document.getElementById("manos-words-title");
    titleEl.textContent = T.tapCardsTitle(pair);

    const grid = document.getElementById("manos-words-grid");
    grid.innerHTML = list
      .map((c) => {
        const subEn = PAGE_LANG === "en" || state.voiceMode === "both" || state.voiceMode === "en"
          ? `<span class="mw-en">${colorizeWord(c.word_en)}</span>`
          : "";
        return `
          <button type="button" class="manos-word-card ${c.is_vowel ? "is-vowel" : "is-cons"}" data-card-id="${c.id}">
            <span class="mw-syl">${colorizeWord(c.syllable)}</span>
            <img src="${c.photo_img}" alt="${esc(c.word_es)}" width="280" height="240" loading="lazy">
            <span class="mw-labels">${renderScriptPair(c.word_es)}${subEn}</span>
            <span class="mw-audio-badge" aria-hidden="true">🔊</span>
          </button>
        `;
      })
      .join("");

    grid.querySelectorAll(".manos-word-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const card = state.deck.cards.find((x) => x.id === btn.dataset.cardId);
        if (!card) return;
        btn.classList.add("is-pulse");
        setTimeout(() => btn.classList.remove("is-pulse"), 450);
        speakCard(card);
      });
    });

    if (shouldSpeak) speakHand(hand);
  }

  // =========================================================================
  // MODO 2: MEMOTEST CON BARAJA REAL + PATRÓN INFINITO
  // =========================================================================
  function startMemoryGame() {
    const pairs = parseInt(document.getElementById("mem-size").value, 10) || 6;
    const variant = document.getElementById("mem-variant").value;
    const filter = document.getElementById("mem-filter").value;

    let pool = state.deck.cards;
    if (filter === "vowels") pool = pool.filter((c) => c.is_vowel);
    else if (filter === "consonants") pool = pool.filter((c) => !c.is_vowel);

    const chosen = shuffle(pool).slice(0, pairs);
    const deck = [];
    chosen.forEach((c) => {
      deck.push({ uid: `${c.id}-a`, pairId: c.id, card: c, faceType: "card" });
      deck.push({
        uid: `${c.id}-b`,
        pairId: c.id,
        card: c,
        faceType: variant === "photo-word" ? "word" : "card",
      });
    });

    state.memCards = shuffle(deck);
    state.memFlipped = [];
    state.memMatched = new Set();
    state.memMoves = 0;
    state.memLocked = false;

    document.getElementById("mem-coach-text").textContent = T.memStart;
    renderMemoryBoard(pairs);
  }

  function renderMemoryBoard(totalPairs) {
    const grid = document.getElementById("mem-grid");
    grid.className = `mem-grid is-pairs-${totalPairs}`;
    document.getElementById("mem-pairs-stat").textContent = `${state.memMatched.size} / ${totalPairs}`;
    document.getElementById("mem-moves-stat").textContent = `${state.memMoves} ${T.turns}`;

    grid.innerHTML = state.memCards
      .map((item, idx) => {
        const isMatched = state.memMatched.has(item.pairId);
        const isFlipped = isMatched || state.memFlipped.includes(idx);
        const frontHtml =
          item.faceType === "word"
            ? `<div class="mem-word-face ${item.card.is_vowel ? "is-vowel" : "is-cons"}">
                 <span class="mwf-letter">${colorizeWord(item.card.letter + item.card.letter.toLowerCase())}</span>
                 <div class="mwf-word">${renderScriptPair(PAGE_LANG === "en" && state.voiceMode === "en" ? item.card.word_en : item.card.word_es)}</div>
                 ${PAGE_LANG === "en" ? `<small class="mwf-sub">${esc(item.card.word_en)}</small>` : ""}
               </div>`
            : `<img src="${item.card.card_img}" alt="${esc(item.card.word_es)}" width="320" height="522" loading="lazy">`;

        return `
          <button type="button"
                  class="mem-card${isFlipped ? " is-flipped" : ""}${isMatched ? " is-matched" : ""}"
                  data-idx="${idx}"
                  aria-label="${isFlipped ? esc(item.card.word_es) : "Carta Mindy"}">
            <span class="mem-card-inner">
              <span class="mem-face mem-back">
                <img src="${state.deck.back_img}" alt="Patrón Infinito Mindy" width="320" height="522">
              </span>
              <span class="mem-face mem-front">${frontHtml}</span>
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
    speakCard(item.card);

    // Update flipped class immediately without full DOM rebuild so CSS 3D flip animates cleanly
    const btn = document.querySelector(`#mem-grid .mem-card[data-idx="${idx}"]`);
    if (btn) btn.classList.add("is-flipped");

    if (state.memFlipped.length === 2) {
      state.memLocked = true;
      state.memMoves += 1;
      document.getElementById("mem-moves-stat").textContent = `${state.memMoves} ${T.turns}`;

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
          if (state.memMatched.size === totalPairs) {
            playChime("win");
            document.getElementById("mem-coach-text").textContent = T.memWin(state.memMoves);
          } else {
            playChime("match");
            document.getElementById("mem-coach-text").textContent = T.memMatch(displayWordForCard(c1.card));
          }
          state.memFlipped = [];
          state.memLocked = false;
        }, 420);
      } else {
        document.getElementById("mem-coach-text").textContent = T.memTry;
        setTimeout(() => {
          [i1, i2].forEach((k) => {
            const el = document.querySelector(`#mem-grid .mem-card[data-idx="${k}"]`);
            if (el) el.classList.remove("is-flipped");
          });
          state.memFlipped = [];
          state.memLocked = false;
        }, 1050);
      }
    }
  }

  // =========================================================================
  // MODO 3: COMPLETA LOS 5 DEDOS DE MINDY (ASOCIACIÓN FONOLÓGICA)
  // =========================================================================
  function populateDedosSelect() {
    const sel = document.getElementById("dedos-letter-select");
    sel.innerHTML = state.deck.hands
      .map((h) => `<option value="${h.letter}">${h.letter}${h.lower} (${h.is_vowel ? h.letter : h.syllables.join(" · ")})</option>`)
      .join("");
    sel.value = state.dedosLetter;
  }

  function startDedosGame(letter, shouldSpeak) {
    state.dedosLetter = letter || state.dedosLetter;
    document.getElementById("dedos-letter-select").value = state.dedosLetter;

    const hand = handForLetter(state.dedosLetter);
    const matches = shuffle(cardsForLetter(hand.letter)).slice(0, 5);
    const distractors = shuffle(state.deck.cards.filter((c) => c.letter !== hand.letter)).slice(0, 4);

    state.dedosTargets = matches;
    state.dedosFound = [];
    state.dedosPool = shuffle([...matches, ...distractors]);

    const sylLabel = hand.is_vowel ? hand.letter : hand.syllables.join(", ");
    document.getElementById("dedos-coach-text").textContent = T.dedosPrompt(hand.letter, sylLabel);
    renderDedosBoard();
    if (shouldSpeak) speakHand(hand);
  }

  function renderDedosBoard() {
    const hand = handForLetter(state.dedosLetter);
    document.getElementById("dedos-progress-stat").textContent = `${state.dedosFound.length} / ${state.dedosTargets.length}`;

    const palm = document.getElementById("dedos-palm");
    palm.className = `dedos-palm ${hand.is_vowel ? "is-vowel" : "is-cons"}`;
    palm.innerHTML = `
      <div class="dp-letters">${renderScriptPair(hand.letter + hand.lower, "is-lg")}</div>
      <div class="dp-syls">${hand.is_vowel ? "" : hand.syllables.map((s) => `<span>${colorizeWord(s)}</span>`).join("")}</div>
    `;

    const slots = document.getElementById("dedos-slots");
    slots.innerHTML = state.dedosTargets
      .map((_, i) => {
        const foundCard = state.dedosFound[i];
        if (foundCard) {
          return `
            <div class="dedo-slot is-filled">
              <img src="${foundCard.photo_img}" alt="${esc(foundCard.word_es)}" width="120" height="102">
              <span class="dedo-slot-word">${renderScriptPair(foundCard.word_es)}</span>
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
            <img src="${c.photo_img}" alt="${esc(c.word_es)}" width="200" height="170" loading="lazy">
            <span class="dc-word">${renderScriptPair(c.word_es)}</span>
            ${PAGE_LANG === "en" ? `<small class="dc-en">${esc(c.word_en)}</small>` : ""}
          </button>
        `;
      })
      .join("");

    pool.querySelectorAll(".dedos-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const card = state.deck.cards.find((x) => x.id === btn.dataset.cid);
        if (!card) return;
        speakCard(card);

        if (card.letter === state.dedosLetter) {
          state.dedosFound.push(card);
          const rem = state.dedosTargets.length - state.dedosFound.length;
          playChime(rem === 0 ? "win" : "match");
          document.getElementById("dedos-coach-text").textContent = T.dedosRight(card.word_es, rem);
          renderDedosBoard();
        } else {
          // Montessori self-correction: gentle nudge, no harsh red buzzer
          btn.classList.add("is-nudge");
          setTimeout(() => btn.classList.remove("is-nudge"), 550);
          document.getElementById("dedos-coach-text").textContent = T.dedosHint(card.word_es, card.letter);
        }
      });
    });
  }

  // =========================================================================
  // MODO 4: MURALES MONTESSORI A-Z (FLASHCARDS LIMPIAS)
  // =========================================================================
  function populateMuralFilter() {
    const sel = document.getElementById("mural-letter-filter");
    const opts = [
      `<option value="all">${T.allLetters}</option>`,
      `<option value="vowels">${T.vowelsOnly}</option>`,
      ...state.deck.hands.map((h) => `<option value="${h.letter}">${T.letterLabel(h.letter + h.lower)}</option>`),
    ];
    sel.innerHTML = opts.join("");
  }

  function applyMuralFilter(filterVal) {
    if (filterVal === "all") state.muralList = state.deck.cards.slice();
    else if (filterVal === "vowels") state.muralList = state.deck.cards.filter((c) => c.is_vowel);
    else state.muralList = cardsForLetter(filterVal);
    state.muralIdx = 0;
    renderMuralPoster(false);
  }

  function renderMuralPoster(shouldSpeak) {
    if (!state.muralList.length) return;
    const card = state.muralList[state.muralIdx];
    const pair = card.letter + card.letter.toLowerCase();

    document.getElementById("mural-counter").textContent = `${state.muralIdx + 1} / ${state.muralList.length}`;
    const frame = document.getElementById("mural-poster-frame");
    frame.className = `mural-poster-frame ${card.is_vowel ? "is-vowel" : "is-cons"}`;

    document.getElementById("mural-poster-top").innerHTML = `
      <span class="mural-letter-print">${colorizeWord(pair)}</span>
      <span class="mural-letter-cursive">${colorizeWord(pair)}</span>
    `;

    const img = document.getElementById("mural-poster-img");
    img.src = card.photo_img;
    img.alt = `${card.word_es} — ${card.word_en}`;

    const wordsEl = document.getElementById("mural-poster-words");
    wordsEl.innerHTML = `
      <div class="mural-word-es">${renderScriptPair(card.word_es, "is-poster")}</div>
      <div class="mural-word-en">${colorizeWord(card.word_en)}</div>
    `;

    if (shouldSpeak) speakCard(card);
  }

  // =========================================================================
  // TABS, GLOBAL CONTROLS & INITIALIZATION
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

  function refreshAllScriptViews() {
    renderManosStage(false);
    renderDedosBoard();
    renderMuralPoster(false);
    const totalPairs = parseInt(document.getElementById("mem-size").value, 10) || 6;
    renderMemoryBoard(totalPairs);
  }

  function bindEvents() {
    // Mode tabs
    document.querySelectorAll(".mindy-tab").forEach((tab) => {
      tab.addEventListener("click", () => switchMode(tab.dataset.mode));
    });

    // Voice mode selector
    document.querySelectorAll("#mindy-voice-seg .mc-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.voiceMode = btn.dataset.voiceMode;
        document.querySelectorAll("#mindy-voice-seg .mc-btn").forEach((b) => b.classList.toggle("is-active", b === btn));
        renderManosStage(false);
      });
    });

    // Script mode selector (Both / Print / Cursive)
    document.querySelectorAll("#mindy-script-seg .mc-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.scriptMode = btn.dataset.scriptMode;
        document.querySelectorAll("#mindy-script-seg .mc-btn").forEach((b) => b.classList.toggle("is-active", b === btn));
        refreshAllScriptViews();
      });
    });

    // Manos controls
    document.getElementById("manos-speak-btn").addEventListener("click", () => {
      speakHand(handForLetter(state.selectedLetter));
    });
    const setHandViewMode = (isFold) => {
      state.foldMode = isFold;
      document.getElementById("manos-spread-wrap").hidden = isFold;
      document.getElementById("manos-fold-wrap").hidden = !isFold;
      const bSpread = document.getElementById("manos-mode-spread");
      const bFold = document.getElementById("manos-mode-fold");
      if (bSpread) bSpread.classList.toggle("is-active", !isFold);
      if (bFold) bFold.classList.toggle("is-active", isFold);
    };
    const bSpread = document.getElementById("manos-mode-spread");
    const bFold = document.getElementById("manos-mode-fold");
    if (bSpread) bSpread.addEventListener("click", () => setHandViewMode(false));
    if (bFold) bFold.addEventListener("click", () => setHandViewMode(true));

    const stepLetter = (delta) => {
      const idx = state.deck.hands.findIndex((h) => h.letter === state.selectedLetter);
      const nextIdx = (idx + delta + state.deck.hands.length) % state.deck.hands.length;
      state.selectedLetter = state.deck.hands[nextIdx].letter;
      renderManosStage(true);
    };
    const prevL = document.getElementById("manos-prev-letter");
    const nextL = document.getElementById("manos-next-letter");
    if (prevL) prevL.addEventListener("click", () => stepLetter(-1));
    if (nextL) nextL.addEventListener("click", () => stepLetter(1));
    const flipAction = () => {
      document.getElementById("fold-card-scene").classList.toggle("is-flipped");
      playChime("tap");
    };
    document.getElementById("fold-flip-btn").addEventListener("click", flipAction);
    document.getElementById("fold-card-scene").addEventListener("click", flipAction);
    document.getElementById("fold-card-scene").addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        flipAction();
      }
    });

    // Memory controls
    ["mem-size", "mem-variant", "mem-filter"].forEach((id) => {
      document.getElementById(id).addEventListener("change", startMemoryGame);
    });
    document.getElementById("mem-restart").addEventListener("click", startMemoryGame);

    // 5 Fingers controls
    document.getElementById("dedos-letter-select").addEventListener("change", (e) => {
      startDedosGame(e.target.value, true);
    });
    document.getElementById("dedos-random-btn").addEventListener("click", () => {
      const others = state.deck.hands.filter((h) => h.letter !== state.dedosLetter);
      const pick = others[Math.floor(Math.random() * others.length)];
      startDedosGame(pick.letter, true);
    });
    document.getElementById("dedos-speak-target").addEventListener("click", () => {
      speakHand(handForLetter(state.dedosLetter));
    });

    // Murales controls
    document.getElementById("mural-letter-filter").addEventListener("change", (e) => {
      applyMuralFilter(e.target.value);
    });
    document.getElementById("mural-shuffle").addEventListener("click", () => {
      state.muralList = shuffle(state.muralList);
      state.muralIdx = 0;
      renderMuralPoster(true);
    });
    document.getElementById("mural-prev").addEventListener("click", () => {
      state.muralIdx = (state.muralIdx - 1 + state.muralList.length) % state.muralList.length;
      renderMuralPoster(true);
    });
    document.getElementById("mural-next").addEventListener("click", () => {
      state.muralIdx = (state.muralIdx + 1) % state.muralList.length;
      renderMuralPoster(true);
    });
    document.getElementById("mural-speak-es").addEventListener("click", () => {
      const card = state.muralList[state.muralIdx];
      if (card) speakCard(card, "es");
    });
    document.getElementById("mural-speak-en").addEventListener("click", () => {
      const card = state.muralList[state.muralIdx];
      if (card) speakCard(card, "en");
    });

    // Hash routing (#manos, #memoria, #dedos, #murales)
    const applyHash = () => {
      const h = (window.location.hash || "").replace("#", "").trim().toLowerCase();
      if (["manos", "memoria", "dedos", "murales"].includes(h)) switchMode(h);
    };
    window.addEventListener("hashchange", applyHash);
    applyHash();
  }

  // Boot
  fetch(DECK_URL)
    .then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    })
    .then((deck) => {
      state.deck = deck;
      renderManosStage(false);
      startMemoryGame();
      populateDedosSelect();
      startDedosGame("B", false);
      populateMuralFilter();
      applyMuralFilter("all");
      bindEvents();
    })
    .catch((err) => {
      console.error("[mindy-lab] Failed to load deck:", err);
    });
})();
