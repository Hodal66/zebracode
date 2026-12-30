/* Moving between zebracode.app and academy.zebracode.app: a link to the academy carries the page it was on after "#from=",
   and whoever arrives from the academy gets a banner back to the page they left. Loaded by site.js and by admin/bell.js.
   The academy has the same code in public/assets/portal.js. Only a path is carried, so the banner can never lead to another site. */
(function () {
  'use strict';
  var OTHER = 'https://academy.zebracode.app', KEY = 'zc_from', T = window.zcT || function (s) { return s; };
  function keep(v) { try { if (v) sessionStorage.setItem(KEY, v); else sessionStorage.removeItem(KEY); } catch (e) {} }
  function kept() { try { return sessionStorage.getItem(KEY); } catch (e) { return null; } }

  function leave(e) {
    var a = e.target.closest && e.target.closest('a[href^="' + OTHER + '"]');
    if (!a || a.hash || a.hasAttribute('data-crossing')) return;
    a.hash = 'from=' + encodeURIComponent(location.pathname + location.search);
  }
  document.addEventListener('click', leave, true);
  document.addEventListener('auxclick', leave, true);

  var from = kept(), hash = location.hash.match(/^#from=(.+)$/);
  if (hash) {
    try { from = decodeURIComponent(hash[1]); } catch (e) { from = null; }
    history.replaceState(null, '', location.pathname + location.search);
  }
  if (!from || !/^\/(?!\/)[\w\-.~\/?=&%+,:@]*$/.test(from)) return;
  keep(from);

  var css = document.createElement('style');
  css.textContent = '.crossing{display:flex;align-items:center;justify-content:center;gap:8px;min-height:44px;padding:0 52px;position:relative;background:#1f55cf;font:600 .92rem/1.3 "Manrope",system-ui,sans-serif}'
    + '.crossing a{color:#fff;padding:12px 4px;text-decoration:underline;text-underline-offset:3px}.crossing button{position:absolute;right:4px;top:0;width:44px;height:44px;border:0;background:none;color:#fff;font-size:1.4rem;line-height:1;cursor:pointer}'
    + '.crossing :focus-visible{outline:2px solid #fff;outline-offset:-4px}body.crossed{padding-top:44px}';
  document.head.appendChild(css);
  var bar = document.createElement('div'), link = document.createElement('a'), close = document.createElement('button'), header = document.getElementById('siteHeader');
  bar.className = 'crossing'; bar.setAttribute('role', 'region'); bar.setAttribute('aria-label', T('Back to Zebra Code Academy'));
  link.href = OTHER + from; link.setAttribute('data-crossing', ''); link.textContent = T('Back to Zebra Code Academy');
  close.type = 'button'; close.textContent = '\u00d7'; close.setAttribute('aria-label', T('Close'));
  function gone() { keep(null); bar.remove(); document.body.classList.remove('crossed'); }
  link.addEventListener('click', function () { setTimeout(gone, 0); });
  close.addEventListener('click', gone);
  bar.appendChild(link); bar.appendChild(close);
  if (header) { header.insertBefore(bar, header.firstChild); document.body.classList.add('crossed'); }  // this header is fixed, so the page moves down
  else document.body.insertBefore(bar, document.body.firstChild);
})();
