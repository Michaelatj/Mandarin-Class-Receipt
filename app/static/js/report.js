/* report.js - "there is a mistake here" button for the study material.
   Any element with data-report opens the form. Its payload is either JSON in that attribute or el._report
   (an object, or a function returning one): {source, level, ref, title, context}. Text is written with textContent. */
(function () {
  'use strict';
  // keep the keys in step with routes/reports.py
  const CATS = [['hanzi', 'Hanzi salah'], ['pinyin', 'Pinyin salah'], ['arti', 'Arti kurang tepat'],
    ['penjelasan', 'Penjelasan kurang / kurang detail'], ['contoh', 'Contoh kalimat bermasalah'],
    ['soal', 'Soal / jawaban salah'], ['audio', 'Suara salah'], ['lain', 'Lainnya']];
  const CSRF = (document.querySelector('meta[name="csrf-token"]') || {}).content || '';
  let dlg = null, current = null;

  function h(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }

  function build() {
    dlg = h('dialog', 'rp-dlg'); dlg.setAttribute('data-no-i18n', '');
    const form = h('form', 'rp-form'); form.noValidate = true;
    form.appendChild(h('div', 'rp-title', '🚩 Laporkan kesalahan'));
    form.appendChild(h('div', 'rp-what'));
    const list = h('div', 'rp-cats');
    CATS.forEach(([key, label]) => {
      const l = h('label', 'rp-cat'), c = h('input');
      c.type = 'checkbox'; c.value = key;
      l.append(c, h('span', '', label)); list.appendChild(l);
    });
    form.appendChild(list);
    const lv = h('label', 'rp-level', 'Level HSK ');
    const sel = h('select');
    [['', 'Tidak tahu'], ['1', 'HSK 1'], ['2', 'HSK 2'], ['3', 'HSK 3'], ['4', 'HSK 4']].forEach(([v, t]) => { const o = h('option', '', t); o.value = v; sel.appendChild(o); });
    lv.appendChild(sel); form.appendChild(lv);
    const note = h('textarea', 'rp-note'); note.maxLength = 1000; note.rows = 3;
    note.placeholder = 'Catatan (opsional): yang salah apa, seharusnya bagaimana';
    note.setAttribute('aria-label', 'Catatan');
    form.appendChild(note);
    form.appendChild(h('div', 'rp-msg'));
    const acts = h('div', 'rp-acts');
    const cancel = h('button', 'rp-btn', 'Batal'); cancel.type = 'button';
    const send = h('button', 'rp-btn rp-send', 'Kirim laporan'); send.type = 'submit';
    acts.append(cancel, send); form.appendChild(acts);
    dlg.appendChild(form); document.body.appendChild(dlg);
    cancel.addEventListener('click', () => dlg.close());
    dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.close(); });
    form.addEventListener('submit', submit);
  }

  const q = (s) => dlg.querySelector(s);
  const message = (text, ok) => { const m = q('.rp-msg'); m.textContent = text; m.classList.toggle('ok', !!ok); };

  function open(payload) {
    if (!dlg) build();
    current = payload;
    q('form').reset();
    q('.rp-what').textContent = payload.title || '';
    q('.rp-level').hidden = payload.source !== 'slide';
    const m = /HSK\s*([1-4])/i.exec(payload.title || '');
    q('select').value = payload.level ? String(payload.level) : (m ? m[1] : '');
    message('');
    q('.rp-send').disabled = false;
    if (!dlg.open) dlg.showModal();
  }

  async function submit(e) {
    e.preventDefault();
    const categories = [...dlg.querySelectorAll('.rp-cats input:checked')].map((i) => i.value);
    const note = q('.rp-note').value.trim();
    if (!categories.length && !note) { message('Centang minimal satu masalah atau tulis catatan.'); return; }
    const send = q('.rp-send'); send.disabled = true; message('Mengirim...', true);
    const body = Object.assign({}, current, { categories, note });
    if (current.source === 'slide') body.level = q('select').value || 0;
    try {
      const r = await fetch('/reports', { method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': CSRF }, body: JSON.stringify(body) });
      const data = await r.json().catch(() => ({}));
      if (!r.ok || !data.ok) throw new Error(data.msg || 'Gagal mengirim. Muat ulang halaman lalu coba lagi.');
      message('✓ Tersimpan. Terima kasih!', true);
      const sent = current;
      setTimeout(() => { if (current === sent && dlg.open) dlg.close(); }, 900);
    } catch (err) {
      message(err.message === 'Failed to fetch' ? 'Tidak ada koneksi. Coba lagi.' : err.message);
      send.disabled = false;
    }
  }

  /* capture phase: the tap must not also flip a card, play a line or move a slide */
  document.addEventListener('click', (e) => {
    const t = e.target.closest && e.target.closest('[data-report]');
    if (!t) return;
    e.preventDefault(); e.stopPropagation();
    let p = t._report;
    if (typeof p === 'function') p = p();
    if (!p) { try { p = JSON.parse(t.dataset.report); } catch (x) { return; } }
    t.blur();
    open(p);
  }, true);
  /* while the form is open, the page's own shortcuts (arrows, space, 1-4) stay quiet */
  window.addEventListener('keydown', (e) => { if (dlg && dlg.open) e.stopPropagation(); }, true);
})();
