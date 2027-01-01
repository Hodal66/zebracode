// Visitors of the website and the academy. What counts as a visitor is in api/_lib/visits.py.
(function () {
  var $ = ZA.$, el = ZA.el, box = $('report'), data = null, days = '7', site = 'all', asked = 0;
  var DAYS = [['1', 'Today'], ['7', '7 days'], ['30', '30 days'], ['90', '90 days']], SITES = [['all', 'Both'], ['website', 'Website'], ['academy', 'Academy']];
  var NAMES = { website: 'Website', academy: 'Academy' }, HOME = { website: '', academy: 'https://academy.zebracode.app' };
  var DEVICES = { phone: 'Phone', computer: 'Computer', tablet: 'Tablet' }, LANGS = { en: 'English', fr: 'Français', sw: 'Kiswahili', rw: 'Kinyarwanda' };
  var ZONE = 'Africa/Kigali', regions = null; try { regions = new Intl.DisplayNames(['en'], { type: 'region' }); } catch (e) {}

  function number(n) { return n.toLocaleString('en-US'); }
  function many(n, one) { return number(n) + ' ' + one + (n === 1 ? '' : 's'); }
  function country(c) { if (!c) return 'Not known'; try { return regions ? regions.of(c) : c; } catch (e) { return c; } }
  function place(v) { return v.country ? (v.city ? v.city + ', ' : '') + country(v.country) : 'Place not known'; }
  function source(s) { return s || 'Direct or not known'; }
  function clock(at) { return new Date(at).toLocaleTimeString('en-GB', { timeZone: ZONE, hour: '2-digit', minute: '2-digit' }); }
  function when(at) {
    var d = { timeZone: ZONE, day: 'numeric', month: 'short' }, day = new Date(at).toLocaleDateString('en-GB', d);
    return (day === new Date().toLocaleDateString('en-GB', d) ? 'Today' : day) + ', ' + clock(at);
  }
  function label(name, long) {
    if (data.days === 1) return name + ':00';
    return new Date(name + 'T12:00:00Z').toLocaleDateString('en-GB', long ? { timeZone: 'UTC', weekday: 'long', day: 'numeric', month: 'long' } : { timeZone: 'UTC', day: 'numeric', month: 'short' });
  }
  function pageName(p) { return p === '/' ? 'Home page' : p; }
  function pageLink(where, path) { if (path.indexOf('…') > -1) return el('span', null, path); var a = el('a', null, pageName(path)); a.href = HOME[where] + path; a.target = '_blank'; a.rel = 'noopener'; return a; }

  function choices(id, list, now, go) {
    var w = $(id); w.textContent = '';
    list.forEach(function (c) { var b = ZA.button(c[0] === now() ? 'on' : '', c[1], function () { go(c[0]); marks(); load(); }); b.value = c[0]; w.appendChild(b); });
  }
  function marks() {
    [['days', days], ['site', site]].forEach(function (x) { Array.prototype.forEach.call($(x[0]).children, function (b) { b.classList.toggle('on', b.value === x[1]); b.setAttribute('aria-pressed', b.value === x[1]); }); });
  }

  function change(key) {
    var was = data.before; if (!was) return '';
    var d = data.totals[key] - was[key], than = data.days === 1 ? 'yesterday at this time' : 'the ' + data.days + ' days before';
    return d ? number(Math.abs(d)) + (d > 0 ? ' more' : ' fewer') + ' than ' + than : 'The same as ' + than;
  }
  function tile(name, n, sub) { var p = el('section', 'panel tile'); p.appendChild(el('h2', null, name)); p.appendChild(el('p', 'num', number(n))); p.appendChild(el('p', 'sub', sub)); return p; }

  function chart() {
    var p = el('section', 'panel vis-chart'), s = data.series, top = Math.max.apply(null, s.map(function (d) { return d.website + d.academy; }));
    p.appendChild(el('h2', null, data.days === 1 ? 'Visitors each hour today' : 'Visitors each day'));
    p.appendChild(el('p', 'sub', top ? 'Kigali time. The highest is ' + number(top) + '.' : 'Nobody was counted in this period yet.'));
    var cols = el('div', 'cols'); cols.setAttribute('role', 'group'); cols.setAttribute('aria-label', p.firstChild.textContent);
    var step = Math.ceil(s.length / (innerWidth < 600 ? 5 : 12));
    s.forEach(function (d, i) {
      var n = d.website + d.academy, c = el('span', 'col'), bar = el('i'), edge = i < s.length / 4 ? ' first' : i >= s.length * 3 / 4 ? ' last' : '';
      var says = label(d.name, true) + ': ' + many(n, 'visitor') + (data.site === 'all' && n ? ' (website ' + number(d.website) + ', academy ' + number(d.academy) + ')' : '') + ', ' + many(d.views, 'page') + ' opened';
      c.tabIndex = n ? 0 : -1; c.setAttribute('role', 'img'); c.setAttribute('aria-label', says);
      bar.style.height = n ? Math.max(3, n / top * 100) + '%' : '0'; c.appendChild(bar);
      if (i % step === 0) c.appendChild(el('small', null, label(d.name)));
      c.appendChild(el('span', 'tip' + edge, says)); cols.appendChild(c);
    });
    p.appendChild(cols); return p;
  }

  function list(title, rows, name, note) {
    var p = el('section', 'panel vis-list'), most = rows.length ? rows[0].visitors : 0; p.appendChild(el('h2', null, title)); if (note) p.appendChild(el('p', 'sub', note));
    if (!rows.length) { p.appendChild(el('p', 'sub', 'Nothing yet.')); return p; }
    var u = el('ul');
    rows.forEach(function (r) {
      var li = el('li'), line = el('div'), bar = el('i'), n = name(r); line.appendChild(typeof n === 'string' ? el('span', null, n) : n); line.appendChild(el('b', null, number(r.visitors)));
      bar.style.width = Math.max(1, r.visitors / most * 100) + '%'; li.appendChild(line); li.appendChild(bar); u.appendChild(li);
    });
    p.appendChild(u); return p;
  }
  function pages() {
    return list('Pages they opened', data.pages, function (r) {
      var s = el('span'); s.appendChild(pageLink(r.site, r.page)); if (data.site === 'all' && r.site === 'academy') s.appendChild(el('em', null, 'Academy')); return s;
    }, 'The number is visitors. A page counts once in all its languages.');
  }

  function open(v) {
    ZA.drawer(place(v), NAMES[v.site] + (v.student ? ', a signed-in student' : ''), function (b) {
      var d = el('dl', 'vis-facts');
      [['Came from', source(v.source)], ['Device', DEVICES[v.device] + ', ' + v.browser], ['First page', when(v.first)], ['Last page', when(v.last)], ['Pages opened', number(v.views)]].forEach(function (f) { d.appendChild(el('dt', null, f[0])); d.appendChild(el('dd', null, f[1])); });
      b.appendChild(d); b.appendChild(el('h3', null, v.views > v.pages.length ? 'The last ' + v.pages.length + ' pages, in order' : 'Pages, in order'));
      var o = el('ol', 'trail'); v.pages.forEach(function (p) { var li = el('li'); li.appendChild(el('time', null, clock(p.at))); li.appendChild(pageLink(v.site, p.page)); o.appendChild(li); }); b.appendChild(o);
    });
  }
  function recent() {
    var p = el('section', 'panel vis-recent'); p.appendChild(el('h2', null, 'Latest visitors'));
    p.appendChild(el('p', 'sub', 'Newest first. Open one to see every page they looked at. Names are not known: visitors are counted without cookies.'));
    if (!data.recent.length) { p.appendChild(el('p', 'sub', 'Nobody yet.')); return p; }
    var u = el('ul');
    data.recent.forEach(function (v) {
      var li = el('li'), b = ZA.button('visit', null, function () { open(v); }), w = el('span', 'vis-who');
      w.appendChild(el('b', null, place(v))); w.appendChild(el('span', null, DEVICES[v.device] + ', ' + v.browser + (v.student ? ', signed-in student' : '')));
      b.appendChild(w); b.appendChild(el('span', 'from', source(v.source))); b.appendChild(el('span', 'site', NAMES[v.site])); b.appendChild(el('span', 'n', many(v.views, 'page')));
      b.appendChild(el('span', v.live ? 'at live' : 'at', v.live ? 'Here now' : when(v.last))); li.appendChild(b); u.appendChild(li);
    });
    p.appendChild(u); return p;
  }

  function render() {
    box.textContent = '';
    if (!data.academy_counts && data.site !== 'website') box.appendChild(el('p', 'notice', 'The academy does not count its visitors yet. It starts once its own update is live.'));
    if (data.cut) box.appendChild(el('p', 'notice', 'There are too many visits to add up at once, so the oldest ones of this period are missing. Choose a shorter period.'));
    var t = el('div', 'rep-charts'); t.appendChild(tile('Visitors', data.totals.visitors, change('visitors'))); t.appendChild(tile('Pages opened', data.totals.views, change('views')));
    t.appendChild(tile('Here now', data.totals.live, 'Opened a page in the last 5 minutes')); box.appendChild(t);
    box.appendChild(chart());
    var g = el('div', 'vis-grid'); g.appendChild(pages());
    g.appendChild(list('Where they came from', data.sources, function (r) { return source(r.name); }, 'The website or app with the link they followed.'));
    g.appendChild(list('Countries', data.countries, function (r) { return country(r.name); }));
    g.appendChild(list('Devices', data.devices, function (r) { return DEVICES[r.name] || 'Not known'; }));
    g.appendChild(list('Browsers', data.browsers, function (r) { return r.name; }));
    if (data.site !== 'academy') g.appendChild(list('Languages of the website', data.langs, function (r) { return LANGS[r.name] || r.name; }));
    box.appendChild(g); box.appendChild(recent());
    box.appendChild(el('p', 'sub vis-note', 'A visitor is one browser on one day, so somebody who comes back tomorrow counts again, and somebody who uses both the website and the academy counts once on each. Your team, known robots, and people who chose Decline on the cookie banner are not counted. Visits are deleted after 90 days.'));
  }

  function load() {
    var mine = ++asked; $('refresh').disabled = true; box.setAttribute('aria-busy', 'true');
    ZA.api('/api/admin/export?view=visitors&days=' + days + '&site=' + site).then(function (r) {
      if (mine !== asked) return; $('refresh').disabled = false; box.removeAttribute('aria-busy');
      if (!r.ok) { box.textContent = ''; box.appendChild(el('p', 'sub', r.error)); box.appendChild(ZA.button('btn ghost sm', 'Try again', load)); return; }
      data = r; render();
    });
  }
  choices('days', DAYS, function () { return days; }, function (v) { days = v; }); choices('site', SITES, function () { return site; }, function (v) { site = v; }); marks();
  $('refresh').addEventListener('click', load); load();
})();
