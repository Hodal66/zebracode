/* Free call booking: month calendar + times from /api/calls, saved through /api/inquiries. All times are Kigali time. */
(function () {
  'use strict';
  var form = document.getElementById('callForm'), box = document.getElementById('cal'), T = window.zcT;
  if (!form || !box) return;
  var MONTHS = [T('January'), T('February'), T('March'), T('April'), T('May'), T('June'), T('July'), T('August'), T('September'), T('October'), T('November'), T('December')];
  var DAYS = [T('Monday'), T('Tuesday'), T('Wednesday'), T('Thursday'), T('Friday'), T('Saturday'), T('Sunday')];
  var SHORT = [T('Mon'), T('Tue'), T('Wed'), T('Thu'), T('Fri'), T('Sat'), T('Sun')];
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  var free = {}, months = [], shown = 0, day = '', time = '', busy = false;
  var status = form.querySelector('.status');

  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
  function button(cls, text, go) { var b = el('button', cls, text); b.type = 'button'; b.addEventListener('click', go); return b; }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function weekday(iso) { return (new Date(iso + 'T00:00:00Z').getUTCDay() + 6) % 7; } // 0 is Monday
  function dayName(iso) { var p = iso.split('-'); return DAYS[weekday(iso)] + ' ' + (+p[2]) + ' ' + MONTHS[p[1] - 1]; }
  function say(text, cls) { status.textContent = text; status.className = 'status' + (cls ? ' ' + cls : ''); }
  function setErr(name, text) {
    document.getElementById('callForm-' + name + '-e').textContent = text || '';
    var inp = form.elements[name]; if (!inp) return;
    if (text) inp.setAttribute('aria-invalid', 'true'); else inp.removeAttribute('aria-invalid');
  }
  // The same moment on the visitor's own clock, or '' when that is Kigali time too.
  function yourTime() {
    var d = new Date(day + 'T' + time + ':00+02:00');
    if (d.getTimezoneOffset() === -120) return '';
    var iso = d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
    return T('On your clock: {time}', { time: (iso === day ? '' : dayName(iso) + ', ') + pad(d.getHours()) + ':' + pad(d.getMinutes()) });
  }

  function render(focus) {
    box.textContent = '';
    if (!months.length) { box.appendChild(el('p', 'cal-msg', T('There are no free times right now. Please message us on WhatsApp or send an email.'))); return; }
    var ym = months[shown].split('-'), y = +ym[0], m = +ym[1];
    var h = el('div', 'cal-head'), prev = button('cal-nav', '‹', function () { shown--; render('prev'); }), next = button('cal-nav', '›', function () { shown++; render('next'); });
    prev.setAttribute('aria-label', T('Previous month')); next.setAttribute('aria-label', T('Next month'));
    prev.disabled = shown === 0; next.disabled = shown === months.length - 1;
    var title = el('strong', '', MONTHS[m - 1] + ' ' + y); title.setAttribute('aria-live', 'polite');
    h.appendChild(prev); h.appendChild(title); h.appendChild(next); box.appendChild(h);

    var grid = el('div', 'cal-grid'), n = new Date(Date.UTC(y, m, 0)).getUTCDate(), target = null;
    SHORT.forEach(function (s) { var c = el('span', '', s); c.setAttribute('aria-hidden', 'true'); grid.appendChild(c); });
    for (var i = weekday(months[shown] + '-01'); i > 0; i--) grid.appendChild(el('i'));
    for (var d = 1; d <= n; d++) (function (iso, d) {
      var b = button('cal-day' + (iso === day ? ' on' : ''), String(d), function () { day = iso; time = ''; setErr('call_at'); render('day'); });
      b.disabled = !free[iso]; b.setAttribute('aria-label', dayName(iso)); b.setAttribute('aria-pressed', iso === day ? 'true' : 'false');
      if (iso === day) target = b;
      grid.appendChild(b);
    })(months[shown] + '-' + pad(d), d);
    box.appendChild(grid);

    if (day) {
      var t = el('div', 'cal-times'), p = el('p'), slots = el('div', 'cal-slots');
      p.appendChild(el('b', '', dayName(day))); p.appendChild(document.createTextNode(' · ' + T('Times are in Kigali time'))); t.appendChild(p);
      slots.setAttribute('role', 'group'); slots.setAttribute('aria-label', dayName(day));
      free[day].forEach(function (s) {
        var b = button('cal-time' + (s === time ? ' on' : ''), s, function () { time = s; setErr('call_at'); render('time'); });
        b.setAttribute('aria-pressed', s === time ? 'true' : 'false'); if (s === time) target = focus === 'time' ? b : target;
        slots.appendChild(b);
      });
      t.appendChild(slots);
      if (time) { var own = yourTime(), pick = el('p', 'cal-pick', T('Your call: {day} at {time}', { day: dayName(day), time: time }) + (own ? ' · ' + own : '')); pick.setAttribute('role', 'status'); t.appendChild(pick); }
      box.appendChild(t);
    }
    if (focus === 'prev' || focus === 'next') { target = focus === 'prev' ? prev : next; if (target.disabled) target = focus === 'prev' ? next : prev; }
    if (focus && target) target.focus(); // the calendar is redrawn, so keep keyboard users where they were
  }

  function load() {
    return fetch('/api/calls').then(function (r) { return r.json(); }).then(function (j) {
      if (!j.ok) throw new Error();
      free = j.days; months = [];
      Object.keys(free).forEach(function (iso) { var ym = iso.slice(0, 7); if (months.indexOf(ym) < 0) months.push(ym); });
      if (!free[day]) { day = ''; time = ''; } else if (free[day].indexOf(time) < 0) time = '';
      shown = Math.max(0, months.indexOf(day.slice(0, 7)));
      render();
    }).catch(function () { box.textContent = ''; box.appendChild(el('p', 'cal-msg', T('We could not load the available times. Please message us on WhatsApp or send an email.'))); });
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault(); if (busy) return;
    var f = form.elements, name = f.name.value.trim(), email = f.email.value.trim(), phone = f.phone.value.trim();
    var errs = {
      call_at: day && time ? '' : T('Please choose a day and time.'),
      name: name ? '' : T('Please enter your full name.'),
      email: !email ? T('Please enter your email address.') : (EMAIL_RE.test(email) ? '' : T('Please enter a valid email address.')),
      phone: phone.replace(/\D/g, '').length >= 8 ? '' : T('Please enter a phone or WhatsApp number we can call.')
    };
    Object.keys(errs).forEach(function (k) { setErr(k, errs[k]); });
    var bad = Object.keys(errs).filter(function (k) { return errs[k]; })[0];
    if (bad) { say(T('Please fix the highlighted fields.'), 'bad'); (f[bad] || box.querySelector('.cal-time, .cal-day:not([disabled])') || f.name).focus(); return; }
    var btn = form.querySelector('button[type=submit]'), label = btn.textContent, when = { day: dayName(day), time: time, email: email };
    function done() { busy = false; btn.disabled = false; btn.textContent = label; }
    busy = true; btn.disabled = true; btn.textContent = T('Sending…'); say('');
    window.zcPostInquiry({ source: 'call', call_at: day + 'T' + time, name: name, email: email, phone: phone, message: f.message.value.trim(), page: '/book-a-call/', website: f.website.value }).then(function (r) {
      done();
      if (r.ok) {
        form.reset(); day = ''; time = ''; load();
        say(T('Your free call is booked for {day} at {time}, Kigali time. We will call you then.', when) + (r.data.ticket ? ' ' + T('Your ticket ID is {ticket}.', { ticket: '#' + r.data.ticket }) : ''), 'ok');
        return;
      }
      var got = r.data.errors;
      if (r.status === 422 && got) {
        Object.keys(got).forEach(function (k) { if (k in errs) setErr(k, T(got[k])); });
        if (got.call_at) { time = ''; load(); }
        say(T('Please fix the highlighted fields.'), 'bad'); return;
      }
      say(r.status === 429 ? T(r.data.error) : T('We could not book your call. Please try again, or message us on WhatsApp.'), 'bad');
    }).catch(function () { done(); say(T('We could not book your call. Please try again, or message us on WhatsApp.'), 'bad'); });
  });

  load();
})();
