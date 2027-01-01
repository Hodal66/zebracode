/* Shared by /admin/academy/ and /admin/integrations/: theme, menu, session, drawer, forms. */
window.ZA = (function () {
  var $ = function (id) { return document.getElementById(id); }, opener = null;
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined && text !== null) n.textContent = text; return n; }
  function button(cls, text, go) { var b = el('button', cls, text); b.type = 'button'; b.addEventListener('click', go); return b; }

  function setTheme(t) { document.documentElement.setAttribute('data-theme', t); $('themeLabel').textContent = t === 'dark' ? 'Light theme' : 'Dark theme'; try { localStorage.setItem('zc_admin_theme', t); } catch (e) {} }
  var saved = null; try { saved = localStorage.getItem('zc_admin_theme'); } catch (e) {}
  setTheme(saved || (matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'));
  $('themeBtn').addEventListener('click', function () { setTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark'); });
  $('menuBtn').addEventListener('click', function () { $('side').classList.toggle('open'); });
  $('logoutBtn').addEventListener('click', function () { fetch('/api/admin/logout', { method: 'POST', credentials: 'same-origin' }).then(function () { location.href = '/admin/'; }); });

  // Resolves to the reply. Without a session it goes to the sign-in page instead.
  function api(path, method, body) {
    var init = { method: method || 'GET', credentials: 'same-origin', headers: {} };
    if (body) { init.headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(body); }
    return fetch(path, init).then(function (r) {
      if (r.status === 401) { location.href = '/admin/'; return new Promise(function () {}); }
      return r.json().catch(function () { return {}; });
    }).then(function (d) { $('app').hidden = false; return d.ok ? d : { ok: false, error: d.error || 'Something went wrong. Try again.', errors: d.errors || {} }; })
      .catch(function () { $('app').hidden = false; return { ok: false, error: 'Network error. Check your connection.', errors: {} }; });
  }
  function toast(t) { var n = $('toast'); n.textContent = t; n.classList.add('show'); clearTimeout(toast.t); toast.t = setTimeout(function () { n.classList.remove('show'); }, Math.max(2200, t.length * 70)); }

  function drawer(title, sub, fill) {
    var d = $('drawer'); if (!d.classList.contains('open')) opener = document.activeElement; d.textContent = '';
    var h = el('div', 'd-head'), ht = el('div'); ht.appendChild(el('h2', null, title)); if (sub) ht.appendChild(el('p', 'sub', sub)); h.appendChild(ht);
    var x = button('d-close', '×', close); x.setAttribute('aria-label', 'Close'); h.appendChild(x); d.appendChild(h);
    var b = el('div', 'd-body'); d.appendChild(b); fill(b);
    d.removeAttribute('inert'); d.classList.add('open'); d.setAttribute('aria-hidden', 'false'); $('scrim').classList.add('open'); d.scrollTop = 0; x.focus();
  }
  function close() {
    var d = $('drawer'); if (!d.classList.contains('open')) return;
    d.classList.remove('open'); d.setAttribute('aria-hidden', 'true'); d.setAttribute('inert', ''); d.textContent = ''; $('scrim').classList.remove('open');
    if (opener && document.contains(opener)) opener.focus();
  }
  $('scrim').addEventListener('click', close);
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !$('confirm').open) { close(); $('side').classList.remove('open'); } });

  var yes = null;
  function ask(title, text, label, go) { $('confirmTitle').textContent = title; $('confirmText').textContent = text; $('confirmYes').textContent = label; yes = go; $('confirm').showModal(); $('confirmNo').focus(); }
  $('confirmNo').addEventListener('click', function () { $('confirm').close(); });
  $('confirmYes').addEventListener('click', function () { $('confirm').close(); yes(); });

  // One labelled field. o: {label, name, value, type: text|date|number|password|textarea|select, options, help, rows, placeholder, max}
  function field(o) {
    var w = el('div', 'fld'), id = 'f-' + o.name, l = el('label', null, o.label), i; l.htmlFor = id; w.appendChild(l);
    if (o.type === 'textarea') { i = el('textarea'); i.rows = o.rows || 4; }
    else if (o.type === 'select') { i = el('select'); o.options.forEach(function (p) { var n = el('option', null, p[1]); n.value = p[0]; i.appendChild(n); }); }
    else { i = el('input'); i.type = o.type || 'text'; if (o.type === 'number') { i.min = 1; i.step = 1; i.inputMode = 'numeric'; } if (o.type === 'password') i.autocomplete = 'new-password'; }
    i.id = id; i.name = o.name; if (o.max) i.maxLength = o.max; if (o.placeholder) i.placeholder = o.placeholder;
    if (o.value !== undefined && o.value !== null) i.value = o.value;
    w.appendChild(i); if (o.type === 'password' && window.ZEye) window.ZEye(i); var hp = el('p', 'help', o.help || ''); hp.id = id + '-h'; if (o.help) w.appendChild(hp);
    var e = el('span', 'field-err'); e.id = id + '-e'; e.setAttribute('role', 'alert'); w.appendChild(e); i.setAttribute('aria-describedby', id + '-e' + (o.help ? ' ' + id + '-h' : ''));
    w.input = i; w.help = hp; return w;
  }
  function checkbox(label, name, on) { var l = el('label', 'check'), i = el('input'); i.type = 'checkbox'; i.name = name; i.checked = on; l.appendChild(i); l.appendChild(document.createTextNode(label)); l.input = i; return l; }

  // A form that sends on submit, shows errors next to their fields, and calls done(reply) when saved.
  function form(parent, label, send, done) {
    var f = el('form'); f.noValidate = true; var foot = el('div', 'form-foot'), b = el('button', 'btn', label), e = el('span', 'field-err'); b.type = 'submit'; e.setAttribute('role', 'alert');
    foot.appendChild(b); foot.appendChild(e); parent.appendChild(f);
    f.finish = function () { f.appendChild(foot); };
    f.addEventListener('submit', function (ev) {
      ev.preventDefault(); if (b.disabled) return;
      f.querySelectorAll('.field-err').forEach(function (x) { x.textContent = ''; }); f.querySelectorAll('[aria-invalid]').forEach(function (x) { x.removeAttribute('aria-invalid'); });
      b.disabled = true; b.textContent = 'One moment…';
      send(f.elements).then(function (r) {
        b.disabled = false; b.textContent = label; if (r.ok) return done(r);
        e.textContent = r.error; var first = null;
        Object.keys(r.errors).forEach(function (k) { var i = f.elements[k], m = $('f-' + k + '-e'); if (!i || !m) { e.textContent = r.errors[k]; return; } m.textContent = r.errors[k]; i.setAttribute('aria-invalid', 'true'); first = first || i; });
        if (first) first.focus();
      });
    });
    return f;
  }
  function copy(text, what) { if (navigator.clipboard) navigator.clipboard.writeText(text).then(function () { toast(what + ' copied'); }, function () { toast('Select the text and copy it'); }); }
  return { $: $, el: el, button: button, api: api, toast: toast, drawer: drawer, close: close, ask: ask, field: field, checkbox: checkbox, form: form, copy: copy };
})();
