/* Same line icons for headings and buttons on every page. Quiz and game content is left alone. */
(function () {
  const P = {
    '🎮':'M6 8h12a4 4 0 014 4l-1 6-4-3H7l-4 3-1-6a4 4 0 014-4zM8 10v4M6 12h4M16 12h.5',
    '✅':'M4 12l5 5L20 6', '📭':'M3 13l3-8h12l3 8v6H3zM3 13h5l1 3h6l1-3h5', '👤':'M8 8a4 4 0 108 0 4 4 0 10-8 0M4 21c0-8 16-8 16 0', '📣':'M3 10v4h4l10 5V5L7 10zM20 9v6', '📢':'M3 10v4h4l10 5V5L7 10zM20 9v6', '🎬':'M3 9h18v11H3zM3 9l2-5 16 2-1 3M8 5l2 4M14 6l2 3', '🔑':'M3 16a5 5 0 1010 0 5 5 0 10-10 0M12 12l9-9M17 7l3 3', '🌐':'M3 12a9 9 0 1018 0 9 9 0 10-18 0M3 12h18M12 3c-6 6-6 12 0 18M12 3c6 6 6 12 0 18', '🔔':'M6 17V10a6 6 0 0112 0v7l2 1H4zM10 21h4', '➕':'M12 5v14M5 12h14', '🎉':'M4 21l5-13 8 8zM14 4v3M19 9h-3M18 5l-2 2', '💰':'M9 3h6l-2 4h-2zM11 7C4 10 3 21 12 21s8-11 1-14zM12 11v7',
    '🔊':'M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 010 6', '🧾':'M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6',
    '🏆':'M8 4h8v5a4 4 0 01-8 0zM8 6H4a4 4 0 004 4M16 6h4a4 4 0 01-4 4M12 13v4M8 20h8', '🗑':'M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14',
    '🎥':'M3 6h12v12H3zM15 10l6-3v10l-6-3', '📝':'M4 20l4-1L19 8l-3-3L5 16zM14 7l3 3', '✏':'M4 20l4-1L19 8l-3-3L5 16zM14 7l3 3',
    '🚩':'M5 21V4h13l-3 4 3 4H5', '📆':'M3 5h18v16H3zM8 3v4M16 3v4M3 10h18', '📅':'M3 5h18v16H3zM8 3v4M16 3v4M3 10h18',
    '🎯':'M3 12a9 9 0 1018 0 9 9 0 10-18 0M8 12a4 4 0 108 0 4 4 0 10-8 0', '🔗':'M10 14l4-4M8 11l-3 3a3.5 3.5 0 005 5l3-3M16 13l3-3a3.5 3.5 0 00-5-5l-3 3',
    '📋':'M6 5h12v16H6zM9 3h6v4H9zM9 12h6M9 16h4', '👥':'M5 8a4 4 0 108 0 4 4 0 10-8 0M2 21c0-8 14-8 14 0M17 5a3 3 0 010 7M19 15c2 1 3 3 3 6',
    '⚠':'M12 3l10 18H2zM12 10v4M12 17v.5', '📍':'M12 22s7-6 7-12a7 7 0 00-14 0c0 6 7 12 7 12zM10 10a2 2 0 104 0 2 2 0 10-4 0',
    '🔒':'M5 11h14v10H5zM8 11V8a4 4 0 018 0v3', '📖':'M12 6C9 4 5 4 3 5v14c2-1 6-1 9 1 3-2 7-2 9-1V5c-2-1-6-1-9 1zM12 6v14',
    '📚':'M4 4h5v16H4zM9 4h5v16H9zM15 6l4-1 3 14-4 1z', '💬':'M4 4h16v12H10l-5 4v-4H4z', '📊':'M5 20v-7M12 20V4M19 20v-11'
  };
  const re = new RegExp('(' + Object.keys(P).join('|') + ')\\uFE0F?', 'u');
  const SEL = 'h1,h2,h3,h4,.card-title,.card-title-icon,.form-title,.btn,.seg-btn,.empty-icon,.app-page [class*=meta],.app-page [class*=chip],.app-page [class*=badge],.app-page [class*=link]';
  function swap(el) {
    if (el.closest('#toast,[contenteditable],.hz,.qm')) return;
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), nodes = [];
    while (walk.nextNode()) nodes.push(walk.currentNode);
    nodes.forEach(n => {
      const m = !n.parentElement.closest('option,textarea,script,style,svg') && re.exec(n.data);
      if (!m) return;
      const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', 'ic'); s.setAttribute('aria-hidden', 'true');
      s.innerHTML = `<path d="${P[m[1]]}"/>`;
      const rest = n.splitText(m.index);
      rest.data = rest.data.slice(m[0].length);
      rest.before(s);
    });
  }
  const run = root => {
    if (root.matches?.(SEL)) swap(root);
    root.querySelectorAll?.(SEL).forEach(swap);
  };
  run(document.body);
  new MutationObserver(list => list.forEach(r => {
    const host = r.target.closest?.(SEL);
    if (host) swap(host);
    r.addedNodes.forEach(n => n.nodeType === 1 && run(n));
  })).observe(document.body, { childList: true, subtree: true });
})();

/* Student practice card: words from the highest HSK level the teacher unlocked. */
(function () {
  const src = document.getElementById('pxData');
  if (!src) return;
  const { level, words } = JSON.parse(src.textContent);
  const L = { en: 0, zh: 1 }[document.documentElement.lang];
  const say = (id, en, zh) => (L === 0 ? en : L === 1 ? zh : id);
  const dlg = document.querySelector('.px-dlg'), body = dlg.querySelector('.px-body');
  const mix = a => a.map(v => [Math.random(), v]).sort((x, y) => x[0] - y[0]).map(v => v[1]);
  const make = (tag, cls, text) => Object.assign(document.createElement(tag), { className: cls, textContent: text || '' });
  let queue, pos, score;
  function show() {
    body.textContent = '';
    if (pos === queue.length) {
      const a = make('a', 'btn', say('Lanjut ke flashcards', 'Go to flashcards', '去练卡片')); a.href = `/hsk${level}/flashcards`;
      body.append(make('p', 'px-big', `${score}/${queue.length}`), make('p', '', say('jawaban benar', 'correct answers', '答对')), a);
      return;
    }
    const { w, key } = queue[pos];
    const opts = make('div', 'px-opts'), after = make('div', 'px-after');
    mix([w, ...mix(words.filter(x => x[key] !== w[key])).slice(0, 3)]).forEach(o => {
      const b = make('button', '', o[key]); b.type = 'button';
      b.onclick = () => {
        const ok = o[key] === w[key]; score += ok;
        opts.querySelectorAll('button').forEach(x => { x.disabled = true; if (x.textContent === w[key]) x.classList.add('ok'); });
        if (!ok) b.classList.add('no');
        const next = make('button', 'btn', say('Lanjut', 'Next', '下一题')); next.type = 'button'; next.onclick = () => { pos++; show(); };
        after.append(make('p', '', `${w.sentence[0]} ${w.sentence[2]}`), next); next.focus();
      };
      opts.append(b);
    });
    body.append(make('p', 'px-step', `${pos + 1} / ${queue.length}`), make('p', 'px-big', w.hanzi),
      make('p', '', key === 'arti' ? say('Apa artinya?', 'What does it mean?', '是什么意思？') : say('Bagaimana pinyinnya?', 'What is the pinyin?', '拼音是什么？')), opts, after);
  }
  document.querySelectorAll('[data-px]').forEach(t => t.addEventListener('click', () => {
    const first = words[+t.dataset.px] || words[0];
    queue = [first, ...words.filter(w => w !== first)].flatMap(w => [{ w, key: 'arti' }, { w, key: 'pinyin' }]);
    pos = score = 0; show(); dlg.showModal();
  }));
  dlg.querySelector('.px-close').onclick = () => dlg.close();
})();

/* Home header: shortcut tiles, shown only on the first (classes) tab. */
(function () {
  const home = document.querySelector('.home'), nav = document.getElementById('sideNav');
  if (!home || !nav) return;
  home.querySelectorAll('[data-go]').forEach(b => b.addEventListener('click', () => nav.querySelector(`[data-page="${b.dataset.go}"]`)?.click()));
  const sync = () => {
    const on = nav.querySelector('.snav-btn.active, .snav-btn.on');
    const away = !!on && on.dataset.page !== 'classes';
    home.hidden = away;
    const px = document.querySelector('.px');
    if (px) px.hidden = away;
  };
  new MutationObserver(sync).observe(nav, { subtree: true, attributes: true, attributeFilter: ['class'] });
  sync();
})();

/* Phone tab bar: first four menu items plus the full menu. */
(function () {
  const nav = document.getElementById('sideNav');
  if (!nav) return;
  const bar = document.createElement('nav');
  bar.className = 'tabbar';
  const items = [...nav.querySelectorAll('.snav-btn, .snav-link')].slice(0, 4);
  const tabs = items.map(it => {
    const b = document.createElement('button'), label = document.createElement('span');
    b.type = 'button';
    label.textContent = it.querySelector('.snav-label').textContent.trim();
    b.append(it.querySelector('.snav-icon').cloneNode(true), label);
    b.onclick = () => it.click();
    bar.appendChild(b);
    return b;
  });
  const more = document.createElement('button');
  more.type = 'button';
  more.innerHTML = '<span class="snav-icon"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg></span><span>Menu</span>';
  more.onclick = e => { e.stopPropagation(); document.querySelector('.burger-btn')?.click(); };
  bar.appendChild(more);
  document.body.appendChild(bar);
  document.body.classList.add('has-tabs');
  const sync = () => items.forEach((it, i) => tabs[i].classList.toggle('on', it.matches('.active, .on')));
  new MutationObserver(sync).observe(nav, { subtree: true, attributes: true, attributeFilter: ['class'] });
  sync();
})();

/* Bao, the panda guide: gives a tip for the current page. Tap for the next one. */
(function () {
  const courses = document.querySelector('.co-list');
  if (!courses && !document.querySelector('.home')) return;
  const zh = document.documentElement.lang === 'zh', en = document.documentElement.lang === 'en';
  let tips = courses
    ? (zh ? ['选一个级别开始学习吧！', '每天学几个词就很棒了。'] : ['Pilih level yang sudah terbuka, yuk!', 'Tandai kata yang sudah hafal, nanti progresmu naik.', 'Level abu-abu dibuka oleh guru.'])
    : document.querySelector('.px')
      ? (zh ? ['点一个汉字来练习吧！'] : ['Klik salah satu hanzi buat latihan!', 'Sedikit tiap hari lebih ampuh daripada sekali banyak.', '加油! (jiāyóu), semangat!'])
      : (zh ? ['今天也加油！'] : ['Halo! Pilih kotak di atas untuk mulai.', '加油! (jiāyóu), semangat!']);
  if (en) tips = courses ? ['Pick an unlocked level!', 'Mark words you know to raise your progress.'] : ['Hi! Pick a box above to start.', '加油! (jiāyóu), keep going!'];
  const box = document.createElement('div');
  box.className = 'pd';
  box.innerHTML = `<div class="pd-bubble" role="status"><span></span><button type="button" aria-label="${zh ? '关闭' : 'Tutup'}">&times;</button></div><button type="button" class="pd-face" aria-label="Bao, ${zh ? '下一条提示' : 'tips berikutnya'}"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g class="pd-ear" fill="#2a1a14"><circle cx="23" cy="24" r="14"/><circle cx="77" cy="24" r="14"/></g><ellipse cx="50" cy="55" rx="41" ry="37" fill="#fffaf2" stroke="#2a1a14" stroke-width="2.5"/><g fill="#2a1a14"><ellipse cx="33" cy="52" rx="10" ry="12" transform="rotate(28 33 52)"/><ellipse cx="67" cy="52" rx="10" ry="12" transform="rotate(-28 67 52)"/></g><g class="pd-eye" fill="#fff"><circle cx="35" cy="50" r="4.2"/><circle cx="65" cy="50" r="4.2"/></g><g fill="#f4a08a"><ellipse cx="21" cy="68" rx="7" ry="4.5"/><ellipse cx="79" cy="68" rx="7" ry="4.5"/></g><ellipse cx="50" cy="65" rx="5" ry="3.5" fill="#2a1a14"/><path d="M42 72q4 5 8 0 4 5 8 0" fill="none" stroke="#2a1a14" stroke-width="2.5" stroke-linecap="round"/></svg></button>`;
  const bubble = box.querySelector('.pd-bubble'), text = bubble.firstChild, face = box.querySelector('.pd-face');
  let words = [...tips.slice(1),
    '加油 (jiāyóu): semangat!', '你很棒 (nǐ hěn bàng): kamu hebat!', '慢慢来 (mànmàn lái): pelan-pelan saja.',
    '做得好 (zuò de hǎo): kerja bagus!', '别放弃 (bié fàngqì): jangan menyerah.', '熟能生巧 (shú néng shēng qiǎo): latihan bikin mahir.',
    'Satu kata hari ini tetap kemajuan.', 'Salah itu bagian dari belajar, kok.', 'Sudah latihan hari ini? Yuk, sebentar saja!'];
  if (en) words = [...tips, '你很棒 (nǐ hěn bàng): you’re great!', '慢慢来 (mànmàn lái): take it slowly.', '做得好 (zuò de hǎo): well done!', '别放弃 (bié fàngqì): don’t give up.'];
  let i = 0, timer;
  const say = () => {
    if (i++ === 0) text.textContent = tips[0];
    else {
      let next;
      do { next = words[Math.floor(Math.random() * words.length)]; } while (next === text.textContent);
      text.textContent = next;
    }
    bubble.hidden = false;
    clearTimeout(timer); timer = setTimeout(() => { bubble.hidden = true; }, 7000);
  };
  face.onclick = () => { face.classList.remove('hop'); void face.offsetWidth; face.classList.add('hop'); say(); };
  bubble.querySelector('button').onclick = () => { bubble.hidden = true; };
  bubble.hidden = true;
  document.body.appendChild(box);
  setTimeout(say, 900);
})();

/* Indonesian for text written straight into templates and scripts. */
(function () {
  const src = document.getElementById('idDict');
  if (!src) return;
  const D = new Map(Object.entries(JSON.parse(src.textContent)));
  const SKIP = 'script,style,textarea,svg,[data-no-i18n],[lang^="zh"],[contenteditable],.hk-modal,.gs-panel';
  const RULES = [
    [/^(\d+)\/(\d+) words · (\d+)%$/, '$1/$2 kata · $3%'], [/^All (\d+) words$/, 'Semua $1 kata'],
    [/^Mastered (\d+) of (\d+) words$/, 'Hafal $1 dari $2 kata'], [/^Card (\d+) of (\d+)$/, 'Kartu $1 dari $2'],
    [/^(\d+) words$/, '$1 kata'], [/^words ·$/, 'kata ·'], [/^(HSK \d) · all (\d+) words$/, '$1 · semua $2 kata'],
    [/^([\d,]+) (?:new )?words (?:grouped by theme|that continue HSK \d).*$/, '$1 kata dikelompokkan per tema, lengkap dengan contoh kalimat.'],
    [/^(HSK \d) · (\d+) words · (\d+) mastered$/, '$1 · $2 kata · $3 sudah hafal']];
  const one = n => {
    const t = n.data.trim();
    let v = D.get(t);
    if (!v) for (const [re, out] of RULES) if (re.test(t)) { v = t.replace(re, out); break; }
    if (v && v !== t && n.parentElement && !n.parentElement.closest(SKIP)) n.data = n.data.replace(t, v);
  };
  const walk = root => {
    if (root.nodeType === 3) return one(root);
    if (root.nodeType !== 1) return;
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) one(w.currentNode);
    [root, ...root.querySelectorAll('[placeholder]')].forEach(el => {
      const v = D.get(el.getAttribute?.('placeholder'));
      if (v) el.setAttribute('placeholder', v);
    });
  };
  walk(document.body);
  new MutationObserver(list => list.forEach(r => r.addedNodes.forEach(walk))).observe(document.body, { childList: true, subtree: true });
})();
