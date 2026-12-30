(function () {
  var Z = window.ZA, el = Z.el, URL_ = '/api/admin/calcom', box = Z.$('cal'), state = null;

  function use(r) { if (!r.ok) { Z.toast(r.error); return; } state = r; render(); }
  function load() { return Z.api(URL_).then(function (r) { if (r.ok) use(r); else box.textContent = r.error; }); }

  function render() {
    box.textContent = '';
    if (!state.connected) {
      box.appendChild(el('p', 'sub', state.unreadable ? 'The saved key can no longer be read, because the site’s SESSION_SECRET changed. Connect Cal.com again.' : 'Not connected. Calls booked on your website already show in the dashboard calendar.'));
      box.appendChild(Z.button('btn', 'Connect Cal.com', connect)); return;
    }
    var bad = !!state.problem, l = el('div', 'online-line');
    l.appendChild(el('span', 'badge ' + (bad ? 's-failed' : 's-live'), bad ? 'Not working' : 'Connected'));
    l.appendChild(el('span', 'muted', (state.username ? 'cal.com/' + state.username + ', ' : '') + 'key ending in ' + state.key_end)); box.appendChild(l);
    if (bad) box.appendChild(el('p', 'sub', state.problem + '. If it keeps happening, create a new key in Cal.com and press Change key.'));
    else if (!state.event_types.length) box.appendChild(el('p', 'sub', 'There are no event types in this Cal.com account yet. Create one of 30 minutes there, then reload this page.'));
    else {
      var none = !state.event_types.some(function (t) { return t.id === state.event_type; });
      var f = Z.field({ label: 'Website calls go on Cal.com as', name: 'event_type', type: 'select', value: none ? '' : state.event_type,
        options: (none ? [['', 'Choose an event type']] : []).concat(state.event_types.map(function (t) { return [t.id, t.title + ' (' + t.minutes + ' min)']; })),
        help: none ? 'Until you choose one, calls booked on your website are not put on Cal.com.' : 'Use one of 30 minutes, the length of a free call. Cal.com may also send the customer its own emails, besides the ones from your website.' });
      f.input.addEventListener('change', function () {
        if (!f.input.value) return; f.input.disabled = true;
        Z.api(URL_, 'PATCH', { event_type: Number(f.input.value) }).then(function (r) { if (r.ok) { use(r); Z.toast('Saved'); } else { Z.toast(r.error); render(); } });
      });
      box.appendChild(f);
    }
    var foot = el('div', 'form-foot'); foot.appendChild(Z.button('btn ghost', 'Change key', connect));
    foot.appendChild(Z.button('btn ghost del', 'Disconnect', function () {
      Z.ask('Disconnect Cal.com?', 'The saved key is deleted. Bookings stay on Cal.com, but they no longer show here or take their time off your website.', 'Disconnect', function () { Z.api(URL_, 'DELETE', {}).then(use); });
    })); box.appendChild(foot);
  }

  function connect() {
    Z.drawer('Connect Cal.com', '', function (b) {
      var s = el('ol', 'steps'), li = el('li', null, 'Sign in to '), a = el('a', null, 'Cal.com'); a.href = 'https://app.cal.com/settings/developer/api-keys'; a.target = '_blank'; a.rel = 'noopener';
      li.appendChild(a); li.appendChild(document.createTextNode(' and open Settings, Developer, API keys.')); s.appendChild(li);
      s.appendChild(el('li', null, 'Create a key. Set its expiration date to 365 days: the default is 30 days, and the connection stops when the key expires.'));
      s.appendChild(el('li', null, 'Copy the key and paste it here.')); b.appendChild(s);
      var f = Z.form(b, 'Check and save', function (v) { return Z.api(URL_, 'POST', { key: v.key.value }); }, function (r) { use(r); Z.close(); Z.toast('Cal.com is connected'); });
      f.appendChild(Z.field({ label: 'API key', name: 'key', type: 'password', help: 'It starts with cal_. It is stored encrypted and never shown again.' })); f.finish();
    });
  }
  load();
})();
