(function () {
  var Z = window.ZA, $ = Z.$, el = Z.el, URL_ = '/api/admin/academy', state = null, tab = location.hash === '#registrations' ? 'regs' : 'courses';
  var COURSE = { open: 'Open', closed: 'Closed', hidden: 'Archived' };
  var REG = { unpaid: 'Not paid', pending: 'Paying online', reported: 'To confirm', review: 'Check amount', paid: 'Paid', failed: 'Failed', refunded: 'Refunded', cancelled: 'Cancelled' };
  function money(n) { return n ? 'RWF ' + String(n).replace(/\B(?=(\d{3})+$)/g, ',') : ''; }
  function day(d) { return d ? new Date(String(d).length === 10 ? d + 'T12:00:00' : d).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : ''; }
  function toConfirm() { return state.registrations.filter(function (r) { return r.status === 'reported' || r.status === 'review'; }).length; }

  function load() { return Z.api(URL_).then(function (r) { if (!r.ok) { $('table').textContent = ''; var e = el('div', 'empty'); e.appendChild(el('b', null, 'Something went wrong')); e.appendChild(document.createTextNode(r.error)); $('table').appendChild(e); return; } state = r; render(); }); }

  function render() {
    var t = $('tabs'); t.textContent = '';
    [['courses', 'Courses'], ['archive', 'Archived' + (archived().length ? ' (' + archived().length + ')' : '')], ['regs', 'Registrations' + (toConfirm() ? ' (' + toConfirm() + ' to confirm)' : '')]].forEach(function (x) {
      var b = Z.button('tab' + (tab === x[0] ? ' on' : ''), x[1], function () { tab = x[0]; render(); }); b.setAttribute('aria-pressed', tab === x[0]); t.appendChild(b);
    });
    var n = $('payNotice'); n.textContent = ''; n.hidden = (state.online && !state.test) || state.direct > 0;
    if (!n.hidden) { n.appendChild(document.createTextNode('Customers can register, but they have no way to pay yet. Set one up under ')); var a = el('a', null, 'Payment methods'); a.href = '/admin/payments/'; n.appendChild(a); n.appendChild(document.createTextNode('.')); }
    $('table').textContent = ''; if (tab === 'regs') regs(); else courses();
  }
  function head(cls, names) { var h = el('div', 'row head ' + cls); names.forEach(function (x) { h.appendChild(el('span', null, x)); }); var l = el('div', 'line'); l.appendChild(h); $('table').appendChild(l); }
  function row(cls, cells, go) { var r = Z.button('row ' + cls, null, go); cells.forEach(function (c) { r.appendChild(c); }); var l = el('div', 'line'); l.appendChild(r); $('table').appendChild(l); }
  function empty(title, text) { var e = el('div', 'empty'); e.appendChild(el('b', null, title)); e.appendChild(document.createTextNode(text)); $('table').appendChild(e); }
  function two(a, b) { var w = el('div', 'what'); w.appendChild(el('b', null, a)); w.appendChild(el('span', null, b)); return w; }

  function archived() { return state.courses.filter(function (c) { return c.status === 'hidden'; }); }
  function courses() {
    var old = tab === 'archive', list = old ? archived() : state.courses.filter(function (c) { return c.status !== 'hidden'; });
    $('hint').textContent = old ? 'Archived courses are not on the website. Open one to restore or delete it.' : 'Changes appear on the website within a minute.';
    if (!list.length) { empty(old ? 'Nothing archived' : 'No courses', old ? 'Courses you archive will appear here.' : 'Add a course, or restore one under Archived.'); return; }
    head('course-row', ['Course', 'Fee', 'Starts', 'Duration', 'Status']);
    list.forEach(function (c) {
      row('course-row', [two(c.name, c.short), el('span', 'cell strong wide', money(c.price) || 'Not set'), el('span', 'cell muted wide', day(c.start_date) || 'Not set'), el('span', 'cell muted wide', c.duration || 'Not set'), el('span', 'badge s-' + c.status, COURSE[c.status])], function () { edit(c); });
    });
  }
  function regs() {
    $('hint').textContent = '';
    if (!state.registrations.length) { empty('No registrations yet', 'People who register on a course page will appear here.'); return; }
    head('reg-row', ['Person', 'Course', 'Fee', 'Date', 'Payment']);
    state.registrations.forEach(function (r) {
      row('reg-row', [two(r.name, r.email), el('span', 'cell wide', r.course_name), el('span', 'cell strong wide', money(r.amount) || 'No fee set'), el('span', 'cell muted wide', day(r.created_at)), el('span', 'badge s-' + r.status, REG[r.status] + (r.test ? ' (test)' : ''))], function () { reg(r); });
    });
  }

  // A list of ready answers, plus "Something else…" with a text box.
  function pick(label, name, value, blank) {
    var list = state.choices[name], other = value && list.indexOf(value) < 0;
    var w = Z.field({ label: label, name: name, type: 'select', value: other ? '…' : value || (blank ? '' : list[0]), options: (blank ? [['', blank]] : []).concat(list.map(function (x) { return [x, x]; }), [['…', 'Something else…']]) });
    var i = el('input', 'other'); i.type = 'text'; i.maxLength = name === 'level' ? 60 : 120; i.name = name + '_other'; i.value = other ? value : ''; i.placeholder = 'Type it here'; i.setAttribute('aria-label', label + ', something else');
    function fit() { i.hidden = w.input.value !== '…'; }
    w.input.addEventListener('change', function () { fit(); if (!i.hidden) i.focus(); }); fit(); w.insertBefore(i, w.input.nextSibling); return w;
  }

  function edit(c) {
    Z.drawer(c ? c.name : 'New course', '', function (b) {
      var own = !c || c.custom, d = c || { status: 'open', learn: [], audience: [], requirements: [] };
      var f = Z.form(b, 'Save', function (v) {
        var o = {}; Array.prototype.forEach.call(v, function (i) { if (i.name) o[i.name] = i.value; });
        Object.keys(state.choices).forEach(function (k) { if (o[k] === '…') o[k] = o[k + '_other']; delete o[k + '_other']; });
        o.price = o.price.trim() === '' ? null : Number(o.price); if (c) o.slug = c.slug; return Z.api(URL_, 'POST', o);
      }, function () { Z.close(); Z.toast('Saved'); load(); });
      function add(o, to) { o.value = d[o.name]; var x = Z.field(o); (to || f).appendChild(x); }
      if (own) {
        add({ label: 'Course name', name: 'name', max: 60, help: c ? '' : 'The web address is made from this name and stays the same if you rename the course later.' });
        add({ label: 'Description', name: 'intro', type: 'textarea', max: 1500 });
        f.appendChild(pick('Level', 'level', d.level));
      } else f.appendChild(el('p', 'help', 'The name, description and level of this course are part of the website in four languages, so they are not edited here.'));
      var g = el('div', 'two'); f.appendChild(g);
      add({ label: 'Fee in RWF', name: 'price', type: 'number', help: 'Leave empty if it is not decided.' }, g); add({ label: 'Start date', name: 'start_date', type: 'date', help: 'Hidden from the website once it has passed.' }, g);
      g.appendChild(pick('Duration', 'duration', d.duration, 'Not decided yet')); g.appendChild(pick('Schedule', 'schedule', d.schedule, 'Not decided yet'));
      f.appendChild(pick('Format', 'format', d.format, 'Not decided yet'));
      if (d.status !== 'hidden') add({ label: 'Registration', name: 'status', type: 'select', options: [['open', 'Open: people can register'], ['closed', 'Closed: shown, but nobody can register']] });
      if (own) {
        var more = el('details', 'more-fields'); more.appendChild(el('summary', null, 'More details (optional)')); f.appendChild(more);
        add({ label: 'What people learn (one per line)', name: 'learn', type: 'textarea', rows: 5 }, more);
        add({ label: 'Who it is for (one per line)', name: 'audience', type: 'textarea', rows: 3 }, more);
        add({ label: 'What people need (one per line)', name: 'requirements', type: 'textarea', rows: 3 }, more);
        add({ label: 'Short text for the course list', name: 'short', max: 200, help: 'Leave empty to use the first sentence of the description.' }, more);
        more.open = !!(c && (d.learn.length || d.audience.length || d.requirements.length));
      }
      f.finish();
      if (c) {
        var end = el('div', 'd-end'), off = c.status === 'hidden';
        var act = function (method, body, said) { Z.api(URL_, method, body).then(function (r) { if (!r.ok) return Z.toast(r.error); Z.close(); Z.toast(said); load(); }); };
        if (!off) { var v = el('a', 'btn ghost sm', 'View page'); v.href = '/academy/courses/' + c.slug + '/'; v.target = '_blank'; v.rel = 'noopener'; end.appendChild(v); }
        end.appendChild(Z.button('btn ghost sm', off ? 'Restore' : 'Archive', function () { act('PATCH', { course: c.slug, archived: !off }, off ? 'Restored. People can register again' : 'Archived'); }));
        end.appendChild(Z.button('btn ghost sm del', 'Delete', function () {
          var n = state.registrations.filter(function (r) { return r.course_slug === c.slug; }).length;
          Z.ask('Delete ' + c.name + '?', 'It is removed from the website and from this list. This cannot be undone. ' + (n ? (n === 1 ? 'Its 1 registration stays' : 'Its ' + n + ' registrations stay') + ' under Registrations, with the payments. ' : '') + (off ? '' : 'Archive it instead if you may need it later.'), 'Delete', function () { act('DELETE', { slug: c.slug }, 'Deleted'); });
        }));
        b.appendChild(end);
      }
    });
  }

  function reg(r) {
    Z.drawer(r.name, '#' + r.ticket + ' · ' + r.course_name, function (b) {
      var a = el('div', 'd-actions'), m = el('a', 'btn ghost sm', 'Email'); m.href = 'mailto:' + r.email + '?subject=' + encodeURIComponent('Your course registration #' + r.ticket); a.appendChild(m);
      var digits = (r.phone || '').replace(/\D/g, ''); if (digits.length >= 8) { var w = el('a', 'btn ghost sm', 'WhatsApp'); w.href = 'https://wa.me/' + digits; w.target = '_blank'; w.rel = 'noopener'; a.appendChild(w); }
      b.appendChild(a);
      if (r.status === 'reported') b.appendChild(el('div', 'notice', r.name + ' says they paid by ' + r.method + '. Look for this in your account before you confirm: ' + r.report));
      if (r.status === 'review') b.appendChild(el('div', 'notice', 'Flutterwave received money, but not the full fee in RWF. Look at the payment in Flutterwave before you confirm.'));
      var dl = el('dl', 'dl');
      [['Payment', REG[r.status] + (r.test ? ' (test, no real money)' : '')], ['Fee', money(r.amount) || 'No fee set'], ['Paid with', r.method], ['Reported', r.report], ['Paid on', day(r.paid_at)], ['Registered', day(r.created_at)], ['Email', r.email], ['Phone', r.phone], ['Reference', r.tx_ref], ['Flutterwave ID', r.flw_id]]
        .forEach(function (p) { if (p[1]) { dl.appendChild(el('dt', null, p[0])); dl.appendChild(el('dd', null, p[1])); } });
      b.appendChild(dl);
      function send(body, said) { Z.api(URL_, 'PATCH', Object.assign({ registration: r.id }, body)).then(function (x) { if (!x.ok) return Z.toast(x.error); Z.toast(said || 'Flutterwave says: ' + REG[x.registration.status]); load(); reg(x.registration); }); }
      var end = el('div', 'd-end');
      if (r.checkable && state.online) end.appendChild(Z.button('btn ghost sm', 'Check with Flutterwave', function () { send({ check: true }); }));
      if (r.amount && r.status !== 'paid' && r.status !== 'refunded') end.appendChild(Z.button('btn sm', 'Confirm payment', function () { Z.ask('Confirm this payment?', 'Do this only when ' + money(r.amount) + ' is in your account. ' + r.name + ' gets an email that the place is confirmed.', 'Confirm payment', function () { send({ status: 'paid' }, 'Payment confirmed'); }); }));
      if (r.status === 'reported') end.appendChild(Z.button('btn ghost sm', 'Payment not found', function () { send({ status: 'unpaid' }, 'Set back to not paid'); }));
      if (r.status === 'paid') end.appendChild(Z.button('btn ghost sm del', 'Mark as refunded', function () { Z.ask('Mark as refunded?', 'This only changes your records. Send the money back in Flutterwave or from your account first.', 'Mark as refunded', function () { send({ status: 'refunded' }, 'Marked as refunded'); }); }));
      if (r.status !== 'paid' && r.status !== 'cancelled' && r.status !== 'refunded') end.appendChild(Z.button('btn ghost sm del', 'Cancel registration', function () { Z.ask('Cancel this registration?', 'The person does not get an email about it.', 'Cancel registration', function () { send({ status: 'cancelled' }, 'Registration cancelled'); }); }));
      if (r.status === 'cancelled') end.appendChild(Z.button('btn ghost sm', 'Reopen', function () { send({ status: 'unpaid' }, 'Reopened'); }));
      b.appendChild(end);
    });
  }
  $('addBtn').addEventListener('click', function () { if (state) edit(null); });
  load();
})();
