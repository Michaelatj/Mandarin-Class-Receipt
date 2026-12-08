/* slides-teacher.js - "New slides" page (prompt for the chatbot, paste the reply) and the slides list (delete).
   Relies on showToast() and _CSRF from base.html. */
(function () {
  const root = document.querySelector('.qz-shell');
  if (!root) return;
  const page = root.dataset.page;
  const T = (s) => (window.I18N ? window.I18N.t(s) : s);

  async function post(url, body) {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': _CSRF, 'X-Requested-With': 'XMLHttpRequest' },
      body: JSON.stringify(body || {}),
    });
    let data = {};
    try { data = await res.json(); } catch (e) { /* not JSON, e.g. a CSRF error page */ }
    return { ok: res.ok && data.ok !== false, status: res.status, data };
  }

  /* ------------------------------------------------------------------
     The prompt
     ------------------------------------------------------------------ */
  const KINDS = [
    { id: 'vocab', label: 'Vocabulary', hint: 'A grid of new words with pinyin and the Indonesian meaning.', on: true,
      text: 'VOCAB slide: {"type": "vocab", "title": "...", "items": [{"zh": "你好", "pinyin": "nǐ hǎo", "id": "halo"}]}. 6 to 12 items per slide; use a second vocab slide if there are more words.' },
    { id: 'material', label: 'Material (explanation)', hint: 'Grammar or explanation in Indonesian with Mandarin examples.', on: true,
      text: 'MATERIAL slide: {"type": "material", "title": "...", "points": [{"text": "Explanation in Indonesian, 1 or 2 short sentences", "examples": [{"zh": "我在家。", "pinyin": "Wǒ zài jiā.", "id": "Saya di rumah."}]}]}. 2 to 4 points per slide, each with at most 2 examples. Keep the sentences short, the slide is read from a distance.' },
    { id: 'conversation', label: 'Conversation', hint: 'A dialogue between two students. The class sees the Indonesian first and reads it in Mandarin.', on: true,
      text: 'CONVERSATION slide: {"type": "conversation", "title": "...", "scene": "One short Indonesian sentence that sets the scene", "lines": [{"speaker": "小明", "id": "Indonesian sentence", "zh": "Chinese sentence", "pinyin": "pinyin with tone marks"}]}. Two speakers with Chinese names, 4 to 6 lines per slide (never more than 8). Write the "id" line as natural Indonesian so the students can try to say it in Mandarin before the answer is shown. Make several conversation slides if the lesson has several situations.' },
    { id: 'story', label: 'Story', hint: 'A short reading passage shown one paragraph at a time.', on: true,
      text: 'STORY slide: {"type": "story", "title": "...", "paragraphs": [{"zh": "Chinese paragraph", "pinyin": "pinyin", "id": "Indonesian translation"}]}. 2 to 4 short paragraphs, only words and grammar from the level.' },
    { id: 'question', label: 'Story questions', hint: 'Multiple choice questions about the story. The answer is shown on the next tap.', on: true,
      text: 'QUESTION slide: {"type": "question", "question": "Question in Chinese with pinyin", "questionMeaning": "Indonesian meaning", "options": ["A (pinyin)", "B (pinyin)", "C (pinyin)"], "answer": "exactly one of the options, copied letter for letter", "explanation": "One short Indonesian sentence on why."}. 3 or 4 options. Put the questions right after the story slide, one question per slide.' },
  ];

  function buildPrompt(hsk, count, kindIds) {
    const kinds = KINDS.filter((k) => kindIds.includes(k.id));
    const list = kinds.map((k, i) => `${i + 1}. ${k.text}`).join('\n');
    const names = kinds.map((k) => k.label.toLowerCase()).join(', ') || 'a mix of slide types';
    return `You are a Mandarin teacher in Indonesia. Turn the TEACHING MATERIAL at the bottom into presentation slides for HSK ${hsk} students. The slides are shown on a shared screen, so every slide must be short, big and easy to read.

OUTPUT: reply with ONE JSON object and nothing else (no explanation, no markdown fence). Shape:
{"title": "Lesson title", "description": "One short Indonesian sentence", "slides": [ ...${count} slides... ]}

The deck has about ${count} slides. Start with a title slide: {"type": "title", "title": "...", "zh": "Chinese title", "subtitle": "Indonesian subtitle"}. Then use these slide types (${names}), in a sensible teaching order:

${list}

RULES
- Simplified Chinese (简体字). Pinyin always with tone marks (nǐ hǎo, not ni3 hao3), spaced by word.
- Everything that explains or translates is in Indonesian. Chinese appears only in "zh" fields, the title slide and questions.
- Use only vocabulary and grammar that fit HSK ${hsk}, plus the words in the teaching material.
- Do not put pinyin or Indonesian inside the "zh" fields. Do not invent extra fields.
- Valid JSON only: double quotes, no trailing commas.

TEACHING MATERIAL:
[PASTE YOUR LESSON MATERIAL HERE]`;
  }

  /* ------------------------------------------------------------------
     New slides
     ------------------------------------------------------------------ */
  function parseJson(text) {
    let t = (text || '').trim();
    if (!t) throw new Error('Paste the chatbot reply first.');
    t = t.replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/, '').trim();   // chatbots like to add a code fence
    const a = t.indexOf('{'), b = t.lastIndexOf('}');
    if (a > 0 && b > a) t = t.slice(a, b + 1);                               // ...or a sentence before the JSON
    try { return JSON.parse(t); }
    catch (e) { throw new Error('That is not valid JSON. Copy the whole reply of the chatbot, from the first { to the last }.'); }
  }

  function initNew() {
    const hsk = document.getElementById('sl-hsk');
    const count = document.getElementById('sl-count');
    const kindsBox = document.getElementById('sl-kinds');
    const promptBox = document.getElementById('sl-prompt');
    const jsonBox = document.getElementById('sl-json');
    const errBox = document.getElementById('sl-errors');
    const createBtn = document.getElementById('sl-create');

    kindsBox.innerHTML = KINDS.map((k) => `
      <label class="qz-kind">
        <input type="checkbox" value="${k.id}" ${k.on ? 'checked' : ''}>
        <span>${k.label}<small>${k.hint}</small></span>
      </label>`).join('');
    if (window.I18N) window.I18N.apply(kindsBox);

    function refresh() {
      const n = Math.max(6, Math.min(40, parseInt(count.value, 10) || 14));
      const ids = [...kindsBox.querySelectorAll('input:checked')].map((i) => i.value);
      promptBox.value = buildPrompt(hsk.value, n, ids);
    }
    [hsk, count].forEach((el) => el.addEventListener('input', refresh));
    kindsBox.addEventListener('change', refresh);
    refresh();

    document.getElementById('sl-copy').addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(promptBox.value); }
      catch (e) { promptBox.select(); document.execCommand('copy'); }
      showToast('Prompt copied');
    });

    function showErrors(title, list) {
      errBox.hidden = false;
      errBox.innerHTML = '';
      const head = document.createElement('div');
      head.textContent = T(title);
      errBox.appendChild(head);
      if (list && list.length) {
        const ul = document.createElement('ul');
        list.forEach((m) => { const li = document.createElement('li'); li.textContent = m; ul.appendChild(li); });
        errBox.appendChild(ul);
      }
    }

    createBtn.addEventListener('click', async () => {
      errBox.hidden = true;
      let deck;
      try { deck = parseJson(jsonBox.value); }
      catch (err) { showErrors(err.message); return; }
      createBtn.disabled = true;
      try {
        const res = await post(root.dataset.createUrl, { deck });
        if (res.ok) { showToast('Slides created'); location.href = res.data.url; return; }
        if (res.status === 400) showErrors(res.data.msg || 'These slides have problems.', res.data.details);
        else showErrors(res.data.msg || 'Something went wrong. Please try again.');
      } catch (e) {
        showErrors('Network error. Please try again.');
      } finally {
        createBtn.disabled = false;
      }
    });
  }

  /* ------------------------------------------------------------------
     Slides list: delete
     ------------------------------------------------------------------ */
  function initIndex() {
    document.querySelectorAll('.sl-del').forEach((btn) => {
      btn.addEventListener('click', async () => {
        if (!confirm(T('Delete these slides? This cannot be undone.'))) return;
        btn.disabled = true;
        try {
          const res = await post(btn.dataset.url);
          if (res.ok) { btn.closest('.qz-item').remove(); showToast('Deleted'); if (!document.querySelector('.qz-item')) location.reload(); return; }
          showToast(res.data.msg || 'Something went wrong', 'err');
        } catch (e) {
          showToast('Network error. Please try again.', 'err');
        }
        btn.disabled = false;
      });
    });
  }

  if (page === 'slides-new') initNew();
  if (page === 'slides-index') initIndex();
})();
