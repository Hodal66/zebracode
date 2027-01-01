// The eye in a password or key box: shows what was typed, and hides it again before the form is sent.
window.ZEye = function (input) {
  var box = document.createElement('span'), b = document.createElement('button');
  box.className = 'secret'; b.type = 'button'; b.className = 'eye'; input.parentNode.insertBefore(box, input); box.appendChild(input); box.appendChild(b);
  b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/><path class="slash" d="M4 4l16 16"/></svg>';
  var what = input.autocomplete === 'current-password' ? 'password' : 'key';
  function show(on) { input.type = on ? 'text' : 'password'; b.setAttribute('aria-label', (on ? 'Hide ' : 'Show ') + what); }
  show(false);
  b.addEventListener('click', function () { var from = input.selectionStart, to = input.selectionEnd; show(input.type === 'password'); input.focus(); input.setSelectionRange(from, to); });
  document.addEventListener('submit', function (e) { if (e.target === input.form) show(false); }, true);
  window.addEventListener('pagehide', function () { show(false); });
};
(function () { var p = document.getElementById('password'); if (p) window.ZEye(p); })();
