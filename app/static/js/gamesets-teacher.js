/* gamesets-teacher.js - "New game set" (prompt for the chatbot, paste the reply) and the set page
   (give it to students, points per game, delete). Relies on showToast(), UI and _CSRF from base.html. */
(function () {
  const root = document.querySelector('.qz-shell');
  if (!root) return;
  const page = root.dataset.page;
  const $ = (id) => document.getElementById(id);
  const T = (s) => (window.I18N ? window.I18N.t(s) : s);

  async function post(url, body) {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': _CSRF, 'X-Requested-With': 'XMLHttpRequest' },
      body: JSON.stringify(body || {}),
    });
    let data = {};
    try { data = await res.json(); } catch (e) { /* not JSON */ }
    return { ok: res.ok && data.ok !== false, status: res.status, data };
  }

  /* ---------------- new set ---------------- */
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
    t = t.replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/, '').trim();
    const a = t.indexOf('{'), b = t.lastIndexOf('}');
    if (a > 0 && b > a) t = t.slice(a, b + 1);
    try { return JSON.parse(t); }
    catch (e) { throw new Error('That is not valid JSON. Copy the whole reply of the chatbot, from the first { to the last }.'); }
  }

  function initNew() {
    const hsk = $('gs-hsk'), count = $('gs-count'), sent = $('gs-sent'), rid = $('gs-riddle');
    const promptBox = $('gs-prompt'), jsonBox = $('gs-json'), errBox = $('gs-errors'), createBtn = $('gs-create');
    function refresh() {
      const n = Math.max(6, Math.min(40, parseInt(count.value, 10) || 15));
      promptBox.value = buildPrompt(hsk.value, n, sent.checked, rid.checked);
    }
    [hsk, count, sent, rid].forEach((el) => el.addEventListener('input', refresh));
    refresh();

    $('gs-copy').addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(promptBox.value); } catch (e) { promptBox.select(); document.execCommand('copy'); }
      showToast('Prompt copied');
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

    createBtn.addEventListener('click', async () => {
      errBox.hidden = true;
      let set;
      try { set = parseJson(jsonBox.value); } catch (err) { showErrors(err.message); return; }
      createBtn.disabled = true;
      try {
        const res = await post(root.dataset.createUrl, { set });
        if (res.ok) { showToast('Game set created'); location.href = res.data.url; return; }
        if (res.status === 400) showErrors(res.data.msg || 'This word list has problems.', res.data.details);
        else showErrors(res.data.msg || 'Something went wrong. Please try again.');
      } catch (e) { showErrors('Network error. Please try again.'); }
      finally { createBtn.disabled = false; }
    });
  }

  /* ---------------- set page ---------------- */
  function initDetail() {
    const all = $('gs-all'), pick = $('gs-pick');
    all.addEventListener('change', () => { pick.hidden = all.checked; });

    $('gs-save').addEventListener('click', async (e) => {
      const btn = e.currentTarget; btn.disabled = true;
      const body = {
        assign_all: all.checked,
        student_ids: [...document.querySelectorAll('.gs-stu:checked')].map((i) => +i.value),
        reward: parseInt($('gs-reward').value, 10) || 0,
      };
      try {
        const res = await post(root.dataset.updateUrl, body);
        if (res.ok) {
          showToast(res.data.told ? 'Saved. ' + res.data.told + ' student' + (res.data.told === 1 ? '' : 's') + ' notified' : 'Saved');
          setTimeout(() => location.reload(), 900);
          return;
        }
        showToast(res.data.msg || 'Something went wrong', 'err');
      } catch (err) { showToast('Network error. Please try again.', 'err'); }
      btn.disabled = false;
    });

    $('gs-delete').addEventListener('click', async () => {
      const ok = window.UI && UI.confirm
        ? await UI.confirm('Delete this game set? Points students already earned are kept.', { ok: 'Delete', danger: true })
        : confirm('Delete this game set?');
      if (!ok) return;
      try {
        const res = await post(root.dataset.deleteUrl);
        if (res.ok) { location.href = root.dataset.listUrl; return; }
        showToast(res.data.msg || 'Something went wrong', 'err');
      } catch (err) { showToast('Network error. Please try again.', 'err'); }
    });
  }

  if (page === 'gs-new') initNew();
  if (page === 'gs-detail') initDetail();
})();
