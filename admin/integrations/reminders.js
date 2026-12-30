(function () {
  var Z = window.ZA, el = Z.el, URL_ = '/api/admin/inquiries?do=reminders', box = Z.$('rem');
  var KINDS = [
    ['calls', 'Booked calls', 'The customer gets an email the day before, and again about an hour before. The assigned team member gets one about an hour before too.'],
    ['courses', 'Course start', 'Every registered student gets one email in the last 3 days before the start date. Set the date under Courses.'],
    ['tickets', 'Requests nobody has answered', 'Every working morning, each team member gets one list of their requests still marked New after a day. Changing the status takes a request off the list.']
  ];

  function render(s) {
    box.textContent = '';
    if (!s.ready) box.appendChild(el('p', 'notice', 'Emails are not set up here, so no reminders go out.'));
    KINDS.forEach(function (k) {
      var row = el('div', 'rem-row'), c = Z.checkbox(k[1], k[0], s.on[k[0]]);
      c.input.addEventListener('change', function () {
        var body = {}; body[k[0]] = c.input.checked; c.input.disabled = true;
        Z.api(URL_, 'PATCH', body).then(function (r) {
          c.input.disabled = false;
          if (!r.ok) { c.input.checked = !c.input.checked; Z.toast(r.error); return; }
          Z.toast(k[1] + (c.input.checked ? ': reminders are on' : ': reminders are off'));
        });
      });
      row.appendChild(c); row.appendChild(el('p', 'help', k[2]));
      row.appendChild(el('p', 'help', 'Sent in the last 30 days: ' + s.sent[k[0]])); box.appendChild(row);
    });
    box.appendChild(el('p', 'help rem-last', s.checked ? 'Last checked ' + new Date(s.checked).toLocaleString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Africa/Kigali' }) + ' (Kigali time). It checks every half hour from 07:00 to 18:00.' : 'Not checked yet. It checks every half hour from 07:00 to 18:00, Kigali time.'));
  }
  Z.api(URL_).then(function (r) { if (r.ok) render(r); else box.textContent = r.error; });
})();
