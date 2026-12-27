/* HSK study pages. UI text is English; the lesson content itself (meanings, tricks, notes)
   stays Indonesian. Everything runs in the browser; "mastered" marks live in localStorage
   per account and level on this device (and on the server, so they follow the student).
   All text goes in with textContent.

   Keyboard (desktop):
     All words popup ......... ←  →  previous / next word · Esc close
     Word list (a row open) .. ←  →  open the previous / next word
     Flashcards .............. ←  →  previous / next card · Space or ↑ ↓ flip
     Search results .......... ↓  ↑  move through the hits · Enter open
   On a phone the popup also answers a swipe left / right. */
(function () {
  const root = document.getElementById('hsk-app');
  if (!root) return;
  const $ = (id) => document.getElementById(id);
  const LEVEL = root.dataset.level || '1';
  const KEY = 'hsk' + LEVEL + '_known_v1_' + (root.dataset.uid || '0');
  const SVGNS = 'http://www.w3.org/2000/svg';
  const REDUCED = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
  const EASE = 'cubic-bezier(.22,.61,.36,1)';

  let known = new Set();
  try { known = new Set(JSON.parse(localStorage.getItem(KEY) || '[]')); } catch (e) {}
  function save() { try { localStorage.setItem(KEY, JSON.stringify([...known])); } catch (e) {} }

  /* The marks are also kept on the server, so they follow the student to another phone and the
     teacher can see the progress. localStorage stays as the fast, offline copy. */
  const CSRF = (document.querySelector('meta[name="csrf-token"]') || {}).content || '';
  const PROGRESS_URL = '/hsk' + LEVEL + '/progress';
  function push(items) {
    try {
      fetch(PROGRESS_URL, { method: 'POST', credentials: 'same-origin', keepalive: true,
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': CSRF },
        body: JSON.stringify({ items }) }).catch(() => {});
    } catch (e) {}
  }
  /* pages register a function here; it runs when another device changed the marks (no page reload) */
  const onSync = [];
  (async function pullProgress() {
    try {
      const r = await fetch(PROGRESS_URL, { credentials: 'same-origin' });
      if (!r.ok) return;
      const server = new Set((await r.json()).known || []);
      const before = [...known].sort((a, b) => a - b).join(',');
      if (!server.size && known.size) {                         // first time: send what this device already had
        const all = [...known];
        for (let i = 0; i < all.length; i += 400) push(all.slice(i, i + 400).map((n) => ({ n, known: true })));
        return;
      }
      known = server; save();
      if ([...known].sort((a, b) => a - b).join(',') !== before) onSync.forEach((fn) => { try { fn(); } catch (e) {} });
    } catch (e) {}
  })();

  function el(tag, cls, text) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }
  function icon(name) {                       // <svg><use href="#i-name"/></svg> from the page sprite
    const s = document.createElementNS(SVGNS, 'svg');
    s.setAttribute('class', 'hk-i');
    const u = document.createElementNS(SVGNS, 'use');
    u.setAttribute('href', '#i-' + name);
    s.appendChild(u);
    return s;
  }
  const norm = (s) => String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  const canSpeak = 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window;
  const say = (m) => { if (typeof showToast === 'function') showToast(m, 'err'); };
  function speak(t) { if (window.AudioKit) window.AudioKit.speak(t, say); else say('This browser cannot read aloud. Try Chrome or Safari.'); }
  function hush() { try { if (canSpeak) speechSynthesis.cancel(); } catch (e) {} }

  /* text size of the example sentences, words and explanations (saved on this device) */
  let zoom = 1;
  try { zoom = parseFloat(localStorage.getItem('hkZoom')) || 1; } catch (e) {}
  function setZoom(z) {
    zoom = Math.round(Math.min(1.8, Math.max(0.85, z)) * 100) / 100;
    document.documentElement.style.setProperty('--hk-zoom', zoom);
    try { localStorage.setItem('hkZoom', String(zoom)); } catch (e) {}
  }
  setZoom(zoom);
  document.addEventListener('click', (e) => {
    const b = e.target.closest && e.target.closest('[data-zoom]');
    if (b) setZoom(zoom + 0.15 * Number(b.dataset.zoom));
  });
  const reportWord = (e) => ({ source: 'word', level: Number(LEVEL), ref: e.n, title: e.hanzi });

  /* ── small helpers shared by the keyboard code ── */
  const isTyping = (t) => !!(t && t.closest && t.closest('input, textarea, select, [contenteditable="true"]'));
  const hasMod = (ev) => ev.ctrlKey || ev.metaKey || ev.altKey;
  const smooth = REDUCED ? 'auto' : 'smooth';
  /* animate an element with the Web Animations API; does nothing when the visitor prefers less motion */
  function play(node, frames, ms) {
    if (REDUCED || !node || !node.animate) return null;
    try { return node.animate(frames, { duration: ms, easing: EASE }); } catch (e) { return null; }
  }
  /* open / close a block with a height animation. `block.hidden` stays the source of truth */
  function slide(block, open) {
    if (block._anim) { block._anim.cancel(); block._anim = null; block.style.overflow = ''; }
    if (REDUCED || !block.animate) { block.hidden = !open; return; }
    if (open) {
      block.hidden = false;
      const h = block.scrollHeight;
      block.style.overflow = 'hidden';
      const a = block._anim = block.animate([{ height: '0px', opacity: 0 }, { height: h + 'px', opacity: 1 }], { duration: 230, easing: EASE });
      a.onfinish = a.oncancel = () => { block.style.overflow = ''; if (block._anim === a) block._anim = null; };
    } else {
      const h = block.offsetHeight;
      block.style.overflow = 'hidden';
      const a = block._anim = block.animate([{ height: h + 'px', opacity: 1 }, { height: '0px', opacity: 0 }], { duration: 190, easing: EASE });
      a.onfinish = () => { block.hidden = true; block.style.overflow = ''; if (block._anim === a) block._anim = null; };
      a.oncancel = () => { block.style.overflow = ''; };
    }
  }

  /* ───────────── index page ───────────── */
  if (root.dataset.page === 'index') {
    const countKnown = (ns) => ns.filter((n) => known.has(n)).length;
    function paint() {
      document.querySelectorAll('.hk-theme[data-ns]').forEach((a) => {
        const ns = a.dataset.ns.split(',').map(Number);
        const k = countKnown(ns);
        a.querySelector('.hk-theme-done').textContent = k;
        a.querySelector('.hk-theme-bar i').style.width = (ns.length ? k / ns.length * 100 : 0) + '%';
      });
      const all = $('hk-overall').dataset.all.split(',').map(Number);
      const k = countKnown(all);
      $('hk-overall-text').textContent = 'Mastered ' + k + ' of ' + all.length + ' words';
      $('hk-overall-bar').style.width = (k / all.length * 100) + '%';
    }
    paint();
    onSync.push(paint);                      // another device changed the marks: the bars glide to the new value

    let all = null, loading = false;
    const input = $('hk-search'), box = $('hk-results');
    function render(q) {
      box.replaceChildren();
      const nq = norm(q.trim());
      if (!nq) { box.hidden = true; return; }
      const hits = all.filter((e) => e.hanzi.includes(q.trim()) || norm(e.pinyin).replace(/\s/g, '').includes(nq.replace(/\s/g, '')) || norm(e.arti).includes(nq)).slice(0, 12);
      box.hidden = false;
      if (!hits.length) { box.appendChild(el('div', 'hk-nohit', 'No words found')); return; }
      hits.forEach((e) => {
        const a = el('a', 'hk-hit');
        a.href = '/hsk' + LEVEL + '/' + e.theme + '#w' + e.n;
        const zh = el('span', 'hk-hit-zh', e.hanzi); zh.lang = 'zh';
        a.append(zh, el('span', 'hk-hit-py', e.pinyin), el('span', 'hk-hit-id', e.arti));
        box.appendChild(a);
      });
    }
    input.addEventListener('input', async () => {
      if (!all && !loading) {
        loading = true;
        try {
          const r = await fetch('/hsk' + LEVEL + '/data.json', { credentials: 'same-origin' });
          all = r.ok ? await r.json() : [];
        } catch (e) { all = []; }
        loading = false;
      }
      if (all) render(input.value);
    });
    /* ↓ from the search box goes into the results, ↑ ↓ move, ↑ on the first hit goes back, Esc clears */
    document.addEventListener('keydown', (ev) => {
      if (hasMod(ev)) return;
      const hits = [...box.querySelectorAll('.hk-hit')];
      if (!hits.length || box.hidden) return;
      const at = hits.indexOf(document.activeElement);
      if (ev.key === 'ArrowDown' && (ev.target === input || at >= 0)) {
        ev.preventDefault(); hits[Math.min(hits.length - 1, at + 1)].focus();
      } else if (ev.key === 'ArrowUp' && at >= 0) {
        ev.preventDefault(); if (at === 0) input.focus(); else hits[at - 1].focus();
      } else if (ev.key === 'Escape' && (ev.target === input || at >= 0)) {
        input.value = ''; render(''); input.focus();
      }
    });
    return;
  }

  /* ───────────── flashcard page (all words) ───────────── */
  if (root.dataset.page === 'flash') { initFlashcards(JSON.parse($('hsk-data').textContent), () => {}, true, () => true); return; }

  /* ───────────── theme page ───────────── */
  const entries = JSON.parse($('hsk-data').textContent);
  const updateKnownCount = () => { $('hk-known-count').textContent = entries.filter((e) => known.has(e.n)).length; };

  /* tabs */
  const tabList = $('tab-list'), tabPrac = $('tab-practice');   // the All words page has no tabs (flashcards live on the level page)
  let fcApi = null, view = 'list';
  function showTab(which) {
    const list = which === 'list';
    view = list ? 'list' : 'practice';
    const vl = $('view-list'), vp = $('view-practice');
    vl.hidden = !list; vp.hidden = list;
    play(list ? vl : vp, [{ opacity: 0, transform: 'translateY(6px)' }, { opacity: 1, transform: 'none' }], 200);
    if (!tabList || !tabPrac) return;
    tabList.classList.toggle('on', list); tabPrac.classList.toggle('on', !list);
    tabList.setAttribute('aria-selected', list); tabPrac.setAttribute('aria-selected', !list);
    if (!list && fcApi) { fcApi.start(); fcApi.toCard(); }
  }
  if (tabList) tabList.addEventListener('click', () => showTab('list'));
  if (tabPrac) tabPrac.addEventListener('click', () => showTab('practice'));

  /* word list */
  const listEl = $('hk-list');
  const byN = new Map();                     // word number -> its row / tile on the page
  function section(ic, label, content, cls) {
    const s = el('div', 'hk-sec' + (cls ? ' ' + cls : ''));
    const h = el('div', 'hk-sec-label'); h.append(icon(ic), document.createTextNode(label));
    s.appendChild(h);
    if (typeof content === 'string') s.appendChild(el('div', 'hk-sec-text', content));
    else s.appendChild(content);
    return s;
  }
  function buildItem(e) {
    const item = el('div', 'hk-item'); item.id = 'w' + e.n;
    const row = el('button', 'hk-row'); row.type = 'button'; row.setAttribute('aria-expanded', 'false');
    const zh = el('span', 'hk-zh', e.hanzi); zh.lang = 'zh';
    const mid = el('span', 'hk-mid');
    mid.append(el('span', 'hk-py', e.pinyin), el('span', 'hk-id', e.arti));
    const flag = el('span', 'hk-flag'); flag.appendChild(icon('check'));
    const chev = el('span', 'hk-chev'); chev.appendChild(icon('down'));
    row.append(zh, mid, flag, chev);

    const det = el('div', 'hk-detail'); det.hidden = true;
    det.appendChild(section('parts', 'Components', e.parts));
    det.appendChild(section('bulb', 'Memory trick', e.trick));
    if (e.history) det.appendChild(section('history', 'Origin', e.history));
    if (e.words && e.words.length) {
      const ul = el('div', 'hk-words');
      e.words.forEach((w) => {
        const li = el('div', 'hk-word');
        const wz = el('span', 'hk-word-zh', w[0]); wz.lang = 'zh';
        li.append(wz, el('span', 'hk-word-py', w[1]), el('span', 'hk-word-id', w[2]));
        ul.appendChild(li);
      });
      det.appendChild(section('words', 'Example words', ul));
    }
    const sen = el('div', 'hk-sen');
    const s0 = el('div', 'hk-sen-zh', e.sentence[0]); s0.lang = 'zh';
    sen.append(s0, el('div', 'hk-sen-py', e.sentence[1]), el('div', 'hk-sen-id', e.sentence[2]));
    det.appendChild(section('quote', 'Example sentence', sen));
    if (e.note) det.appendChild(section('info', 'Note', e.note, 'hk-note'));

    const act = el('div', 'hk-act');
    function pill(ic, text, fn, cls) {
      const b = el('button', 'hk-pill' + (cls ? ' ' + cls : '')); b.type = 'button';
      b.append(icon(ic), document.createTextNode(text)); b.addEventListener('click', fn); return b;
    }
    if (canSpeak) {
      act.appendChild(pill('volume', 'Word', () => speak(e.hanzi)));
      act.appendChild(pill('volume', 'Sentence', () => speak(e.sentence[0])));
    }
    [['A−', -1, 'Smaller text'], ['A+', 1, 'Bigger text']].forEach(([label, dir, title]) => {
      const b = el('button', 'hk-pill', label); b.type = 'button'; b.title = title; b.dataset.zoom = dir; act.appendChild(b);
    });
    const rp = el('button', 'hk-pill', '🚩 Report'); rp.type = 'button'; rp.setAttribute('data-report', ''); rp._report = reportWord(e); act.appendChild(rp);
    const kb = el('button', 'hk-pill hk-pill-main'); kb.type = 'button';
    function paintKb() {
      const k = known.has(e.n);
      kb.replaceChildren(icon(k ? 'x' : 'check'), document.createTextNode(k ? 'Mark as not mastered' : 'Mark as mastered'));
      item.classList.toggle('known', k);
    }
    kb.addEventListener('click', () => {
      if (known.has(e.n)) known.delete(e.n); else known.add(e.n);
      save(); paintKb(); updateKnownCount();
      const main = byN.get(e.n); if (main && main !== item && main._paint) main._paint();   // the row / tile behind the popup
      push([{ n: e.n, known: known.has(e.n) }]);
    });
    paintKb();
    act.appendChild(kb);
    det.appendChild(act);

    row.addEventListener('click', () => {
      const open = !item.classList.contains('open');
      row.setAttribute('aria-expanded', open); item.classList.toggle('open', open);
      slide(det, open);
    });
    item._paint = paintKb;
    item._row = row; item._det = det;
    item.append(row, det);
    return item;
  }

  /* "All words" shows plain tiles of hanzi; a tap opens the details in a popup.
     The popup stays open while you move with ← / → (or the arrows, or a swipe): only its content slides. */
  const TILES = root.dataset.tiles === '1';
  let dlg = null, dlgCard = null, dlgBody = null, dlgCount = null, dlgPrev = null, dlgNext = null;
  let curN = null, opener = null, swipe = null;
  const visibleTiles = () => items.filter((i) => !i.hidden);
  function stepWord(dir) {
    if (!dlg) return;
    const vis = visibleTiles(), at = vis.findIndex((t) => t.id === 'w' + curN), to = vis[at + dir];
    if (to) showWord(to._entry, to, dir);
  }
  function updateNav() {                       // "12 / 300" and the enabled state of the two arrows
    const vis = visibleTiles(), at = vis.findIndex((t) => t.id === 'w' + curN);
    dlgCount.textContent = at < 0 ? vis.length + ' words' : (at + 1) + ' / ' + vis.length;
    dlgPrev.disabled = at <= 0; dlgNext.disabled = at < 0 || at >= vis.length - 1;
  }
  function showWord(e, tile, dir) {
    hush();
    curN = e.n; opener = tile;
    const src = buildItem(e), det = src.querySelector('.hk-detail');
    det.hidden = false;
    const head = el('div', 'hk-modal-head');
    const big = el('div', 'hk-modal-zh', e.hanzi); big.lang = 'zh';
    head.append(big, el('div', 'hk-modal-py', e.pinyin), el('div', 'hk-modal-id', e.arti));
    const wrap = el('div', 'hk-modal-inner'); wrap.append(head, det);
    dlgBody.replaceChildren(wrap);
    dlgBody.scrollTop = 0; dlgCard.scrollTop = 0;
    if (dir) play(wrap, [{ opacity: 0, transform: 'translateX(' + (dir > 0 ? 28 : -28) + 'px)' }, { opacity: 1, transform: 'none' }], 220);
    updateNav();
    if (tile && tile.scrollIntoView) { try { tile.scrollIntoView({ block: 'nearest' }); } catch (x) {} }   // the grid behind follows along
    try { history.replaceState(null, '', '#w' + e.n); } catch (x) {}
  }
  function openWord(e, tile) {
    if (dlg) { showWord(e, tile, 0); return; }
    dlg = el('div', 'hk-modal'); dlg.setAttribute('role', 'dialog'); dlg.setAttribute('aria-modal', 'true'); dlg.setAttribute('aria-label', 'Word details');
    dlgCard = el('div', 'hk-modal-card');
    const x = el('button', 'hk-modal-x'); x.type = 'button'; x.setAttribute('aria-label', 'Close (Esc)'); x.appendChild(icon('x'));
    const nav = el('div', 'hk-modal-nav');
    dlgPrev = el('button', 'hk-round'); dlgPrev.type = 'button'; dlgPrev.setAttribute('aria-label', 'Previous word (←)'); dlgPrev.title = 'Previous (←)'; dlgPrev.appendChild(icon('left'));
    dlgNext = el('button', 'hk-round'); dlgNext.type = 'button'; dlgNext.setAttribute('aria-label', 'Next word (→)'); dlgNext.title = 'Next (→)'; dlgNext.appendChild(icon('right'));
    dlgCount = el('span', 'hk-modal-count'); dlgCount.setAttribute('aria-live', 'polite');
    const keys = el('span', 'hk-modal-keys', '← → to move · Esc to close');
    const mid = el('div', 'hk-modal-mid'); mid.append(dlgCount, keys);
    nav.append(dlgPrev, mid, dlgNext);
    dlgBody = el('div', 'hk-modal-body');
    dlgCard.append(x, nav, dlgBody); dlg.appendChild(dlgCard); document.body.appendChild(dlg);
    document.body.classList.add('hk-lock');
    play(dlg, [{ opacity: 0 }, { opacity: 1 }], 160);
    play(dlgCard, [{ opacity: 0, transform: 'scale(.95) translateY(8px)' }, { opacity: 1, transform: 'none' }], 200);
    x.addEventListener('click', closeWord);
    dlgPrev.addEventListener('click', () => stepWord(-1));
    dlgNext.addEventListener('click', () => stepWord(1));
    dlg.addEventListener('click', (ev) => { if (ev.target === dlg) closeWord(); });
    /* swipe: a quick horizontal drag moves to the next / previous word (vertical drags still scroll) */
    dlgCard.addEventListener('touchstart', (ev) => { const t = ev.touches[0]; swipe = ev.touches.length === 1 ? { x: t.clientX, y: t.clientY, t: Date.now() } : null; }, { passive: true });
    dlgCard.addEventListener('touchend', (ev) => {
      if (!swipe) return;
      const t = ev.changedTouches[0], dx = t.clientX - swipe.x, dy = t.clientY - swipe.y, fast = Date.now() - swipe.t < 700;
      swipe = null;
      if (fast && Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy) * 1.6) stepWord(dx < 0 ? 1 : -1);
    }, { passive: true });
    showWord(e, tile, 0);
    x.focus({ preventScroll: true });
  }
  function closeWord() {
    if (!dlg) return;
    hush();
    const d = dlg, back = opener;
    dlg = null; swipe = null;
    document.body.classList.remove('hk-lock');
    try { history.replaceState(null, '', location.pathname + location.search); } catch (x) {}
    const fade = play(d, [{ opacity: 1 }, { opacity: 0 }], 140);
    play(dlgCard, [{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'scale(.97) translateY(6px)' }], 140);
    const gone = () => d.remove();
    if (fade) fade.onfinish = gone; else gone();
    if (back && back.focus) { try { back.focus({ preventScroll: true }); } catch (x) {} }
  }
  /* keep Tab inside the popup */
  document.addEventListener('keydown', (ev) => {
    if (!dlg || ev.key !== 'Tab') return;
    const f = [...dlg.querySelectorAll('button:not(:disabled), a[href]')].filter((n) => n.offsetParent !== null);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (!dlg.contains(document.activeElement)) { ev.preventDefault(); first.focus(); }
    else if (ev.shiftKey && document.activeElement === first) { ev.preventDefault(); last.focus(); }
    else if (!ev.shiftKey && document.activeElement === last) { ev.preventDefault(); first.focus(); }
  });

  function buildTile(e) {
    const t = el('button', 'hk-tile'); t.type = 'button'; t.id = 'w' + e.n;
    const z = el('span', 'hk-tile-zh', e.hanzi); z.lang = 'zh';
    t.append(z, el('span', 'hk-tile-py', e.pinyin));
    t._sync = () => t.classList.toggle('known', known.has(e.n));
    t._paint = t._sync; t._sync();
    t._entry = e;
    t.addEventListener('click', () => openWord(e, t));
    return t;
  }
  if (TILES) listEl.classList.add('hk-tiles');
  const items = entries.map(TILES ? buildTile : buildItem);
  items.forEach((i, idx) => { listEl.appendChild(i); byN.set(entries[idx].n, i); i._entry = entries[idx]; });

  /* list view: with a row open, ← / → open the previous / next word (one at a time, like flipping pages) */
  function stepRow(dir) {
    const vis = items.filter((i) => !i.hidden);
    const open = vis.findIndex((i) => i.classList.contains('open'));
    if (open < 0) return false;
    const to = vis[open + dir];
    if (!to) return true;
    vis[open]._row.click();
    to._row.click();
    try { to.scrollIntoView({ block: 'nearest', behavior: smooth }); } catch (e) {}
    return true;
  }

  const filterEl = $('hk-filter'), onlyUnknown = $('hk-only-unknown');
  function applyFilter() {
    const q = filterEl.value.trim(), nq = norm(q).replace(/\s/g, '');
    let shown = 0;
    entries.forEach((e, idx) => {
      let ok = true;
      if (q) ok = e.hanzi.includes(q) || norm(e.pinyin).replace(/\s/g, '').includes(nq) || norm(e.arti).includes(norm(q));
      if (ok && onlyUnknown.checked && known.has(e.n)) ok = false;
      items[idx].hidden = !ok; if (ok) shown++;
    });
    $('hk-empty').hidden = shown > 0;
    if (dlg) updateNav();                     // keep the popup counter right when the filter changes behind it
  }
  filterEl.addEventListener('input', applyFilter);
  onlyUnknown.addEventListener('change', applyFilter);
  updateKnownCount();
  onSync.push(() => { items.forEach((i) => i._paint && i._paint()); updateKnownCount(); applyFilter(); });

  /* one keyboard handler for the popup and the list; flashcards bring their own below */
  document.addEventListener('keydown', (ev) => {
    if (hasMod(ev) || isTyping(ev.target)) return;
    if (dlg) {
      if (ev.key === 'Escape') { ev.preventDefault(); closeWord(); }
      else if (ev.key === 'ArrowRight') { ev.preventDefault(); stepWord(1); }
      else if (ev.key === 'ArrowLeft') { ev.preventDefault(); stepWord(-1); }
      else if (ev.key === 'Home') { ev.preventDefault(); const v = visibleTiles(); if (v[0]) showWord(v[0]._entry, v[0], -1); }
      else if (ev.key === 'End') { ev.preventDefault(); const v = visibleTiles(); if (v.length) showWord(v[v.length - 1]._entry, v[v.length - 1], 1); }
      return;
    }
    if (view === 'list' && !TILES && (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft')) {
      if (stepRow(ev.key === 'ArrowRight' ? 1 : -1)) ev.preventDefault();
    }
  });

  if (location.hash && /^#w\d+$/.test(location.hash)) {      // open the word a search result pointed at
    const t = document.querySelector(location.hash + (TILES ? '' : ' .hk-row'));
    if (t) { t.click(); if (!TILES) t.scrollIntoView({ block: 'center' }); }
  }

  /* flashcards: used by the level page (all words) and by each theme page */
  function initFlashcards(entries, updateKnownCount, autostart, isActive) {
    if (!$('fc-card')) return null;           // this page has no flashcards
    const card = $('fc-card'), stage = $('fc-stage');
    let deck = [], pos = 0, gotIt = 0, mode = 'zh', onlyNew = true, swapToken = 0;
    const active = isActive || (() => view === 'practice' && !dlg);

    function buildDeck() { return onlyNew ? entries.filter((e) => !known.has(e.n)) : entries.slice(); }
    function showDeck(on) { $('fc').hidden = !on; }
    function start(shuffle) {
      deck = buildDeck();
      if (shuffle) for (let i = deck.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [deck[i], deck[j]] = [deck[j], deck[i]]; }
      pos = 0; gotIt = 0; swapToken++;
      $('fc-done').hidden = true;
      const none = deck.length === 0;
      $('fc-none').hidden = !none; showDeck(!none);
      if (!none) { paintFaces(); paintMeta(); play($('fc'), [{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'none' }], 220); }
    }
    function paintMeta() {
      $('fc-count').textContent = 'Card ' + (pos + 1) + ' of ' + deck.length;
      $('fc-known').textContent = known.size ? entries.filter((x) => known.has(x.n)).length + ' mastered' : '';
      $('fc-prog').style.width = ((pos + 1) / deck.length * 100) + '%';
      $('fc-prev').disabled = pos === 0;
      $('fc-speak').hidden = !canSpeak;
    }
    function paintFaces() {
      const e = deck[pos], zhMode = mode === 'zh';
      const f = $('fc-front'), b = $('fc-back');
      f.textContent = zhMode ? e.hanzi : e.arti;
      f.classList.toggle('is-zh', zhMode); if (zhMode) f.lang = 'zh'; else f.removeAttribute('lang');
      b.textContent = zhMode ? e.arti : e.hanzi;
      b.classList.toggle('is-zh', !zhMode); if (!zhMode) b.lang = 'zh'; else b.removeAttribute('lang');
      $('fc-back-sub').textContent = e.pinyin;
      $('fc-sen-zh').textContent = e.sentence[0];
      $('fc-sen-py').textContent = e.sentence[1];
      $('fc-sen-id').textContent = e.sentence[2];
      if ($('fc-report')) $('fc-report')._report = reportWord(e);
    }
    /* Show another card without a visible jump:
       - a flipped card turns back first, and the new words are only written once the card is edge-on,
         so the next answer never flashes during the turn;
       - then the new card slides in from the side it came from.
       Pressing keys quickly just collapses into the last card (swapToken). */
    function show(dir) {
      hush();
      paintMeta();                                            // counter, bar and the "previous" button update at once
      const token = ++swapToken;
      const swap = () => {
        if (token !== swapToken) return;
        paintFaces();
        play(stage, [{ opacity: 0, transform: 'translateX(' + (dir > 0 ? 36 : dir < 0 ? -36 : 0) + 'px)' }, { opacity: 1, transform: 'none' }], 230);
      };
      if (card.classList.contains('flipped')) {
        card.classList.remove('flipped');
        if (REDUCED) swap(); else setTimeout(swap, 190);
      } else swap();
    }
    function advance() { if (pos + 1 >= deck.length) finish(); else { pos++; show(1); } }
    function back() { if (pos > 0) { pos--; show(-1); } }
    function finish() {
      swapToken++; hush();
      showDeck(false); $('fc-done').hidden = false;
      $('fc-done-title').textContent = 'Nice work!';
      $('fc-done-sub').textContent = 'You marked ' + gotIt + ' of ' + deck.length + ' cards as mastered.';
      play($('fc-done'), [{ opacity: 0, transform: 'translateY(10px) scale(.98)' }, { opacity: 1, transform: 'none' }], 260);
      const r = $('fc-redo'); if (r) r.focus({ preventScroll: true });
    }
    function setKnown(n, on, miss) {
      if (on) known.add(n); else known.delete(n);
      save(); updateKnownCount();
      const item = { n, known: !!on }; if (miss) item.miss = true;        // "Not yet" also counts as a miss for the teacher's insights
      push([item]);
      const it = document.getElementById('w' + n); if (it && it._paint) it._paint();
    }
    const flip = () => card.classList.toggle('flipped');
    /* after a click on a button the focus moves to the card, so Space / the arrows keep working and
       Space can never press "Got it" or the Flashcards tab a second time by accident */
    const toCard = () => { if (!$('fc').hidden) { try { card.focus({ preventScroll: true }); } catch (e) {} } };
    card.addEventListener('click', flip);
    $('fc-next').addEventListener('click', () => { advance(); toCard(); });
    $('fc-prev').addEventListener('click', () => { back(); toCard(); });
    $('fc-know').addEventListener('click', () => { setKnown(deck[pos].n, true); gotIt++; advance(); toCard(); });
    $('fc-again').addEventListener('click', () => { setKnown(deck[pos].n, false, true); advance(); toCard(); });
    $('fc-speak').addEventListener('click', (ev) => { ev.stopPropagation(); speak(deck[pos].hanzi); });
    $('fc-redo').addEventListener('click', () => { start(); toCard(); });
    $('hk-shuffle').addEventListener('click', () => { start(true); toCard(); });
    document.querySelectorAll('.hk-seg-btn').forEach((b) => b.addEventListener('click', () => {
      mode = b.dataset.mode;
      document.querySelectorAll('.hk-seg-btn').forEach((x) => { const on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); });
      if (deck.length && !$('fc').hidden) {
        const was = card.classList.contains('flipped'), token = ++swapToken;
        card.classList.remove('flipped');
        if (was && !REDUCED) setTimeout(() => { if (token === swapToken) paintFaces(); }, 190); else paintFaces();
      }
    }));
    const chip = $('hk-practice-unknown');
    chip.addEventListener('click', () => {
      onlyNew = !onlyNew; chip.classList.toggle('on', onlyNew); chip.setAttribute('aria-pressed', onlyNew);
      start();
    });

    /* keyboard: ← previous · → next · Space / ↑ / ↓ flip. Works without focusing the card first. */
    document.addEventListener('keydown', (ev) => {
      if (hasMod(ev) || ev.defaultPrevented || !active() || $('fc').hidden || isTyping(ev.target)) return;
      const t = ev.target, onButton = t !== card && t.closest && t.closest('button, a, summary');
      if (ev.key === 'ArrowRight') { ev.preventDefault(); advance(); }
      else if (ev.key === 'ArrowLeft') { ev.preventDefault(); back(); }
      else if (ev.key === 'ArrowUp' || ev.key === 'ArrowDown') { ev.preventDefault(); flip(); }
      else if ((ev.key === ' ' || ev.key === 'Spacebar' || ev.key === 'Enter') && !onButton) { ev.preventDefault(); flip(); }
    });
    onSync.push(() => { if (!$('fc').hidden && deck.length) paintMeta(); });

    if (autostart) start();
    return { start, toCard };
  }

  fcApi = initFlashcards(entries, updateKnownCount, false);
  if (location.hash === '#flashcards' && tabPrac) showTab('practice');     // the "Flashcards" button on the level page
})();
