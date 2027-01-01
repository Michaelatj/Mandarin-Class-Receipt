/* audio-kit.js - one place for every sound on the site, made to work on phones.
   Why phones stayed silent before:
   - iPhone and Android only let a page make sound after a tap. An AudioContext created later (for example after a
     server answer) stays "suspended" for ever, so the right/wrong tones and the streak music never played.
   - Read-aloud (speechSynthesis) was started after a timer, which iPhone no longer counts as the tap, and the
     code refused to speak when the Chinese voice was not named "zh" (Android names it "cmn-CN" or "Mandarin").
   This file unlocks sound on the first tap, and gives window.AudioKit.ctx() and window.AudioKit.speak(). */
(function () {
  'use strict';
  const AC = window.AudioContext || window.webkitAudioContext;
  let ac = null, unlocked = false;

  /* mute switch: saved on this device, one switch for every game, quiz and celebration */
  let off = false;
  try { off = localStorage.getItem('soundOff') === '1'; } catch (e) { /* private mode */ }
  const muted = () => off;
  function setMuted(v) {
    off = !!v;
    try { localStorage.setItem('soundOff', off ? '1' : '0'); } catch (e) { /* optional */ }
    if (off && 'speechSynthesis' in window) { try { speechSynthesis.cancel(); } catch (e) { /* optional */ } }
    if (off && fb) { try { fb.pause(); } catch (e) { /* optional */ } }
    document.querySelectorAll('[data-sound-toggle]').forEach(paintToggle);
    const box = document.getElementById('gm-sound'); if (box) box.checked = !off;
  }
  function paintToggle(b) {
    b.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9v6h4l5 4V5L8 9z' + (off ? 'M17 9l5 6M22 9l-5 6' : 'M16 9a4 4 0 010 6M19 6a8 8 0 010 12') + '"/></svg>';
    b.setAttribute('aria-pressed', off ? 'true' : 'false');
    b.setAttribute('aria-label', off ? 'Sound is off. Tap to turn it on.' : 'Sound is on. Tap to turn it off.');
    b.title = off ? 'Sound off' : 'Sound on';
  }
  // a small button in the menu, next to "Log out", on every page that has the menu
  function addToggle() {
    const out = document.querySelector('.app-sidebar .sidebar-logout');
    if (!out || document.querySelector('.app-sidebar [data-sound-toggle]')) return;
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'sound-toggle'; b.setAttribute('data-sound-toggle', '');
    b.onclick = () => setMuted(!off);
    paintToggle(b);
    out.parentNode.insertBefore(b, out);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', addToggle); else addToggle();

  function ctx() {
    if (!AC || off) return null;
    try {
      ac = ac || new AC();
      if (ac.state !== 'running' && ac.resume) ac.resume();
    } catch (e) { return null; }
    return ac;
  }

  const ss = 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window ? window.speechSynthesis : null;
  let voices = [];
  function loadVoices() { try { voices = ss ? (ss.getVoices() || []) : []; } catch (e) { voices = []; } }
  if (ss) { loadVoices(); if (ss.addEventListener) ss.addEventListener('voiceschanged', loadVoices); }

  /* the first tap anywhere: wake the audio engine with one silent sample */
  function unlock() {
    if (unlocked) return;
    const c = ctx();
    if (c) {
      try {
        const b = c.createBuffer(1, 1, 22050), s = c.createBufferSource();
        s.buffer = b; s.connect(c.destination); s.start(0);
      } catch (e) { /* optional */ }
    }
    unlocked = !c || c.state === 'running' || c.state === undefined;
    if (unlocked) ['pointerdown', 'touchend', 'click', 'keydown'].forEach((t) => document.removeEventListener(t, unlock, true));
  }
  ['pointerdown', 'touchend', 'click', 'keydown'].forEach((t) => document.addEventListener(t, unlock, true));
  // coming back to the tab (or unlocking the phone) suspends the engine again
  document.addEventListener('visibilitychange', () => { if (!document.hidden && ac && ac.state !== 'running') ctx(); });

  /* ---- read aloud ---- */
  const isZh = (v) => /^(zh|cmn)/i.test(v.lang) || /chinese|mandarin|中文|普通话|國語|国语/i.test(v.name);
  function pickVoice() {
    const zh = voices.filter((v) => isZh(v) && !/yue|zh[-_]hk|cantonese|粤|廣東/i.test(v.lang + ' ' + v.name));
    return zh.find((v) => /zh[-_]cn|cmn[-_](hans[-_])?cn|hans/i.test(v.lang)) || zh[0] || null;
  }
  // short pieces: Android Chrome cuts off a long utterance after about 15 seconds
  const pieces = (t) => (String(t).match(/[^，,。！？!?；;\n]+[，,。！？!?；;]?/g) || [String(t)]).map((s) => s.trim()).filter(Boolean);

  /* Phones fail in three quiet ways, so speak() tries more than once before it gives up:
     1. A named voice (u.voice) can be a network or not-yet-downloaded voice: no error, no sound. Next try: language only.
     2. Android Chrome stalls when several utterances are queued at once. We play the pieces one after another.
     3. ss.speaking can stay false even while Android is talking, so success is judged by the start/boundary events. */
  let runId = 0;

  /* Last resort: some phones have no Mandarin voice at all, so read-aloud can never work there.
     Then we play a spoken clip from an online text-to-speech address through a normal audio element.
     The element is "unlocked" during the tap (a silent clip), because phones refuse to play later otherwise. */
  let fb = null, fbPrimed = false;
  const SILENT = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=';
  function primeFallback() {
    if (fbPrimed) return;
    try {
      fb = fb || new Audio();
      fb.src = SILENT;
      const p = fb.play(); if (p && p.catch) p.catch(() => {});
      fbPrimed = true;
    } catch (e) { /* optional */ }
  }
  function playFallback(parts, me, giveUp) {
    if (!fb || me !== runId) { giveUp(); return; }
    let i = 0, src = 0;
    // 1st choice: our own server (always works if the site works). 2nd: the free Google voice.
    const urlFor = (t, k) => k === 0
      ? '/tts?q=' + encodeURIComponent(t)
      : 'https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=zh-CN&q=' + encodeURIComponent(t);
    const fail = () => {
      if (me !== runId) return;
      if (src < 1) { src++; play(); } else giveUp();
    };
    const play = () => {
      if (me !== runId || i >= parts.length) return;
      fb.onended = () => { i++; play(); };
      fb.onerror = fail;
      fb.onplaying = () => { if (src === 0) { try { localStorage.setItem('ttsServer', '1'); } catch (e) { /* optional */ } } };
      fb.src = urlFor(parts[i].slice(0, 180), src);
      fb.volume = 1;
      const p = fb.play();
      if (p && p.catch) p.catch(fail);
    };
    play();
  }

  function speak(text, fail) {
    const bad = (m) => { if (typeof fail === 'function') fail(m); else if (typeof showToast === 'function') showToast(m, 'err'); };
    if (off) { bad('Sound is off. Turn it on with the 🔇 button in the menu.'); return; }
    if (!ss) { bad('This browser cannot read aloud. Try Chrome or Safari.'); return; }
    unlock();
    primeFallback();
    loadVoices();
    const voice = pickVoice();
    const parts = pieces(text);
    const me = ++runId;
    // this phone already failed once: skip the slow tries and go straight to the server voice, in one piece
    let serverFirst = false;
    try { serverFirst = localStorage.getItem('ttsServer') === '1'; } catch (e) { /* optional */ }
    if (serverFirst && fb) {
      try { ss.cancel(); } catch (e) { /* optional */ }
      const whole = String(text).trim();
      playFallback(whole.length <= 180 ? [whole] : parts, me, () => bad('Could not play the sound. Check your internet connection and the volume.'));
      return;
    }
    // attempt 1: the picked Chinese voice. attempt 2: just the language, let the phone choose its own voice.
    const attempts = voice ? [true, false] : [false];

    function attempt(n) {
      if (me !== runId) return;
      const useVoice = attempts[n];
      let started = false, finished = false, timer = null;
      const next = (msg) => {
        if (finished || me !== runId) return;
        finished = true; clearTimeout(timer);
        try { ss.cancel(); } catch (e) { /* optional */ }
        if (n + 1 < attempts.length) setTimeout(() => attempt(n + 1), 200);
        else playFallback(parts, me, () => bad(msg));
      };
      const playPiece = (i) => {
        if (finished || me !== runId || i >= parts.length) { if (i >= parts.length) finished = true; return; }
        const u = new SpeechSynthesisUtterance(parts[i]);
        u.lang = (useVoice && voice) ? voice.lang : 'zh-CN';
        u.rate = 0.85; u.volume = 1;
        if (useVoice && voice) u.voice = voice;
        const go = () => { if (me === runId && !finished) { started = true; clearTimeout(timer); } };
        u.onstart = go; u.onboundary = go;
        u.onend = () => { go(); playPiece(i + 1); };
        u.onerror = (e) => {
          if (me !== runId || finished || (e && (e.error === 'canceled' || e.error === 'interrupted'))) return;
          next(e && /language|voice|unavailable/i.test(e.error || '')
            ? 'No Chinese voice on this device. Install one: Settings > Text-to-speech (Android) or Spoken Content (iPhone).'
            : 'Could not play the sound. Check the volume, and that the phone is not on silent.');
        };
        try { if (ss.paused) ss.resume(); ss.speak(u); } catch (e) { next('Could not play the sound.'); }
      };
      timer = setTimeout(() => {
        if (!started) next('No sound started. Check the volume and silent mode. On Android, also open Settings > Text-to-speech and make sure a Chinese voice is installed.');
      }, 2000);
      playPiece(0);
    }

    // speak straight away inside the tap; only wait when something is playing (Android drops a speak() sent right after cancel())
    if (ss.speaking || ss.pending) { try { ss.cancel(); } catch (e) { /* optional */ } setTimeout(() => attempt(0), 150); } else attempt(0);
  }

  window.AudioKit = { ctx, speak, unlock, muted, setMuted };
})();
