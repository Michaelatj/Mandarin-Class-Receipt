/* gamesets-board.js - the "🏆 Scores" button of a game set on the Games page (teacher and student).
   Fetches the ranking of one game (or the total of all games) and draws it with textContent. */
(function () {
  const medal = ['🥇', '🥈', '🥉'];

  async function load(box) {
    const list = box.querySelector('.gm-board-list'), game = box.querySelector('.gs-board-game').value;
    list.replaceChildren(row('Loading…'));
    try {
      const r = await fetch(box.dataset.url.replace('GAME', game), { credentials: 'same-origin' });
      const j = await r.json();
      list.replaceChildren(...(j.ok && j.rows.length
        ? j.rows.map((x, i) => {
            const li = document.createElement('li');
            if (x.me) li.className = 'me';
            const rank = document.createElement('span'); rank.className = 'gm-board-rank'; rank.textContent = medal[i] || String(i + 1);
            const name = document.createElement('span'); name.className = 'gm-board-name'; name.textContent = x.name;
            const best = document.createElement('b'); best.textContent = String(x.best);
            li.append(rank, name, best);
            return li;
          })
        : [row('Nobody has played this one yet.')]));
    } catch (e) { list.replaceChildren(row('Could not load the scores.')); }
  }
  function row(text) { const li = document.createElement('li'); li.className = 'gm-board-empty'; li.textContent = text; return li; }

  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act="board"]');
    if (!b) return;
    const box = b.closest('.gs-set').querySelector('.gs-board');
    box.hidden = !box.hidden;
    if (!box.hidden) load(box);
  });
  document.addEventListener('change', (e) => {
    if (e.target.classList.contains('gs-board-game')) load(e.target.closest('.gs-board'));
  });
})();
