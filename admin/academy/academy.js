(function () {
  var Z = window.ZA, $ = Z.$, el = Z.el, URL_ = '/api/admin/academy', state = null, tab = 'courses', pay = '', course = '';
  // Menu links and emails point here: #students, #to-confirm, #archive, or #ZC00000012 for one student's enrolment.
  var HASH = { courses: '', archive: '#archive', regs: '#students' };
  var COURSE = { open: 'Open', closed: 'Closed', hidden: 'Archived' };
  var REG = { unpaid: 'Not paid', pending: 'Paying online', reported: 'To confirm', review: 'Check amount', paid: 'Paid', failed: 'Failed', refunded: 'Refunded', cancelled: 'Cancelled' };
  function money(n) { return n ? 'RWF ' + String(n).replace(/\B(?=(\d{3})+$)/g, ',') : ''; }
  function day(d) { return d ? new Date(String(d).length === 10 ? d + 'T12:00:00' : d).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : ''; }
  var GROUP = { confirm: ['reported', 'review'], owing: ['unpaid', 'pending', 'failed'], paid: ['paid'] };
  function inGroup(g) { return function (r) { return !g || GROUP[g].indexOf(r.status) >= 0; }; }
  function count(g) { return state.registrations.filter(inGroup(g)).length; }
  function studentsOf(c) { return state.registrations.filter(function (r) { return r.course_slug === c.slug && r.status !== 'cancelled'; }).length; }
  function go(to, group, slug) { tab = to; pay = group || ''; course = slug || ''; history.replaceState(null, '', location.pathname + HASH[to]); render(); }
  function route() {
    var h = location.hash.slice(1), one = /^ZC\d+$/.test(h) && state.registrations.filter(function (r) { return r.ticket === h; })[0];
    tab = h === 'archive' ? 'archive' : h === 'students' || h === 'registrations' || h === 'to-confirm' || /^ZC/.test(h) ? 'regs' : 'courses';
    pay = h === 'to-confirm' ? 'confirm' : ''; course = ''; render(); $('side').classList.remove('open');
    if (one) reg(one); else { Z.close(); if (/^ZC/.test(h)) Z.toast('There is no course enrolment for #' + h); }
  }
  window.addEventListener('hashchange', function () { if (state) load(true); });

  function load(moved) { return Z.api(URL_).then(function (r) { if (!r.ok) { $('table').textContent = ''; var e = el('div', 'empty'); e.appendChild(el('b', null, 'Something went wrong')); e.appendChild(document.createTextNode(r.error)); $('table').appendChild(e); return; } var first = !state; state = r; if (first || moved) route(); else render(); if (window.zcBell) window.zcBell(); }); }

  function render() {
    var t = $('tabs'); t.textContent = '';
    [['courses', 'Courses'], ['regs', 'Students' + (state.registrations.length ? ' (' + state.registrations.length + ')' : '')], ['archive', 'Archived courses' + (archived().length ? ' (' + archived().length + ')' : '')]].forEach(function (x) {
      var b = Z.button('tab' + (tab === x[0] ? ' on' : ''), x[1], function () { go(x[0]); }); b.setAttribute('aria-pressed', tab === x[0]); t.appendChild(b);
    });
    var st = tab === 'regs';
    $('title').textContent = st ? 'Students' : 'Courses'; $('subtitle').textContent = st ? 'Who enrolled, in which course, and who paid' : 'What the Academy offers';
    [['navStudents', st], ['navCourses', !st]].forEach(function (x) { $(x[0]).classList.toggle('on', x[1]); if (x[1]) $(x[0]).setAttribute('aria-current', 'page'); else $(x[0]).removeAttribute('aria-current'); });
    $('addBtn').hidden = st; cards(st);
    var n = $('payNotice'); n.textContent = ''; n.hidden = (state.online && !state.test) || state.direct > 0;
    if (!n.hidden) { n.appendChild(document.createTextNode('Customers can register, but they have no way to pay yet. Set one up under ')); var a = el('a', null, 'Integrations'); a.href = '/admin/integrations/'; n.appendChild(a); n.appendChild(document.createTextNode('.')); }
    $('table').textContent = ''; if (tab === 'regs') regs(); else courses();
  }
  function cards(on) {
    var box = $('kpis'), by = $('byCourse'); box.textContent = by.textContent = ''; box.hidden = by.hidden = !on || !state.registrations.length; if (box.hidden) return;
    var got = state.registrations.reduce(function (n, r) { return n + (r.status === 'paid' && !r.test ? r.amount || 0 : 0); }, 0);
    [['', 'All students', 'Everyone who enrolled'], ['confirm', 'To confirm', count('confirm') ? 'They say they paid. Check it' : 'Nothing to check'], ['owing', 'Not paid yet', 'Enrolled, no payment so far'], ['paid', 'Paid', got ? money(got) + ' received' : 'No payments yet']].forEach(function (k) {
      var b = Z.button('kpi' + (pay === k[0] ? ' active' : ''), null, function () { pay = k[0]; render(); }); b.setAttribute('aria-pressed', pay === k[0]);
      b.appendChild(el('div', 'lab', k[1])); b.appendChild(el('div', 'num', String(count(k[0])))); b.appendChild(el('div', 'hint', k[2])); box.appendChild(b);
    });
    var names = {}; state.registrations.forEach(function (r) { names[r.course_slug] = names[r.course_slug] || r.course_name; }); if (course && !names[course]) course = '';
    [['', 'All courses']].concat(Object.keys(names).map(function (k) { return [k, names[k]]; })).forEach(function (x) { var o = el('option', null, x[1]); o.value = x[0]; by.appendChild(o); });
    by.value = course;
  }
  $('byCourse').addEventListener('change', function () { course = $('byCourse').value; render(); });
  function head(cls, names) { var h = el('div', 'row head ' + cls); names.forEach(function (x) { h.appendChild(el('span', null, x)); }); var l = el('div', 'line'); l.appendChild(h); $('table').appendChild(l); }
  function row(cls, cells, go) { var r = Z.button('row ' + cls, null, go); cells.forEach(function (c) { r.appendChild(c); }); var l = el('div', 'line'); l.appendChild(r); $('table').appendChild(l); }
  function empty(title, text) { var e = el('div', 'empty'); e.appendChild(el('b', null, title)); e.appendChild(document.createTextNode(text)); $('table').appendChild(e); }
  function two(a, b) { var w = el('div', 'what'); w.appendChild(el('b', null, a)); w.appendChild(el('span', null, b)); return w; }

  function archived() { return state.courses.filter(function (c) { return c.status === 'hidden'; }); }
  function courses() {
    var old = tab === 'archive', list = old ? archived() : state.courses.filter(function (c) { return c.status !== 'hidden'; });
    $('hint').textContent = old ? 'Archived courses are not on the website. Open one to restore or delete it.' : 'Changes appear on the website within a minute.';
    if (!list.length) { empty(old ? 'Nothing archived' : 'No courses', old ? 'Courses you archive will appear here.' : 'Add a course, or restore one under Archived.'); return; }
    head('course-row', ['Course', 'Fee', 'Starts', 'Duration', 'Students', 'Status']);
    list.forEach(function (c) {
      row('course-row', [two(c.name, c.short), el('span', 'cell strong wide', money(c.price) || 'Not set'), el('span', 'cell muted wide', day(c.start_date) || 'Not set'), el('span', 'cell muted wide', c.duration || 'Not set'), el('span', 'cell strong wide', String(studentsOf(c))), el('span', 'badge s-' + c.status, COURSE[c.status])], function () { edit(c); });
    });
  }
  function regs() {
    $('hint').textContent = '';
    if (!state.registrations.length) { empty('No students yet', 'People who register on a course page will appear here.'); return; }
    var list = state.registrations.filter(inGroup(pay)).filter(function (r) { return !course || r.course_slug === course; });
    if (!list.length) { empty('No students here', 'Choose All students or another course to see more.'); return; }
    $('hint').textContent = 'Open a student to see the details or confirm a payment.';
    head('reg-row', ['Student', 'Course', 'Fee', 'Enrolled', 'Payment']);
    list.forEach(function (r) {
      var who = two(r.name, '#' + r.ticket + ' · ' + r.email); who.appendChild(el('span', 'narrow', r.course_name + ' · ' + (money(r.amount) || 'No fee set')));
      row('reg-row', [who, el('span', 'cell wide', r.course_name), el('span', 'cell strong wide', money(r.amount) || 'No fee set'), el('span', 'cell muted wide', day(r.created_at)), el('span', 'badge s-' + r.status, REG[r.status] + (r.test ? ' (test)' : ''))], function () { reg(r); });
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

  // The picture is cut to 16:9 and made small here, so any photo can be chosen and pages stay fast.
  function shrink(file) {
    return new Promise(function (ok, no) {
      var r = new FileReader(); r.onerror = no;
      r.onload = function () {
        var i = new Image(); i.onerror = no;
        i.onload = function () {
          var W = 960, H = 540, k = Math.max(W / i.width, H / i.height), c = document.createElement('canvas'), x = c.getContext('2d'), q = 0.85, out; c.width = W; c.height = H;
          x.fillStyle = '#fff'; x.fillRect(0, 0, W, H); x.drawImage(i, (W - i.width * k) / 2, (H - i.height * k) / 2, i.width * k, i.height * k);
          do { out = c.toDataURL('image/jpeg', q); q -= 0.15; } while (out.length > 400000 && q > 0.3);
          ok(out);
        };
        i.src = r.result;
      };
      r.readAsDataURL(file);
    });
  }
  function picture(now) {  // .value: undefined keeps the picture, '' removes it
    var w = Z.field({ label: 'Picture', name: 'image', type: 'file', help: 'Shown on the course list and in the academy. A wide photo works best; it is cut to fit.' });
    var img = el('img', 'pic'), off = Z.button('btn ghost sm', 'Remove picture', function () { w.value = ''; w.input.value = ''; show(''); }), err = w.querySelector('.field-err');
    function show(src) { img.hidden = off.hidden = !src; if (src) img.src = src; }
    w.input.accept = 'image/*'; w.input.removeAttribute('name'); img.alt = 'Course picture'; w.insertBefore(img, w.input); w.insertBefore(off, w.input.nextSibling); show(now);
    w.input.addEventListener('change', function () {
      var f = w.input.files[0]; if (!f) return; err.textContent = '';
      w.busy = shrink(f).then(function (src) { w.value = src; show(src); }, function () { w.input.value = ''; err.textContent = 'This file could not be opened. Choose a JPG or PNG picture.'; });
    });
    return w;
  }

  function edit(c) {
    Z.drawer(c ? c.name : 'New course', '', function (b) {
      var own = !c || c.custom, pic = picture(c && c.image), d = c || { status: 'open', learn: [], audience: [], requirements: [] };
      var f = Z.form(b, 'Save', function (v) {
        var o = {}; Array.prototype.forEach.call(v, function (i) { if (i.name) o[i.name] = i.value; });
        Object.keys(state.choices).forEach(function (k) { if (o[k] === '…') o[k] = o[k + '_other']; delete o[k + '_other']; });
        o.needs_assignments = needs.input.checked; o.price = o.price.trim() === '' ? null : Number(o.price); if (c) o.slug = c.slug;
        return Promise.resolve(pic.busy).then(function () { if (pic.value !== undefined) o.image = pic.value; return Z.api(URL_, 'POST', o); });
      }, function () { Z.close(); Z.toast('Saved'); load(); });
      function add(o, to) { o.value = d[o.name]; var x = Z.field(o); (to || f).appendChild(x); }
      if (own) {
        add({ label: 'Course name', name: 'name', max: 60, help: c ? '' : 'The web address is made from this name and stays the same if you rename the course later.' });
        add({ label: 'Description', name: 'intro', type: 'textarea', max: 1500 });
        f.appendChild(pick('Level', 'level', d.level));
      } else f.appendChild(el('p', 'help', 'The name, description and level of this course are part of the website in four languages, so they are not edited here.'));
      f.appendChild(pic);
      var g = el('div', 'two'); f.appendChild(g);
      add({ label: 'Fee in RWF', name: 'price', type: 'number', help: 'Leave empty if it is not decided.' }, g); add({ label: 'Start date', name: 'start_date', type: 'date', help: 'Hidden from the website once it has passed.' }, g);
      g.appendChild(pick('Duration', 'duration', d.duration, 'Not decided yet')); g.appendChild(pick('Schedule', 'schedule', d.schedule, 'Not decided yet'));
      f.appendChild(pick('Format', 'format', d.format, 'Not decided yet'));
      if (d.status !== 'hidden') add({ label: 'Registration', name: 'status', type: 'select', options: [['open', 'Open: people can register'], ['closed', 'Closed: shown, but nobody can register']] });
      var needs = Z.checkbox('Students must finish their assignments to get a certificate', 'needs_assignments', !!d.needs_assignments); f.appendChild(needs);
      f.appendChild(el('p', 'help', 'You give assignments in the academy. If this is not ticked, the certificate does not wait for them.'));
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
        var sn = studentsOf(c); if (sn) end.appendChild(Z.button('btn ghost sm', 'See students (' + sn + ')', function () { Z.close(); go('regs', '', c.slug); }));
        end.appendChild(Z.button('btn ghost sm', off ? 'Restore' : 'Archive', function () { act('PATCH', { course: c.slug, archived: !off }, off ? 'Restored. People can register again' : 'Archived'); }));
        end.appendChild(Z.button('btn ghost sm del', 'Delete', function () {
          var n = state.registrations.filter(function (r) { return r.course_slug === c.slug; }).length;
          Z.ask('Delete ' + c.name + '?', 'It is removed from the website and from this list. This cannot be undone. ' + (n ? (n === 1 ? 'Its 1 student stays' : 'Its ' + n + ' students stay') + ' under Students, with the payments. ' : '') + (off ? '' : 'Archive it instead if you may need it later.'), 'Delete', function () { act('DELETE', { slug: c.slug }, 'Deleted'); });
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
      function send(body, said) { Z.api(URL_, 'PATCH', Object.assign({ registration: r.id }, body)).then(function (x) { if (!x.ok) return Z.toast(x.error); Z.toast(x.emailed === false ? 'Payment confirmed, but the email to ' + r.name + ' could not be sent. Please tell them yourself.' : said || 'Flutterwave says: ' + REG[x.registration.status]); load(); reg(x.registration); }); }
      var end = el('div', 'd-end');
      if (r.checkable && state.online) end.appendChild(Z.button('btn ghost sm', 'Check with Flutterwave', function () { send({ check: true }); }));
      if (r.amount && r.status !== 'paid' && r.status !== 'refunded') end.appendChild(Z.button('btn sm', 'Confirm payment', function () { Z.ask('Confirm this payment?', 'Do this only when ' + money(r.amount) + ' is in your account. ' + r.name + ' gets an email that the payment is confirmed, with a button to the academy if the course can be studied there.', 'Confirm payment', function () { send({ status: 'paid' }, 'Payment confirmed'); }); }));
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
