/* slides-present.js - the presenter. The teacher shares her screen and drives it; students only watch.
   One tap (or key) reveals one thing: the next line of a conversation, the next point, the answer of a question.
   Everything from the deck is written with textContent, never as HTML. */
(function () {
  'use strict';
  let slides = [];
  try { slides = JSON.parse(document.getElementById('deck-data').textContent) || []; } catch (e) { slides = []; }

  const $ = (id) => document.getElementById(id);
  let cfg = {};
  try { cfg = JSON.parse(($('deck-config') || {}).textContent) || {}; } catch (e) { cfg = {}; }
  const canPy = cfg.pinyin !== false, canMean = cfg.mean !== false;   // false = the teacher switched it off for students
  const stage = $('stage'), slideEl = $('slide'), hud = $('hud'), body = document.body;
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode */ } },
  };

  /* ---------- small helpers ---------- */
  function h(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function toast(msg) {
    let t = $('pz-toast');
    if (!t) { t = h('div', 'toast'); t.id = 'pz-toast'; body.appendChild(t); }
    t.textContent = msg; t.classList.add('show');
    clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove('show'), 3500);
  }
  function say(text) {
    if (!window.AudioKit) { toast('Sound is not available here.'); return; }
    window.AudioKit.speak(text, toast);
  }
  /* a Chinese sentence with its pinyin; the 🔊 reads it aloud */
  function zhBlock(item) {
    const wrap = h('div', 'zhwrap');
    const zh = h('div', 'zh', item.zh);
    zh.dataset.say = item.zh;
    const b = h('button', 'spk', '🔊');
    b.type = 'button'; b.setAttribute('aria-label', 'Read aloud'); b.tabIndex = -1;
    b.addEventListener('click', (e) => { e.stopPropagation(); say(item.zh); });
    zh.appendChild(b);
    wrap.appendChild(zh);
    if (item.pinyin) wrap.appendChild(h('div', 'py', item.pinyin));
    return wrap;
  }
  function head(s, scene) {
    const d = h('div', 's-head');
    d.appendChild(h('h2', 's-title', s.title));
    if (s.titlePinyin) d.appendChild(h('span', 'py', s.titlePinyin));   // for a title that is Chinese
    if (scene) d.appendChild(h('span', 's-scene', scene));
    return d;
  }

  /* "饭馆 (fànguǎn)" -> {zh: "饭馆", py: "fànguǎn"}: decks made before pinyin got its own field */
  const TONE = /[āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ]/i, CJK = /[\u4e00-\u9fff]/;
  function splitPinyin(t, explicit) {
    t = (t || '').trim();
    if (explicit) return { zh: t, py: explicit };
    const m = /^(.*?)\s*[（(]\s*([^()（）]+?)\s*[)）]\s*$/s.exec(t);
    if (m && CJK.test(m[1]) && (TONE.test(m[2]) || /[a-zü]+[1-5]\b/i.test(m[2]))) return { zh: m[1].trim(), py: m[2].trim() };
    return { zh: t, py: '' };
  }
  /* the same shuffle every time the slide is shown, and never the right order */
  function shuffled(arr, seed) {
    const a = arr.map((v, i) => [v, i]);
    let x = (seed + 1) * 9301 + 49297;
    const rnd = () => { x = (x * 9301 + 49297) % 233280; return x / 233280; };
    for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
    if (a.every((p, i) => p[1] === i)) a.push(a.shift());
    return a;
  }
  const letter = (i) => String.fromCharCode(65 + i);

  /* ---------- one builder per slide type; every element with class "fx" is one reveal step, in page order ---------- */
  const build = {
    title(s) {
      const r = h('div', 'k-title');
      r.appendChild(h('h1', 's-title', s.title));
      if (s.zh) r.appendChild(h('div', 'zh', s.zh));
      if (s.pinyin) r.appendChild(h('div', 'py', s.pinyin));
      if (s.subtitle) r.appendChild(h('div', 'sub', s.subtitle));
      return r;
    },

    conversation(s) {
      const r = h('div');
      r.appendChild(head(s, s.scene));
      const chat = h('div', 'chat');
      const sides = new Map();
      s.lines.forEach((ln) => {
        const key = ln.speaker || '';
        if (!sides.has(key)) sides.set(key, sides.size % 2);
        const turn = h('div', 'turn fx' + (sides.get(key) ? ' r' : ''));   // the whole turn (name + bubble) appears together
        if (ln.speaker) turn.appendChild(h('div', 'who', ln.speaker));
        const bubble = h('div', 'bubble');
        if (ln.id) {                       // Indonesian first, the Mandarin comes on the next tap
          turn.dataset.meanstep = '1';     // with "Arti" off this line is hidden, so its tap is skipped
          bubble.appendChild(h('div', 'id', ln.id));
          const zb = h('div', 'zhbox fx');
          zb.appendChild(zhBlock(ln));
          bubble.appendChild(zb);
        } else {
          bubble.classList.add('only-zh');
          bubble.appendChild(zhBlock(ln));
        }
        turn.appendChild(bubble);
        chat.appendChild(turn);
      });
      r.appendChild(chat);
      return r;
    },

    material(s) {
      const r = h('div');
      r.appendChild(head(s));
      const list = h('div', 'points');
      s.points.forEach((p) => {
        const d = h('div', 'pt fx');
        if (p.text) d.appendChild(h('div', 'pt-text', p.text));
        p.examples.forEach((e) => {
          const ex = h('div', 'ex');
          ex.appendChild(zhBlock(e));
          if (e.id) ex.appendChild(h('div', 'mean', e.id));
          d.appendChild(ex);
        });
        list.appendChild(d);
      });
      r.appendChild(list);
      return r;
    },

    vocab(s) {
      const r = h('div');
      r.appendChild(head(s));
      const grid = h('div', 'vgrid');
      s.items.forEach((it) => {
        const c = h('div', 'vcard fx');
        c.appendChild(zhBlock(it));
        if (it.id) c.appendChild(h('div', 'id mean', it.id));
        if (it.note) c.appendChild(h('div', 'vnote', it.note));
        grid.appendChild(c);
      });
      r.appendChild(grid);
      return r;
    },

    story(s) {
      const r = h('div');
      r.appendChild(head(s));
      s.paragraphs.forEach((p) => {
        const d = h('div', 'para fx');
        d.appendChild(zhBlock(p));
        if (p.id) d.appendChild(h('div', 'mean', p.id));
        r.appendChild(d);
      });
      return r;
    },

    question(s) {
      const r = h('div');
      const q = splitPinyin(s.question, s.questionPinyin);
      r.appendChild(h('div', 'q-text', q.zh));
      if (q.py) r.appendChild(h('div', 'q-py py', q.py));
      if (s.questionMeaning) r.appendChild(h('div', 'q-mean mean', s.questionMeaning));
      const opts = h('div', 'opts');
      s.options.forEach((o, i) => {
        const part = splitPinyin(o, (s.optionsPinyin || [])[i]);       // old decks: pinyin written inside the option
        const d = h('div', 'opt' + ((s.answers || []).includes(o) ? ' right' : ''));
        d.appendChild(h('b', '', letter(i)));
        const body = h('span', 'opt-body');
        body.appendChild(h('span', 'opt-zh', part.zh));
        if (part.py) body.appendChild(h('span', 'py opt-py', part.py));
        const idn = (s.optionsMeaning || [])[i];
        if (idn) body.appendChild(h('span', 'mean opt-mean', idn));
        d.appendChild(body);
        opts.appendChild(d);
      });
      r.appendChild(opts);
      if ((s.answers || []).length) r.appendChild(h('div', 'explain fx', s.explanation || ''));   // the answer step: highlights the right option, shows why
      return r;
    },

    pattern(s) {                         // a sentence pattern as a formula, then its examples one by one
      const r = h('div');
      r.appendChild(head(s));
      r.appendChild(h('div', 'formula', s.formula));
      if (s.note) r.appendChild(h('div', 'pt-text pnote', s.note));
      const list = h('div', 'points');
      s.examples.forEach((e) => {
        const d = h('div', 'pt fx');
        d.appendChild(zhBlock(e));
        if (e.id) d.appendChild(h('div', 'mean', e.id));
        list.appendChild(d);
      });
      r.appendChild(list);
      return r;
    },

    fill(s) {                            // a sentence with a blank; the tap fills it in and shows pinyin + meaning
      const r = h('div');
      r.appendChild(head(s, s.instruction));
      const list = h('div', 'rows');
      s.items.forEach((it, i) => {
        const row = h('div', 'qrow');
        row.appendChild(h('span', 'num', String(i + 1)));
        const body = h('div', 'qbody');
        const at = it.zh.indexOf('＿＿');
        const zh = h('div', 'zh');
        zh.appendChild(document.createTextNode(it.zh.slice(0, at)));
        const hasAnswer = !!it.answer;           // students may not have it
        const slot = h('span', 'slot'), blank = h('span', 'blank', '＿＿'), ans = h('span', 'ans fxs', it.answer || '');
        slot.append(blank, ans);                 // both sit in the same place, so nothing jumps when the answer comes
        zh.appendChild(slot);
        zh.appendChild(document.createTextNode(it.zh.slice(at + 2)));
        body.appendChild(zh);
        // pinyin (answer left blank) and meaning are there from the start; the tap swaps in the full pinyin
        const on = [ans], off = [blank];
        if (it.hintPinyin || it.pinyin) {
          const line = h('div', 'py'), both = h('span', 'fill-py');
          const hint = h('span', '', it.hintPinyin || ''), full = h('span', 'fxs', it.pinyin || '');
          both.append(hint, full); line.appendChild(both); body.appendChild(line);
          if (it.pinyin) { on.push(full); off.push(hint); }
        }
        if (it.id) body.appendChild(h('div', 'mean', it.id));
        if (!hasAnswer) { row.appendChild(body); list.appendChild(row); return; }
        const rev = h('div', 'reveal fx');
        rev._on = on; rev._off = off;
        rev.dataset.say = it.zh.replace('＿＿', it.answer);
        body.appendChild(rev);
        row.appendChild(body);
        list.appendChild(row);
      });
      r.appendChild(list);
      return r;
    },

    reorder(s) {                         // scrambled words; the tap shows the right sentence
      const r = h('div');
      r.appendChild(head(s, s.instruction));
      const list = h('div', 'rows');
      s.items.forEach((it, i) => {
        const row = h('div', 'qrow');
        row.appendChild(h('span', 'num', String(i + 1)));
        const body = h('div', 'qbody');
        const chips = h('div', 'chips');
        (it.scrambled ? it.chunks.map((c, k) => [c, k]) : shuffled(it.chunks, i)).forEach(([c, k]) => {
          const chip = h('span', 'chip'), py = (it.chunksPinyin || [])[k];
          chip.appendChild(h('span', '', c));
          if (py) chip.appendChild(h('span', 'py', py));
          chips.appendChild(chip);
        });
        body.appendChild(chips);
        if (it.id) body.appendChild(h('div', 'mean', it.id));
        if (!it.zh) { row.appendChild(body); list.appendChild(row); return; }     // students without the answer
        const rev = h('div', 'reveal fx');
        rev.appendChild(zhBlock({ zh: it.zh, pinyin: it.pinyin }));
        body.appendChild(rev);
        row.appendChild(body);
        list.appendChild(row);
      });
      r.appendChild(list);
      return r;
    },

    match(s) {                           // Chinese on the left, shuffled meanings on the right; each tap shows one pair
      const r = h('div');
      r.appendChild(head(s, s.instruction));
      const grid = h('div', 'matchgrid');
      const left = h('div', 'mcol'), right = h('div', 'mcol');
      if (s.right) {                            // already separated by the server
        s.left.forEach((p, i) => {
          const it = h('div', 'mitem');
          it.appendChild(h('span', 'num', String(i + 1)));
          const z = zhBlock(p); z.classList.add('mgrow');
          it.appendChild(z);
          left.appendChild(it);
        });
        s.right.forEach((m, k) => {
          const it = h('div', 'mitem mright');
          it.appendChild(h('b', 'letter', letter(k)));
          it.appendChild(h('span', '', m));
          right.appendChild(it);
        });
        grid.append(left, right);
        r.appendChild(grid);
        return r;
      }
      const rightEls = [], place = [];
      shuffled(s.pairs, 3).forEach(([p, orig], k) => {
        const it = h('div', 'mitem mright');
        it.appendChild(h('b', 'letter', letter(k)));
        it.appendChild(h('span', '', p.id));
        right.appendChild(it);
        rightEls[orig] = it; place[orig] = letter(k);
      });
      s.pairs.forEach((p, i) => {
        const it = h('div', 'mitem');
        it.appendChild(h('span', 'num', String(i + 1)));
        const z = zhBlock(p); z.classList.add('mgrow');
        it.appendChild(z);
        const badge = h('b', 'mbadge fx', '→ ' + place[i]);
        badge._on = [rightEls[i]];
        it.appendChild(badge);
        left.appendChild(it);
      });
      grid.append(left, right);
      r.appendChild(grid);
      return r;
    },
  };

  /* ---------- state ---------- */
  let idx = 0, step = 0, steps = [];
  const clamp = (n) => Math.max(0, Math.min(slides.length - 1, n));

  /* the picture of a slide: beside the text, under it, or big above the content */
  function withPicture(s, content) {
    const pic = s.image;
    if (!pic) return content;
    const fig = h('figure', 'pic');
    const position = s.type === 'conversation' && pic.position === 'penuh' ? 'kanan' : pic.position;    // a long dialogue has no room above it
    if (pic.url) {
      const img = h('img');
      img.alt = pic.desc || '';
      img.addEventListener('load', () => { if (img.isConnected) fit(); });
      img.src = pic.url;
      fig.appendChild(img);
    } else {                                  // only the teacher gets a picture that has no file yet
      fig.appendChild(h('div', 'pic-missing', '🖼 Gambar belum diunggah: ' + pic.name));
    }
    if (position === 'penuh') {
      fig.classList.add('pic-big');
      const long = s.type === 'story' || s.type === 'vocab';             // there the picture goes right under the heading
      content.insertBefore(fig, content.querySelector('.opts, .formula, .points') || (long ? content.children[1] : null) || null);
      return content;
    }
    const wrap = h('div', 'withpic pos-' + (position || 'kanan'));
    wrap.append(content, fig);
    return wrap;
  }

  function fit() {                         // shrink the text until the whole slide fits the screen
    const kid = slideEl.firstElementChild;
    if (!kid) return;
    const cs = getComputedStyle(stage);
    let room = stage.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    if (kid.querySelector('.pic')) room -= 2 * Math.max(0, hud.offsetHeight - parseFloat(cs.paddingTop));   // stay clear of the toolbar
    let v = 1;
    slideEl.style.setProperty('--fs', 1);
    slideEl.style.setProperty('--zoom', 1);       // fit at normal size first, then apply the chosen text size
    const floor = window.innerWidth <= 700 ? 0.85 : 0.45;   // on a phone: scroll rather than tiny text
    let p = 1;                                    // pictures give up space before the text does
    slideEl.style.setProperty('--ph', 1);
    while (kid.querySelector('.pic img') && p > 0.5 && kid.offsetHeight > room) { p -= 0.05; slideEl.style.setProperty('--ph', p.toFixed(2)); }
    while (v > floor && kid.offsetHeight > room) { v -= 0.04; slideEl.style.setProperty('--fs', v.toFixed(2)); }
    slideEl.style.setProperty('--zoom', zoom);
  }
  const SIZES = [0.8, 1, 1.15, 1.3, 1.5, 1.75, 2];
  let zoom = parseFloat(store.get('slidesZoom', '1')) || 1;
  if (!SIZES.includes(zoom)) zoom = 1;
  if ($('b-font')) $('b-font').value = String(zoom);
  const sizeStep = (dir) => setZoom(SIZES[Math.min(SIZES.length - 1, Math.max(0, SIZES.indexOf(zoom) + dir))]);
  function setZoom(z) {
    zoom = z;
    if ($('b-font')) $('b-font').value = String(z);
    store.set('slidesZoom', String(zoom));
    fit();
    toast('Text size ' + Math.round(zoom * 100) + '%');
  }

  function paint() {
    steps.forEach((e, i) => {
      const on = i < step;
      e.classList.toggle('on', on);
      (e._on || []).forEach((x) => x.classList.toggle('on', on));      // follow the step: the filled-in answer, the matched meaning
      (e._off || []).forEach((x) => x.classList.toggle('gone', on));   // ...and what the step replaces: the blank
    });
    slideEl.dataset.step = step;
    const frac = steps.length ? step / steps.length : 1;
    $('barfill').style.width = (((idx + frac) / slides.length) * 100).toFixed(1) + '%';
    $('count').textContent = (idx + 1) + ' / ' + slides.length;
  }

  function mount(i, stepTo) {
    idx = clamp(i);
    const s = slides[idx];
    slideEl.dataset.step = 0;                 // before the new slide is styled, or its answer flashes green
    stage.scrollTop = 0;
    slideEl.replaceChildren(withPicture(s, (build[s.type] || build.title)(s)));
    slideEl.classList.remove('enter'); void slideEl.offsetWidth; slideEl.classList.add('enter');
    steps = [...slideEl.querySelectorAll('.fx')];
    step = stepTo === 'all' ? steps.length : (stepTo || 0);
    paint(); fit();
    try { history.replaceState(null, '', '#' + (idx + 1)); } catch (e) { /* optional */ }
  }

  // a step that only shows an Indonesian line means nothing while "Arti" is off: do not stop on it
  const skippable = (i) => body.classList.contains('no-mean') && steps[i] && steps[i].dataset.meanstep;
  const follow = () => { if (zoom > 1 && step > 0 && steps[step - 1]) steps[step - 1].scrollIntoView({ block: 'nearest' }); };   // big text can push it below the screen
  function next() {
    if (step < steps.length) { step++; while (step < steps.length && skippable(step - 1)) step++; paint(); follow(); }
    else if (idx < slides.length - 1) mount(idx + 1, 0);
  }
  function prev() {
    if (step > 0) { step--; while (step > 0 && skippable(step - 1)) step--; paint(); }
    else if (idx > 0) mount(idx - 1, 'all');
  }
  function showAll() { step = steps.length; paint(); }

  function isShown(e) {                    // not hidden inside a step that has not come yet
    for (let n = e; n && n !== slideEl; n = n.parentElement) {
      if (n.classList.contains('fx') && !n.classList.contains('on')) return false;
    }
    return true;
  }
  function speakLast() {
    const list = [...slideEl.querySelectorAll('[data-say]')].filter(isShown);
    if (!list.length) { toast('Nothing to read aloud on this slide.'); return; }
    say(list[list.length - 1].dataset.say);
  }

  /* ---------- toggles ---------- */
  function setFlag(cls, btn, on) {
    body.classList.toggle(cls, !on);
    if ($(btn)) $(btn).classList.toggle('on', on);
    fit();
  }
  let pyOn = canPy && store.get('slidesPinyin', '1') === '1';
  let meanOn = canMean && store.get('slidesMean', '1') === '1';
  function togglePy() { if (!canPy) return; pyOn = !pyOn; store.set('slidesPinyin', pyOn ? '1' : '0'); setFlag('no-py', 'b-py', pyOn); }
  function toggleMean() {
    if (!canMean) return;
    meanOn = !meanOn; store.set('slidesMean', meanOn ? '1' : '0'); setFlag('no-mean', 'b-mean', meanOn);
    if (step > 0 && step < steps.length && skippable(step - 1)) { step++; paint(); }   // do not leave an empty bubble on screen
  }
  function toggleTheme() {
    const r = document.documentElement;
    const t = r.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    r.setAttribute('data-theme', t); store.set('slidesTheme', t);
  }
  function toggleFs() {
    if (document.fullscreenElement) document.exitFullscreen();
    else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => toast('Full screen is not allowed here.'));
  }
  function paintSound() {
    const off = window.AudioKit && window.AudioKit.muted();
    $('b-sound').textContent = off ? '🔇' : '🔊';
    $('b-sound').classList.toggle('on', !off);
  }
  function toggleSound() { if (window.AudioKit) { window.AudioKit.setMuted(!window.AudioKit.muted()); paintSound(); } }
  function toggleBlank() { $('blank').hidden = !$('blank').hidden; }

  /* ---------- overlays ---------- */
  const ov = $('overview'), help = $('help');
  const overlayOpen = () => !ov.hidden || !help.hidden;
  function closeOverlays() { ov.hidden = true; help.hidden = true; }
  const TYPE_NAMES = { title: 'Title', conversation: 'Conversation', material: 'Material', pattern: 'Pattern', vocab: 'Vocabulary', story: 'Story', question: 'Question', fill: 'Fill the blank', reorder: 'Reorder', match: 'Matching' };
  function openOverview() {
    const list = $('ov-list');
    list.replaceChildren();
    slides.forEach((s, i) => {
      const li = h('li'), b = h('button', i === idx ? 'cur' : '');
      b.type = 'button';
      b.appendChild(h('span', 'n', String(i + 1)));
      b.appendChild(h('span', '', (s.title || s.question || TYPE_NAMES[s.type] || '').slice(0, 70)));
      b.appendChild(h('span', 't', TYPE_NAMES[s.type] || s.type));
      b.addEventListener('click', () => { closeOverlays(); mount(i, 0); });
      li.appendChild(b); list.appendChild(li);
    });
    help.hidden = true; ov.hidden = false;
    const cur = list.querySelector('.cur'); if (cur) cur.scrollIntoView({ block: 'center' });
  }
  [ov, help].forEach((o) => o.addEventListener('click', (e) => { if (e.target === o) closeOverlays(); }));

  /* ---------- the bar at the top hides itself so the class never sees it ---------- */
  let idleTimer = null, overHud = false;
  function wake() {
    hud.classList.remove('idle');
    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => { if (!overHud && document.activeElement !== $('b-font')) hud.classList.add('idle'); }, 2500);
  }
  hud.addEventListener('mouseenter', () => { overHud = true; });
  hud.addEventListener('mouseleave', () => { overHud = false; wake(); });
  document.addEventListener('mousemove', wake);

  /* ---------- input ---------- */
  stage.addEventListener('click', (e) => {
    if (e.target.closest('.spk')) return;
    (e.clientX < window.innerWidth * 0.28) ? prev() : next();
  });
  $('blank').addEventListener('click', toggleBlank);
  const wire = (id, fn) => $(id) && $(id).addEventListener('click', (e) => { fn(); e.currentTarget.blur(); });
  wire('b-prev', prev); wire('b-next', next); wire('b-all', showAll); wire('b-py', togglePy); wire('b-mean', toggleMean);
  wire('b-sound', toggleSound); wire('b-ov', openOverview); wire('b-theme', toggleTheme); wire('b-fs', toggleFs);
  wire('b-help', () => { ov.hidden = true; help.hidden = !help.hidden; });
  if ($('b-font')) $('b-font').addEventListener('change', (e) => { setZoom(Number(e.target.value)); e.target.blur(); wake(); });
  if ($('b-report')) $('b-report')._report = () => ({
    source: 'slide', ref: hud.dataset.deck + ':' + idx,
    title: (document.title.split(' · ')[0] + ' - slide ' + (idx + 1)),
  });

  document.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.target.tagName === 'SELECT') return;     // arrows choose a font size there, not a slide
    const k = e.key;
    if (k === 'Escape') { if (overlayOpen()) closeOverlays(); else if (!$('blank').hidden) toggleBlank(); return; }
    if ((k === ' ' || k === 'Enter') && e.target.closest('button, a')) return;   // let a focused button do its own thing
    if (overlayOpen() && !['o', 'O', '?', 'b', 'B'].includes(k)) return;
    switch (k) {
      case 'ArrowRight': case 'PageDown': case ' ': case 'Enter': case 'ArrowDown': next(); break;
      case 'ArrowLeft': case 'PageUp': case 'ArrowUp': case 'Backspace': prev(); break;
      case 'Home': mount(0, 0); break;
      case 'End': mount(slides.length - 1, 'all'); break;
      case 'a': case 'A': showAll(); break;
      case 'p': case 'P': togglePy(); break;
      case 'm': case 'M': toggleMean(); break;
      case 's': case 'S': speakLast(); break;
      case 'b': case 'B': toggleBlank(); break;
      case 'o': case 'O': ov.hidden ? openOverview() : closeOverlays(); break;
      case 't': case 'T': toggleTheme(); break;
      case 'f': case 'F': toggleFs(); break;
      case '+': case '=': sizeStep(1); break;
      case '-': case '_': sizeStep(-1); break;
      case '0': setZoom(1); break;
      case 'r': case 'R': $('b-report').click(); break;
      case '?': help.hidden = !help.hidden; ov.hidden = true; break;
      default: return;
    }
    e.preventDefault();
  });

  let touchX = null;                       // swipe on a tablet
  stage.addEventListener('touchstart', (e) => { touchX = e.changedTouches[0].clientX; }, { passive: true });
  stage.addEventListener('touchend', (e) => {
    if (touchX === null) return;
    const dx = e.changedTouches[0].clientX - touchX; touchX = null;
    if (Math.abs(dx) > 60) { dx < 0 ? next() : prev(); e.preventDefault(); }
  });

  window.addEventListener('hashchange', () => {   // typing #5 in the address bar jumps to slide 5
    const n = parseInt((location.hash || '').slice(1), 10);
    if (!isNaN(n) && n - 1 !== idx) mount(n - 1, 0);
  });
  window.addEventListener('resize', fit);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);

  /* ---------- start ---------- */
  if (!slides.length) { slideEl.appendChild(h('div', 'k-title', 'This deck has no slides.')); return; }
  setFlag('no-py', 'b-py', pyOn);
  setFlag('no-mean', 'b-mean', meanOn);
  paintSound();
  const start = parseInt((location.hash || '').slice(1), 10);
  mount(isNaN(start) ? 0 : start - 1, 0);
  wake();
})();
