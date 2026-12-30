(function () {
  var Z = window.ZA, $ = Z.$, el = Z.el, URL_ = '/api/admin/academy', state = null, tab = location.hash === '#registrations' ? 'regs' : 'courses';
  var COURSE = { open: 'Open', closed: 'Closed', hidden: 'Hidden' };
  var REG = { unpaid: 'Not paid', pending: 'Paying online', reported: 'To confirm', review: 'Check amount', paid: 'Paid', failed: 'Failed', refunded: 'Refunded', cancelled: 'Cancelled' };
  function money(n) { return n ? 'RWF ' + String(n).replace(/\B(?=(\d{3})+$)/g, ',') : ''; }
  function day(d) { return d ? new Date(String(d).length === 10 ? d + 'T12:00:00' : d).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : ''; }
  function toConfirm() { return state.registrations.filter(function (r) { return r.status === 'reported' || r.status === 'review'; }).length; }

  function load() { return Z.api(URL_).then(function (r) { if (!r.ok) { $('table').textContent = ''; var e = el('div', 'empty'); e.appendChild(el('b', null, 'Something went wrong')); e.appendChild(document.createTextNode(r.error)); $('table').appendChild(e); return; } state = r; render(); }); }

  function render() {
    var t = $('tabs'); t.textContent = '';
    [['courses', 'Courses'], ['regs', 'Registrations' + (toConfirm() ? ' (' + toConfirm() + ' to confirm)' : '')]].forEach(function (x) {
      var b = Z.button('tab' + (tab === x[0] ? ' on' : ''), x[1], function () { tab = x[0]; render(); }); b.setAttribute('aria-pressed', tab === x[0]); t.appendChild(b);
    });
    var n = $('payNotice'); n.textContent = ''; n.hidden = (state.online && !state.test) || state.direct > 0;
    if (!n.hidden) { n.appendChild(document.createTextNode('Customers can register, but they have no way to pay yet. Set one up under ')); var a = el('a', null, 'Payment methods'); a.href = '/admin/payments/'; n.appendChild(a); n.appendChild(document.createTextNode('.')); }
    $('table').textContent = ''; if (tab === 'courses') courses(); else regs();
  }
  function head(cls, names) { var h = el('div', 'row head ' + cls); names.forEach(function (x) { h.appendChild(el('span', null, x)); }); var l = el('div', 'line'); l.appendChild(h); $('table').appendChild(l); }
  function row(cls, cells, go) { var r = Z.button('row ' + cls, null, go); cells.forEach(function (c) { r.appendChild(c); }); var l = el('div', 'line'); l.appendChild(r); $('table').appendChild(l); }
  function two(a, b) { var w = el('div', 'what'); w.appendChild(el('b', null, a)); w.appendChild(el('span', null, b)); return w; }

  function courses() {
    head('course-row', ['Course', 'Fee', 'Starts', 'Duration', 'Status']);
    state.courses.forEach(function (c) {
      row('course-row', [two(c.name, c.short), el('span', 'cell strong wide', money(c.price) || 'Not set'), el('span', 'cell muted wide', day(c.start_date) || 'Not set'), el('span', 'cell muted wide', c.duration || 'Not set'), el('span', 'badge s-' + c.status, COURSE[c.status])], function () { edit(c); });
    });
    $('hint').textContent = 'Changes appear on the website within a minute.';
  }
  function regs() {
    $('hint').textContent = '';
    if (!state.registrations.length) { var e = el('div', 'empty'); e.appendChild(el('b', null, 'No registrations yet')); e.appendChild(document.createTextNode('People who register on a course page will appear here.')); $('table').appendChild(e); return; }
    head('reg-row', ['Person', 'Course', 'Fee', 'Date', 'Payment']);
    state.registrations.forEach(function (r) {
      row('reg-row', [two(r.name, r.email), el('span', 'cell wide', r.course_name), el('span', 'cell strong wide', money(r.amount) || 'No fee set'), el('span', 'cell muted wide', day(r.created_at)), el('span', 'badge s-' + r.status, REG[r.status] + (r.test ? ' (test)' : ''))], function () { reg(r); });
    });
  }

  function edit(c) {
    Z.drawer(c ? c.name : 'New course', '', function (b) {
      var own = !c || c.custom, d = c || { status: 'open', learn: [], audience: [], requirements: [] };
      var f = Z.form(b, 'Save', function (v) {
        var o = {}; Array.prototype.forEach.call(v, function (i) { if (i.name) o[i.name] = i.value; });
        o.price = o.price.trim() === '' ? null : Number(o.price); if (c) o.slug = c.slug; return Z.api(URL_, 'POST', o);
      }, function () { Z.close(); Z.toast('Saved'); load(); });
      function add(o, to) { o.value = d[o.name]; var x = Z.field(o); (to || f).appendChild(x); }
      if (own) {
        add({ label: 'Course name', name: 'name', max: 60, help: c ? '' : 'The web address is made from this name and stays the same if you rename the course later.' });
        add({ label: 'In one sentence', name: 'short', max: 200 });
        add({ label: 'Description', name: 'intro', type: 'textarea', max: 1500 });
        add({ label: 'What people learn (one per line)', name: 'learn', type: 'textarea', rows: 6 });
        add({ label: 'Who it is for (one per line, optional)', name: 'audience', type: 'textarea', rows: 3 });
        add({ label: 'What people need (one per line, optional)', name: 'requirements', type: 'textarea', rows: 3 });
        add({ label: 'Level', name: 'level', max: 60, placeholder: 'Beginner friendly' });
      } else f.appendChild(el('p', 'help', 'The name and description of this course are part of the website in four languages, so they are not edited here.'));
      var g = el('div', 'two'); f.appendChild(g);
      add({ label: 'Fee in RWF', name: 'price', type: 'number', help: 'Leave empty if it is not decided.' }, g); add({ label: 'Start date', name: 'start_date', type: 'date', help: 'Hidden from the website once it has passed.' }, g);
      add({ label: 'Duration', name: 'duration', max: 120, placeholder: '8 weeks' }, g); add({ label: 'Format', name: 'format', max: 120, placeholder: 'In person, Kigali' }, g);
      add({ label: 'Schedule', name: 'schedule', max: 120, placeholder: 'Monday and Wednesday, 18:00 to 20:00' });
      add({ label: 'Registration', name: 'status', type: 'select', options: [['open', 'Open: people can register'], ['closed', 'Closed: shown, but nobody can register'], ['hidden', 'Hidden: not listed on the website']] });
      f.finish();
      if (c) {
        var end = el('div', 'd-end'), v = el('a', 'btn ghost sm', 'View page'); v.href = '/academy/courses/' + c.slug + '/'; v.target = '_blank'; v.rel = 'noopener'; end.appendChild(v);
        if (c.custom) end.appendChild(Z.button('btn ghost sm del', 'Delete', function () { Z.ask('Delete ' + c.name + '?', 'Its page disappears from the website. Registrations stay in your records.', 'Delete', function () { Z.api(URL_, 'DELETE', { slug: c.slug }).then(function (r) { if (!r.ok) return Z.toast(r.error); Z.close(); Z.toast('Deleted'); load(); }); }); }));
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
