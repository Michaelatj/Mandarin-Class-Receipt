/* Greeting + character of the day, shown on the student and teacher dashboards. */
(function () {
  const main = document.querySelector('.app-content');
  if (!main || !document.getElementById('sideNav') || !document.querySelector('[data-page="classes"]')) return;
  const zh = document.documentElement.lang === 'zh';
  const W = [['学','xué','to study'],['好','hǎo','good'],['书','shū','book'],['朋','péng','friend'],['爱','ài','to love'],['家','jiā','home'],['水','shuǐ','water'],['茶','chá','tea'],['问','wèn','to ask'],['听','tīng','to listen'],['说','shuō','to speak'],['读','dú','to read'],['写','xiě','to write'],['天','tiān','sky, day']];
  const d = new Date();
  const [c, py, en] = W[Math.floor((d - d.getTimezoneOffset() * 6e4) / 864e5) % W.length];
  const h = d.getHours(), i = h < 12 ? 0 : h < 18 ? 1 : 2;
  const hello = zh ? ['早上好', '下午好', '晚上好'][i] : ['Good morning', 'Good afternoon', 'Good evening'][i];
  const el = document.createElement('section');
  el.className = 'hz';
  el.innerHTML = `<div class="hz-seal" lang="zh">${c}</div><div class="hz-txt"><strong>${hello}</strong><span>${zh ? '今日汉字' : 'Character of the day'}: <b lang="zh-Latn">${py}</b>${zh ? '' : ', ' + en}</span></div>`;
  if ('speechSynthesis' in window) {
    const b = document.createElement('button');
    b.type = 'button';
    b.setAttribute('aria-label', zh ? '播放发音' : 'Play pronunciation');
    b.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 010 6M19 6a8 8 0 010 12"/></svg>';
    b.onclick = () => {
      const u = new SpeechSynthesisUtterance(c);
      u.lang = 'zh-CN'; u.rate = 0.8;
      u.onend = u.onerror = () => b.classList.remove('on');
      speechSynthesis.cancel(); b.classList.add('on'); speechSynthesis.speak(u);
    };
    el.appendChild(b);
  }
  main.prepend(el);
})();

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

/* Quick menu: Ctrl/Cmd+K or the Menu button in the daily widget. */
(function () {
  const items = [...document.querySelectorAll('#sideNav .snav-btn, #sideNav .snav-link')];
  if (!items.length || !window.HTMLDialogElement) return;
  const zh = document.documentElement.lang === 'zh';
  const dlg = document.createElement('dialog');
  dlg.className = 'qm';
  dlg.innerHTML = `<input type="search" aria-label="${zh ? '搜索菜单' : 'Search menu'}" placeholder="${zh ? '搜索菜单' : 'Search menu'}"><ul></ul>`;
  document.body.appendChild(dlg);
  const q = dlg.querySelector('input'), ul = dlg.querySelector('ul');
  const rows = items.map(it => {
    const li = document.createElement('li'), b = document.createElement('button');
    b.type = 'button';
    const icon = it.querySelector('.snav-icon'), label = it.querySelector('.snav-label');
    b.append(icon.cloneNode(true), label.textContent.trim());
    b.onclick = () => { dlg.close(); it.click(); };
    li.appendChild(b); ul.appendChild(li);
    return li;
  });
  q.oninput = () => rows.forEach(r => { r.hidden = !r.textContent.toLowerCase().includes(q.value.toLowerCase()); });
  q.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); rows.find(r => !r.hidden)?.firstChild.click(); } };
  const open = () => { if (dlg.open) return; q.value = ''; q.oninput(); dlg.showModal(); q.focus(); };
  dlg.onclick = e => { if (e.target === dlg) dlg.close(); };
  addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); open(); } });
  const hz = document.querySelector('.hz');
  if (hz) {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'qm-open'; b.textContent = zh ? '菜单搜索' : 'Search menu';
    b.onclick = open; hz.appendChild(b);
  }
})();
