/* speaking.js - the "Speaking in real life · Taiwan" lesson page: character / pinyin / meaning switches, Taiwan-voice
   playback (server /tts with the Taiwan voices, browser voice as a fallback), play-all and practice mode. */
(function () {
  'use strict';
  const root = document.getElementById('sp-root');
  if (!root) return;
  const $ = (id) => document.getElementById(id);
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode */ } },
  };

  function toast(msg) {
    let t = document.querySelector('.toast-sp');
    if (!t) { t = document.createElement('div'); t.className = 'toast-sp'; document.body.appendChild(t); }
    t.textContent = msg; t.hidden = false;
    clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; }, 3500);
  }

  /* ------------------------------------------------ switches ------------------------------------------------ */
  const state = {
    script: store.get('spkScript', 'tw'),
    py: store.get('spkPy', '1') === '1',
    mean: store.get('spkMean', '1') === '1',
    slow: store.get('spkSlow', '0') === '1',
    practice: false,
  };
  if (!['tw', 'cn', 'both'].includes(state.script)) state.script = 'tw';

  function paint() {
    root.dataset.script = state.script;
    root.classList.toggle('no-py', !state.py);
    root.classList.toggle('no-mean', !state.mean);
    root.classList.toggle('practice', state.practice);
    document.querySelectorAll('.sp-seg button').forEach((b) => b.classList.toggle('on', b.dataset.script === state.script));
    $('sp-py').checked = state.py; $('sp-mean').checked = state.mean; $('sp-slow').checked = state.slow;
    $('sp-practice').setAttribute('aria-pressed', String(state.practice));
    $('sp-practice').textContent = state.practice ? '✓ Mode latihan' : '🎤 Mode latihan';
  }
  document.querySelectorAll('.sp-seg button').forEach((b) => b.addEventListener('click', () => { state.script = b.dataset.script; store.set('spkScript', state.script); paint(); }));
  $('sp-py').addEventListener('change', (e) => { state.py = e.target.checked; store.set('spkPy', state.py ? '1' : '0'); paint(); });
  $('sp-mean').addEventListener('change', (e) => { state.mean = e.target.checked; store.set('spkMean', state.mean ? '1' : '0'); paint(); });
  $('sp-slow').addEventListener('change', (e) => { state.slow = e.target.checked; store.set('spkSlow', state.slow ? '1' : '0'); paint(); });
  $('sp-practice').addEventListener('click', () => {
    state.practice = !state.practice;
    document.querySelectorAll('.sp-line.shown').forEach((l) => l.classList.remove('shown'));
    paint();
  });
  // in practice mode a tap on a line checks the answer (the speaker button still plays the sound)
  $('sp-dialogue').addEventListener('click', (e) => {
    if (!state.practice || e.target.closest('.sp-spk')) return;
    const line = e.target.closest('.sp-line');
    if (line) line.classList.toggle('shown');
  });

  /* ------------------------------------------------ sound ------------------------------------------------ */
  const player = new Audio();           // one element, re-used: phones allow it after the first tap
  player.preload = 'auto';
  let token = 0;                        // every new request cancels the one before it
  let current = null;
  let cancel = null;                    // ends the sentence that is playing right now (resolves its promise)

  const clean = (t) => (t || '').replace(/[（(][^）)]*[）)]/g, '').replace(/[…・]+/g, ' ').replace(/[‘’“”「」『』]/g, '').replace(/\s*\/\s*/g, '，').replace(/\s+/g, ' ').trim();
  function src(text, voice) {
    let u = '/tts?q=' + encodeURIComponent(clean(text));
    if (voice && voice !== 'cn') u += '&v=' + voice;       // "cn" = the normal (mainland) voice, to hear the contrast
    if (state.slow) u += '&r=slow';
    return u;
  }
  function mark(el, on) { if (el) el.classList.toggle('playing', on); }

  function browserVoice(text, lang) {                       // fallback when the server voice is not available
    return new Promise((resolve) => {
      if (!('speechSynthesis' in window)) { resolve(false); return; }
      const u = new SpeechSynthesisUtterance(clean(text));
      u.lang = lang; u.rate = state.slow ? 0.6 : 0.85;
      u.onend = () => resolve(true); u.onerror = () => resolve(false);
      window.speechSynthesis.cancel(); window.speechSynthesis.speak(u);
    });
  }

  /* plays one element (a line, a phrase or one side of a Taiwan/Beijing pair); resolves when it ends */
  function playEl(el, my) {
    return new Promise((resolve) => {
      const text = el.dataset.say, voice = el.dataset.voice;
      if (!text) { resolve(false); return; }
      if (window.AudioKit && typeof window.AudioKit.muted === 'function' && window.AudioKit.muted()) { toast('Suara sedang dimatikan.'); resolve(false); return; }
      mark(current, false); current = el; mark(el, true);
      let done = false;
      const finish = (ok) => { if (done) return; done = true; player.onended = player.onerror = null; mark(el, false); resolve(ok); };
      let fell = false;
      const fallback = async () => {
        if (fell) return;                     // an <audio> error and a rejected play() can both arrive
        fell = true;
        if (my !== token) { finish(false); return; }
        const ok = await browserVoice(text, voice === 'cn' ? 'zh-CN' : 'zh-TW');
        if (!ok && my === token) toast('Suara tidak bisa diputar sekarang. Coba lagi sebentar.');
        finish(ok);
      };
      cancel = () => finish(false);
      player.onended = () => finish(true);
      player.onerror = fallback;
      player.src = src(text, voice);
      const p = player.play();
      if (p && p.catch) p.catch(fallback);
    });
  }

  function stopAll() {
    token++;
    if (cancel) { const c = cancel; cancel = null; c(); }
    player.pause(); player.onended = player.onerror = null;
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    mark(current, false); current = null;
    $('sp-play').textContent = '▶ Putar semua';
    playingAll = false;
  }

  document.addEventListener('click', (e) => {
    const b = e.target.closest('.sp-spk');
    if (!b || !root.contains(b)) return;
    const el = b.closest('[data-say]');
    if (!el) return;
    stopAll();
    playEl(el, token);
  });

  let playingAll = false;
  $('sp-play').addEventListener('click', async () => {
    if (playingAll) { stopAll(); return; }
    stopAll();
    playingAll = true; $('sp-play').textContent = '⏹ Berhenti';
    const my = token;
    for (const line of document.querySelectorAll('#sp-dialogue .sp-line')) {
      if (my !== token) break;
      line.scrollIntoView({ block: 'center', behavior: 'smooth' });
      const ok = await playEl(line, my);
      if (!ok || my !== token) break;
      await new Promise((r) => setTimeout(r, 350));
    }
    if (my === token) stopAll();
  });

  window.addEventListener('pagehide', stopAll);
  paint();
})();
