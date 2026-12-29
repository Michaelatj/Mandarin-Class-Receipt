/* slides-images.js - the "Gambar slide" page. Pictures are shrunk in the browser before they are sent. */
(function () {
  'use strict';
  const root = document.querySelector('.qz-shell');
  const MAX_SIDE = 1280, MAX_BYTES = 700000;

  async function shrink(file) {
    let bmp;
    try { bmp = await createImageBitmap(file); } catch (e) { throw new Error('bukan gambar yang bisa dibaca (pakai JPG, PNG, atau WEBP)'); }
    let side = MAX_SIDE, quality = 0.85, blob;
    do {
      const k = Math.min(1, side / Math.max(bmp.width, bmp.height));
      const c = document.createElement('canvas');
      c.width = Math.max(1, Math.round(bmp.width * k)); c.height = Math.max(1, Math.round(bmp.height * k));
      const g = c.getContext('2d');
      g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height);        // JPEG has no transparency
      g.drawImage(bmp, 0, 0, c.width, c.height);
      blob = await new Promise((done) => c.toBlob(done, 'image/jpeg', quality));
      side = Math.round(side * 0.8); quality -= 0.08;
    } while (blob.size > MAX_BYTES && side > 300);
    return blob;
  }

  async function send(url, options) {
    options.headers = Object.assign({ 'X-CSRFToken': _CSRF }, options.headers);
    const r = await fetch(url, Object.assign({ method: 'POST' }, options));
    const data = await r.json().catch(() => ({}));
    if (!r.ok || !data.ok) throw new Error(data.msg || 'gagal, muat ulang halaman lalu coba lagi');
  }

  async function upload(file, index) {
    const body = new FormData();
    body.append('file', await shrink(file), file.name);
    if (index !== undefined) body.append('index', index);
    await send(root.dataset.upload, { body });
  }

  document.getElementById('im-bulk')?.addEventListener('change', async (e) => {
    const files = [...e.target.files], out = document.getElementById('im-result');
    const failed = [];
    let ok = 0;
    for (const [i, f] of files.entries()) {
      out.textContent = 'Mengunggah ' + (i + 1) + ' / ' + files.length + '...';
      try { await upload(f); ok++; } catch (err) { failed.push(f.name + ': ' + err.message); }
    }
    e.target.value = '';
    out.textContent = ok + ' gambar terpasang.' + (failed.length ? '\n' + failed.join('\n') : '');
    if (ok && !failed.length) location.reload();
    else if (ok) { const b = document.createElement('button'); b.type = 'button'; b.className = 'btn bgh qz-btn-sm'; b.textContent = 'Muat ulang daftar'; b.onclick = () => location.reload(); out.append('\n', b); }
  });

  document.addEventListener('change', async (e) => {
    const row = e.target.closest('.im-row');
    if (!row) return;
    const index = Number(row.dataset.index);
    try {
      if (e.target.classList.contains('im-one') && e.target.files[0]) { await upload(e.target.files[0], index); location.reload(); }
      if (e.target.classList.contains('im-pos')) {
        await send(root.dataset.update, { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ index, position: e.target.value }) });
        showToast('Posisi disimpan');
      }
    } catch (err) { e.target.value = e.target.type === 'file' ? '' : e.target.value; showToast(err.message, 'err'); }
  });

  document.addEventListener('click', async (e) => {
    const del = e.target.closest('.im-del');
    if (!del || !confirm('Lepas gambar dari slide ini?')) return;
    try {
      await send(root.dataset.update, { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ index: Number(del.closest('.im-row').dataset.index), remove: true }) });
      location.reload();
    } catch (err) { showToast(err.message, 'err'); }
  });
})();
