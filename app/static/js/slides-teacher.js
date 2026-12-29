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
     The prompt. Every slide type says exactly which fields it has; pinyin and the Indonesian meaning always get
     their own field, so the presenter can hide each of them.
     ------------------------------------------------------------------ */
  const KINDS = [
    { id: 'vocab', label: 'Vocabulary', hint: 'A grid of new words with pinyin and the Indonesian meaning.', on: true,
      text: 'VOCAB: {"type": "vocab", "title": "Kosakata", "items": [{"zh": "你好", "pinyin": "nǐ hǎo", "id": "halo", "note": "optional tip, e.g. the radical or a memory trick"}]}. 6 to 12 items per slide; use a second vocab slide for more words.' },
    { id: 'pattern', label: 'Sentence pattern', hint: 'A grammar pattern as a formula, with examples.', on: true,
      text: 'PATTERN: {"type": "pattern", "title": "Pola 想 + Verb", "formula": "S + 想 + V + O", "note": "One short Indonesian sentence that explains it", "examples": [{"zh": "我想喝茶。", "pinyin": "Wǒ xiǎng hē chá.", "id": "Saya ingin minum teh."}]}. One pattern per slide, 2 or 3 examples.' },
    { id: 'material', label: 'Material (explanation)', hint: 'Explanations, tips, culture or a recap in Indonesian, with Mandarin examples.', on: true,
      text: 'MATERIAL: {"type": "material", "title": "...", "points": [{"text": "Explanation in Indonesian, 1 or 2 short sentences", "examples": [{"zh": "我在家。", "pinyin": "Wǒ zài jiā.", "id": "Saya di rumah."}]}]}. 2 to 4 points per slide; "examples" is optional. Also use this type for a recap (rangkuman) or homework.' },
    { id: 'conversation', label: 'Conversation', hint: 'A dialogue between two students. The class sees the Indonesian first and reads it in Mandarin.', on: true,
      text: 'CONVERSATION: {"type": "conversation", "title": "...", "scene": "One short Indonesian sentence that sets the scene", "lines": [{"speaker": "小明", "id": "Indonesian sentence", "zh": "Chinese sentence", "pinyin": "pinyin with tone marks"}]}. Two speakers with Chinese names, 4 to 6 lines per slide (never more than 8). Write the "id" line as natural Indonesian so the students can try to say it in Mandarin before the answer is shown. Make several conversation slides if the lesson has several situations.' },
    { id: 'story', label: 'Story', hint: 'A short reading passage shown one paragraph at a time.', on: true,
      text: 'STORY: {"type": "story", "title": "小明吃饭", "titlePinyin": "Xiǎomíng chīfàn", "paragraphs": [{"zh": "Chinese paragraph", "pinyin": "pinyin", "id": "Indonesian translation"}]}. 2 to 4 short paragraphs, only words and grammar from the level.' },
    { id: 'question', label: 'Story questions', hint: 'Multiple choice questions. The answer is shown on the next tap.', on: true,
      text: 'QUESTION: {"type": "question", "question": "小明去哪儿吃面？", "questionPinyin": "Xiǎomíng qù nǎr chī miàn?", "questionMeaning": "Indonesian meaning", "options": [{"zh": "学校", "pinyin": "xuéxiào", "id": "sekolah"}, {"zh": "饭馆", "pinyin": "fànguǎn", "id": "restoran"}], "answer": "饭馆", "explanation": "One short Indonesian sentence on why."}. 3 or 4 options. "answer" is the "zh" of exactly one option. One question per slide, right after the story it is about.' },
    { id: 'fill', label: 'Fill the blank', hint: 'Sentences with a blank. The answer fills it in on the next tap.', on: true,
      text: 'FILL: {"type": "fill", "title": "Isi titik-titik", "instruction": "Short Indonesian instruction", "items": [{"zh": "我＿＿喝茶。", "pinyin": "Wǒ xiǎng hē chá.", "id": "Saya ingin minum teh.", "answer": "想"}]}. 3 to 5 items. The blank is written ＿＿ once in "zh"; "answer" is the missing word; "pinyin" and "id" are for the COMPLETE sentence.' },
    { id: 'reorder', label: 'Reorder the sentence', hint: 'Scrambled words that the class puts in order.', on: true,
      text: 'REORDER: {"type": "reorder", "title": "Susun kalimat", "instruction": "Short Indonesian instruction", "items": [{"chunks": ["我", "想", "喝", "茶"], "pinyin": "Wǒ xiǎng hē chá.", "id": "Saya ingin minum teh."}]}. 2 to 4 items. "chunks" are the words in the CORRECT order (2 to 6 chunks); the slide shuffles them itself.' },
    { id: 'match', label: 'Matching', hint: 'Chinese words on the left, shuffled meanings on the right.', on: true,
      text: 'MATCH: {"type": "match", "title": "Jodohkan", "instruction": "Short Indonesian instruction", "pairs": [{"zh": "菜单", "pinyin": "càidān", "id": "menu"}]}. 4 to 6 pairs. "id" is the Indonesian meaning, short.' },
  ];

  const LENGTHS = { auto: 'usually 12 to 20 slides for one class', short: 'about 8 to 10 slides', medium: 'about 12 to 16 slides', long: 'about 20 to 28 slides' };

  function buildPrompt(o) {
    const auto = o.mode === 'auto';
    const kinds = auto ? KINDS : KINDS.filter((k) => o.kindIds.includes(k.id));
    const list = kinds.map((k, i) => `${i + 1}. ${k.text}`).join('\n');
    const size = auto ? `Choose the number of slides yourself (${LENGTHS[o.length] || LENGTHS.auto}).` : `The deck has about ${o.count} slides.`;
    const structure = auto
      ? `STRUCTURE: YOU decide which slide types the lesson needs. Read the material first, then use the types that fit it and skip the ones it does not need. Do not pad.
- Start with a title slide: {"type": "title", "title": "Indonesian title", "zh": "Chinese title", "pinyin": "pinyin of the Chinese title", "subtitle": "Indonesian subtitle"}.
- A list of new words: vocab slides.
- A grammar point or sentence pattern: a pattern slide, then material slides for extra explanation if needed.
- A situation or phrases people say: conversation slides (write a short natural dialogue if the material only lists phrases).
- A reading text: a story slide, then question slides about it.
- End with 2 to 4 practice slides that match what was taught: fill, reorder, match or question.
- A recap or homework: a material slide.`
      : `STRUCTURE: start with a title slide: {"type": "title", "title": "Indonesian title", "zh": "Chinese title", "pinyin": "pinyin of the Chinese title", "subtitle": "Indonesian subtitle"}. Then use only these slide types, in a sensible teaching order.`;

    const pictures = o.images ? `
PICTURES (the teacher adds the picture files herself)
- Most slides need NO picture. Add one only when the slide is about something concrete that students should SEE to understand it: a famous place (天安门广场), a food (饺子), a festival or custom, an unfamiliar object. Never for grammar patterns, time words, summaries, homework, or just for decoration.
- To add one, put on that TITLE, VOCAB, MATERIAL, PATTERN, CONVERSATION, STORY or QUESTION slide: "image": {"name": "lapangan-tiananmen", "position": "kanan", "desc": "Foto Lapangan Tiananmen"}.
- "name": short, unique, lowercase Indonesian words joined with "-". It says what is in the picture, never the slide number. "desc": in Indonesian, which picture to look for. "position": "kanan" (beside the text), "bawah" (under it) or "penuh" (the picture is the focus).
- A question may be about its picture, for example "图片里是什么？". Usually 0 to 3 pictures in the whole deck; none is fine.
` : '';

    return `You are a Mandarin teacher in Indonesia. Turn the TEACHING MATERIAL at the bottom into presentation slides for HSK ${o.hsk} students. The slides are shown on a shared screen and the teacher reveals them step by step, so every slide must be short, big and easy to read.

OUTPUT: reply with ONE JSON object and nothing else (no explanation, no markdown fence). Shape:
{"title": "Lesson title", "description": "One short Indonesian sentence", "slides": [ ... ]}

${size}

${structure}

SLIDE TYPES (exact fields):
${list}
${pictures}
RULES
- Simplified Chinese (简体字). Pinyin always with tone marks (nǐ hǎo, not ni3 hao3), spaced by word.
- Keep every kind of text in its own field. The Chinese fields ("zh", "question", "chunks") contain Chinese only: never put pinyin or a translation in brackets inside them. The teacher can switch pinyin and meanings off, so they must stay separate.
- If a "title" is Chinese, add "titlePinyin".
- Everything that explains or translates is in Indonesian. Chinese appears only in the Chinese fields.
- Use only vocabulary and grammar that fit HSK ${o.hsk}, plus the words in the teaching material.
- Do not invent extra fields${o.images ? ' (only "image" as described above)' : ''}. Valid JSON only: double quotes, no trailing commas.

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
    const length = document.getElementById('sl-length');
    const lengthBox = document.getElementById('sl-length-box');
    const count = document.getElementById('sl-count');
    const manual = document.getElementById('sl-manual');
    const kindsBox = document.getElementById('sl-kinds');
    const promptBox = document.getElementById('sl-prompt');
    const jsonBox = document.getElementById('sl-json');
    const errBox = document.getElementById('sl-errors');
    const createBtn = document.getElementById('sl-create');
    const mode = () => document.querySelector('input[name="sl-mode"]:checked').value;

    kindsBox.innerHTML = KINDS.map((k) => `
      <label class="qz-kind">
        <input type="checkbox" value="${k.id}" ${k.on ? 'checked' : ''}>
        <span>${k.label}<small>${k.hint}</small></span>
      </label>`).join('');
    if (window.I18N) window.I18N.apply(kindsBox);

    function refresh() {
      const auto = mode() === 'auto';
      manual.hidden = auto;
      lengthBox.hidden = !auto;
      promptBox.value = buildPrompt({
        hsk: hsk.value,
        images: document.getElementById('sl-images').checked,
        mode: mode(),
        length: length.value,
        count: Math.max(6, Math.min(40, parseInt(count.value, 10) || 14)),
        kindIds: [...kindsBox.querySelectorAll('input:checked')].map((i) => i.value),
      });
    }
    [hsk, length, count].forEach((el) => el.addEventListener('input', refresh));
    kindsBox.addEventListener('change', refresh);
    document.getElementById('sl-images').addEventListener('change', refresh);
    document.querySelectorAll('input[name="sl-mode"]').forEach((r) => r.addEventListener('change', refresh));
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
          if (res.ok) { btn.closest('.sl-deck').remove(); showToast('Deleted'); if (!document.querySelector('.sl-deck')) location.reload(); return; }
          showToast(res.data.msg || 'Something went wrong', 'err');
        } catch (e) {
          showToast('Network error. Please try again.', 'err');
        }
        btn.disabled = false;
      });
    });
  }

  /* ------------------------------------------------------------------
     Slides list: share with students
     ------------------------------------------------------------------ */
  function initShare() {
    document.querySelectorAll('.sl-share-btn').forEach((btn) => {
      btn.addEventListener('click', () => { const p = btn.closest('.sl-deck').querySelector('.sl-share'); p.hidden = !p.hidden; });
    });
    document.querySelectorAll('.sl-share').forEach((panel) => {
      panel.querySelector('.sl-all').addEventListener('change', (e) => { panel.querySelector('.sl-pick').hidden = e.target.checked; });
      panel.querySelector('.sl-share-save').addEventListener('click', async (e) => {
        const btn = e.currentTarget; btn.disabled = true;
        const body = {
          assign_all: panel.querySelector('.sl-all').checked,
          student_ids: [...panel.querySelectorAll('.sl-stu:checked')].map((i) => +i.value),
          show_pinyin: panel.querySelector('.sl-opt-py').checked,
          show_meaning: panel.querySelector('.sl-opt-mean').checked,
          show_answers: panel.querySelector('.sl-opt-ans').checked,
        };
        try {
          const res = await post(panel.dataset.url, body);
          if (res.ok) {
            showToast(res.data.told ? 'Saved. ' + res.data.told + ' student' + (res.data.told === 1 ? '' : 's') + ' notified' : 'Saved');
            setTimeout(() => location.reload(), 900);
            return;
          }
          showToast(res.data.msg || 'Something went wrong', 'err');
        } catch (err) { showToast('Network error. Please try again.', 'err'); }
        btn.disabled = false;
      });
    });
  }

  if (page === 'slides-new') initNew();
  if (page === 'slides-index') { initIndex(); initShare(); }
})();
