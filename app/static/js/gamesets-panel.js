/* gamesets-panel.js - the "My own material" panel on the Games page (teacher): add material from a chatbot's
   reply, give a set to students (they are notified), points per game, delete. */
(function () {
  const panel = document.getElementById('gs-panel');
  if (!panel) return;
  const $ = (id) => document.getElementById(id);
  const T = (s) => (window.I18N ? window.I18N.t(s) : s);
  const csrf = () => (typeof _CSRF !== 'undefined' ? _CSRF : ((document.querySelector('meta[name="csrf-token"]') || {}).content || ''));
  const toast = (m, k) => (window.showToast ? window.showToast(m, k) : null);
  const urlFor = (tpl, id) => tpl.replace(/\/0\//, '/' + id + '/');

  async function post(url, body) {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf(), 'X-Requested-With': 'XMLHttpRequest' },
      body: JSON.stringify(body || {}),
    });
    let data = {};
    try { data = await res.json(); } catch (e) { /* not JSON */ }
    return { ok: res.ok && data.ok !== false, status: res.status, data };
  }
  const reopen = (id) => { location.href = location.pathname + '?gs=' + id + '#gs-panel'; };

  /* ---------- add material ---------- */
  function buildPrompt(hsk, count, sentences, riddles) {
    const extra = [];
    if (sentences) extra.push('"sentence": ["Chinese sentence that contains the word", "pinyin of the sentence", "Indonesian translation"]');
    if (riddles) extra.push('"riddle": "A short riddle in Indonesian whose answer is this word. Never write the word itself in the riddle."');
    const shape = '{"hanzi": "你好", "pinyin": "nǐ hǎo", "arti": "halo"' + (extra.length ? ', ' + extra.join(', ') : '') + '}';
    return `You are a Mandarin teacher in Indonesia. Pick the ${count} most useful words from the TEACHING MATERIAL at the bottom and turn them into a word list for HSK ${hsk} students. The list is used in vocabulary games (memory match, speed round, fill the blank, riddles), so every word must be clear and different from the others.

OUTPUT: reply with ONE JSON object and nothing else (no explanation, no markdown fence). Shape:
{"title": "Short lesson title", "description": "One short Indonesian sentence", "words": [ ${shape}, ... ]}

RULES
- Simplified Chinese (简体字). Pinyin always with tone marks (nǐ hǎo, not ni3 hao3), spaced by word.
- "arti" is the Indonesian meaning, short (1 to 4 words). If a word has several meanings, give the one used in the material.
- Exactly ${count} words, no word twice. Choose words, not whole sentences.${sentences ? '\n- Every example sentence must contain the word exactly as written in "hanzi", and use only HSK ' + hsk + ' vocabulary or easier.' : ''}${riddles ? '\n- Riddles are fun and easy; a student who knows the word can guess them. Skip the "riddle" field for words that are hard to describe.' : ''}
- Do not invent extra fields. Valid JSON only: double quotes, no trailing commas.

TEACHING MATERIAL:
[PASTE YOUR LESSON MATERIAL HERE]`;
  }

  function parseJson(text) {
    let t = (text || '').trim();
    if (!t) throw new Error('Paste the chatbot reply first.');
    t = t.replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/, '').trim();       // chatbots like to add a code fence
    const a = t.indexOf('{'), b = t.lastIndexOf('}');
    if (a > 0 && b > a) t = t.slice(a, b + 1);                                   // ...or a sentence before the JSON
    try { return JSON.parse(t); }
    catch (e) { throw new Error('That is not valid JSON. Copy the whole reply of the chatbot, from the first { to the last }.'); }
  }

  const form = $('gs-new'), promptBox = $('gs-prompt'), errBox = $('gs-errors');
  function refreshPrompt() {
    const n = Math.max(6, Math.min(40, parseInt($('gs-count').value, 10) || 15));
    promptBox.value = buildPrompt($('gs-hsk').value, n, $('gs-sent').checked, $('gs-riddle').checked);
  }
  ['gs-hsk', 'gs-count', 'gs-sent', 'gs-riddle'].forEach((id) => $(id).addEventListener('input', refreshPrompt));
  refreshPrompt();

  const toggleForm = (open) => { form.hidden = !open; $('gs-add').hidden = open; if (open) form.scrollIntoView({ behavior: 'smooth', block: 'nearest' }); };
  $('gs-add').addEventListener('click', () => toggleForm(true));
  $('gs-cancel').addEventListener('click', () => toggleForm(false));

  $('gs-copy').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(promptBox.value); } catch (e) { promptBox.select(); document.execCommand('copy'); }
    toast('Prompt copied');
  });

  function showErrors(title, list) {
    errBox.hidden = false; errBox.innerHTML = '';
    const head = document.createElement('div'); head.textContent = T(title); errBox.appendChild(head);
    if (list && list.length) {
      const ul = document.createElement('ul');
      list.forEach((m) => { const li = document.createElement('li'); li.textContent = m; ul.appendChild(li); });
      errBox.appendChild(ul);
    }
  }

  $('gs-create').addEventListener('click', async (e) => {
    const btn = e.currentTarget;
    errBox.hidden = true;
    let set;
    try { set = parseJson($('gs-json').value); } catch (err) { showErrors(err.message); return; }
    btn.disabled = true;
    try {
      const res = await post(panel.dataset.createUrl, { set });
      if (res.ok) { toast('Material added. Now choose who gets it.'); reopen(res.data.id); return; }
      if (res.status === 400) showErrors(res.data.msg || 'This word list has problems.', res.data.details);
      else showErrors(res.data.msg || 'Something went wrong. Please try again.');
    } catch (err) { showErrors('Network error. Please try again.'); }
    btn.disabled = false;
  });

  /* ---------- give to students / delete ---------- */
  panel.addEventListener('change', (e) => {
    if (!e.target.classList.contains('gs-all')) return;
    e.target.closest('.gs-assign').querySelector('.gs-pick').hidden = e.target.checked;
  });

  panel.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-act]');
    if (!btn) return;
    const box = btn.closest('.gs-set'), id = box.dataset.set, act = btn.dataset.act;

    if (act === 'assign') { const a = box.querySelector('.gs-assign'); a.hidden = !a.hidden; return; }

    if (act === 'save') {
      btn.disabled = true;
      const body = {
        assign_all: box.querySelector('.gs-all').checked,
        student_ids: [...box.querySelectorAll('.gs-stu:checked')].map((i) => +i.value),
        reward: parseInt(box.querySelector('.gs-reward').value, 10) || 0,
        games: [...box.querySelectorAll('.gs-game:checked')].map((i) => i.value),
      };
      if (!body.games.length) { toast('Pick at least one game.', 'err'); btn.disabled = false; return; }
      try {
        const res = await post(urlFor(panel.dataset.updateUrl, id), body);
        if (res.ok) {
          toast(res.data.told ? 'Saved. ' + res.data.told + ' student' + (res.data.told === 1 ? '' : 's') + ' notified' : 'Saved');
          setTimeout(() => reopen(id), 900);
          return;
        }
        toast(res.data.msg || 'Something went wrong', 'err');
      } catch (err) { toast('Network error. Please try again.', 'err'); }
      btn.disabled = false;
    }

    if (act === 'delete') {
      const ok = window.UI && UI.confirm
        ? await UI.confirm('Delete this material? Points students already earned are kept.', { ok: 'Delete', danger: true })
        : confirm('Delete this material?');
      if (!ok) return;
      try {
        const res = await post(urlFor(panel.dataset.deleteUrl, id));
        if (res.ok) { location.href = location.pathname + '#gs-panel'; location.reload(); return; }
        toast(res.data.msg || 'Something went wrong', 'err');
      } catch (err) { toast('Network error. Please try again.', 'err'); }
    }
  });

  /* coming back after Create or Save: open that set's "give to students" part */
  const want = new URLSearchParams(location.search).get('gs');
  if (want) {
    const box = panel.querySelector('.gs-set[data-set="' + CSS.escape(want) + '"]');
    if (box) { box.querySelector('.gs-assign').hidden = false; box.scrollIntoView({ block: 'center' }); }
    try { history.replaceState(null, '', location.pathname + '#gs-panel'); } catch (e) { /* optional */ }
  }
})();
