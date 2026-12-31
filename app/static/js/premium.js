/* Same line icons for headings and buttons on every page. Quiz and game content is left alone. */
(function () {
  const P = {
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
  const SEL = 'h1,h2,h3,h4,.card-title,.card-title-icon,.form-title,.btn';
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
  const dlg = document.querySelector('.px-dlg'), body = dlg.querySelector('.px-body');
  const mix = a => a.map(v => [Math.random(), v]).sort((x, y) => x[0] - y[0]).map(v => v[1]);
  const make = (tag, cls, text) => Object.assign(document.createElement(tag), { className: cls, textContent: text || '' });
  let queue, pos, score;
  function show() {
    body.textContent = '';
    if (pos === queue.length) {
      const a = make('a', 'btn', 'Lanjut ke flashcards'); a.href = `/hsk${level}/flashcards`;
      body.append(make('p', 'px-big', `${score}/${queue.length}`), make('p', '', 'jawaban benar'), a);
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
        const next = make('button', 'btn', 'Lanjut'); next.type = 'button'; next.onclick = () => { pos++; show(); };
        after.append(make('p', '', `${w.sentence[0]} ${w.sentence[2]}`), next); next.focus();
      };
      opts.append(b);
    });
    body.append(make('p', 'px-step', `${pos + 1} dari ${queue.length}`), make('p', 'px-big', w.hanzi),
      make('p', '', key === 'arti' ? 'Apa artinya?' : 'Bagaimana pinyinnya?'), opts, after);
  }
  document.querySelectorAll('[data-px]').forEach(t => t.addEventListener('click', () => {
    const first = words[+t.dataset.px] || words[0];
    queue = [first, ...words.filter(w => w !== first)].flatMap(w => [{ w, key: 'arti' }, { w, key: 'pinyin' }]);
    pos = score = 0; show(); dlg.showModal();
  }));
  dlg.querySelector('.px-close').onclick = () => dlg.close();
})();
