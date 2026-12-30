// Reports: requests, enrolments and income per month, and which pages bring in customers. The rules are in api/_lib/reports.py.
(function () {
  var $ = ZA.$, el = ZA.el, box = $('report'), pick = $('period'), data = null, chosen = '';
  var KEYS = ['requests', 'won', 'enrolments', 'paid', 'income'];
  var CHARTS = [['requests', 'Requests', 'won', 'won so far'], ['enrolments', 'Enrolments', 'paid', 'paid'], ['income', 'Income', '', '']];

  function number(n) { return n.toLocaleString('en-US'); }
  function show(key, n) { return key === 'income' ? data.currency + ' ' + number(n) : number(n); }
  function name(m, o) { return new Date(m + '-15T00:00:00Z').toLocaleDateString('en-GB', Object.assign({ timeZone: 'UTC' }, o || { month: 'long', year: 'numeric' })); }
  function sum(rows) { var t = {}; KEYS.forEach(function (k) { t[k] = rows.reduce(function (n, r) { return n + r[k]; }, 0); }); return t; }
  function inPeriod(r) { return !chosen || r.month === chosen; }

  function change(key, now) {
    var i = data.months.findIndex(function (m) { return m.month === chosen; });
    if (!chosen) return 'In the last 12 months';
    if (i < 1) return '';
    var before = data.months[i - 1], d = now - before[key], month = name(before.month, { month: 'long' });
    return d ? show(key, Math.abs(d)) + (d > 0 ? ' more' : ' less') + ' than in ' + month : 'Same as in ' + month;
  }

  function chart(c, totals) {
    var key = c[0], p = el('section', 'panel'), top = Math.max.apply(null, data.months.map(function (m) { return m[key]; }));
    p.appendChild(el('h2', null, c[1])); p.appendChild(el('p', 'num', show(key, totals[key])));
    p.appendChild(el('p', 'sub', [c[2] && totals[key] ? number(totals[c[2]]) + ' ' + c[3] : '', change(key, totals[key])].filter(Boolean).join(' · ')));
    var cols = el('div', 'cols' + (chosen ? ' picked' : '')); cols.setAttribute('role', 'group'); cols.setAttribute('aria-label', c[1] + ' per month');
    data.months.forEach(function (m) {
      var on = m.month === chosen, b = ZA.button(on ? 'on' : '', null, function () { select(on ? '' : m.month); $(b.id).focus(); }), bar = el('i');
      b.id = key + '-' + m.month; b.setAttribute('aria-pressed', on); b.setAttribute('aria-label', name(m.month) + ': ' + show(key, m[key]));
      bar.style.height = m[key] ? Math.max(3, m[key] / top * 100) + '%' : '0'; b.appendChild(bar);
      b.appendChild(el('small', null, name(m.month, { month: 'short' }).slice(0, 3))); b.appendChild(el('span', 'tip', name(m.month, { month: 'short', year: 'numeric' }) + ': ' + show(key, m[key])));
      cols.appendChild(b);
    });
    p.appendChild(cols); return p;
  }

  function table(title, note, heads, rows, empty) {
    var p = el('section', 'panel rep-table'); p.appendChild(el('h2', null, title)); p.appendChild(el('p', 'sub', note));
    if (!rows.length) { p.appendChild(el('p', 'sub', empty)); return p; }
    var t = el('table'), hr = el('tr'), th = el('thead'), tb = el('tbody'); t.setAttribute('aria-label', title);
    heads.forEach(function (h) { var x = el('th', null, h); x.scope = 'col'; hr.appendChild(x); }); th.appendChild(hr); t.appendChild(th);
    rows.forEach(function (r) {
      var tr = el('tr', r.on ? 'on' : ''), h = el('th'); h.scope = 'row'; h.appendChild(r.head); tr.appendChild(h);
      r.cells.forEach(function (c) { tr.appendChild(el('td', c[1] ? '' : 'zero', c[0])); }); tb.appendChild(tr);
    });
    t.appendChild(tb); p.appendChild(t); return p;
  }

  function pageLink(path) {
    if (!path) return document.createTextNode('Not known');
    var a = el('a', null, path === '/' ? 'Home page' : path); a.href = path; a.target = '_blank'; a.rel = 'noopener'; return a;
  }
  function pages() {
    var by = {}; data.pages.filter(inPeriod).forEach(function (r) { (by[r.page] = by[r.page] || []).push(r); });
    return Object.keys(by).map(function (p) { var t = sum(by[p]); t.page = p; t.customers = t.won + t.paid; return t; })
      .sort(function (a, b) { return b.customers - a.customers || b.income - a.income || (b.requests + b.enrolments) - (a.requests + a.enrolments) || (a.page < b.page ? -1 : 1); });
  }
  function cells(r, keys) { return keys.map(function (k) { return [show(k, r[k]), r[k]]; }); }

  function render() {
    pick.value = chosen; box.textContent = '';
    var totals = sum(data.months.filter(inPeriod)), row = el('div', 'rep-charts');
    CHARTS.forEach(function (c) { row.appendChild(chart(c, totals)); }); box.appendChild(row);
    box.appendChild(table('Pages that bring in customers', (chosen ? name(chosen) : 'Last 12 months') + '. Customers are requests you marked Won and students who paid. Requests sent from the contact, project or booking page count for the page people came from, when it is known.',
      ['Page', 'Requests', 'Enrolments', 'Customers', 'Income'],
      pages().map(function (r) { return { head: pageLink(r.page), cells: cells(r, ['requests', 'enrolments', 'customers', 'income']) }; }), 'No requests or enrolments in this period.'));
    box.appendChild(table('Month by month', 'Income is the course fees marked paid, in the month they were paid. Payments for projects and care plans are not recorded on the website, so they are not included.',
      ['Month', 'Requests', 'Won', 'Enrolments', 'Paid', 'Income'],
      data.months.slice().reverse().map(function (m) { return { on: m.month === chosen, head: document.createTextNode(name(m.month)), cells: cells(m, KEYS) }; })));
  }
  function select(m) { chosen = m; render(); }
  pick.addEventListener('change', function () { select(pick.value); });

  function load() {
    ZA.api('/api/admin/export?view=reports').then(function (r) {
      if (!r.ok) { box.textContent = ''; box.appendChild(el('p', 'sub', r.error)); box.appendChild(ZA.button('btn ghost sm', 'Try again', load)); return; }
      data = r; chosen = r.months[r.months.length - 1].month; pick.textContent = '';
      var all = el('option', null, 'Last 12 months'); all.value = ''; pick.appendChild(all);
      r.months.slice().reverse().forEach(function (m) { var o = el('option', null, name(m.month)); o.value = m.month; pick.appendChild(o); });
      render();
    });
  }
  load();
})();
