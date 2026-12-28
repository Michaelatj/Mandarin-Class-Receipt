/* fontsize.js - the "Font size" dropdown at the top of the page. It scales the root font size, so every rem-based
   text on the page follows. Saved on this device. */
(function () {
  'use strict';
  const root = document.documentElement;
  const base = parseFloat(getComputedStyle(root).fontSize) || 15;
  const select = document.getElementById('site-font');
  function apply(value) { root.style.fontSize = value === '100' ? '' : (base * Number(value) / 100) + 'px'; }
  let saved = '100';
  try { saved = localStorage.getItem('siteFont') || '100'; } catch (e) {}
  if (!select || ![...select.options].some((o) => o.value === saved)) saved = '100';
  apply(saved);
  if (!select) return;
  select.value = saved;
  select.addEventListener('change', () => {
    apply(select.value);
    try { localStorage.setItem('siteFont', select.value); } catch (e) {}
    select.blur();                               // so arrows and space work on the page again
  });
})();
