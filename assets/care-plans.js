/* Care plans page: shows the plans published in the dashboard (/api/plans). If there are none, or the
   request fails, the "ask us for a plan" box that is already in the page stays. */
(function () {
  'use strict';
  var T = window.zcT || function (s) { return s; }; // draft texts have translations; text typed in the dashboard shows as typed
  var box = document.getElementById('carePlans'), form = document.getElementById('careForm');
  if (!box) return;
  var SERVICE = 'Website care plan';

  function h(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
  function money(n, currency) {
    var s = String(n).replace(/\B(?=(\d{3})+$)/g, document.documentElement.lang === 'fr' ? '\u202f' : ',');
    return currency === 'USD' ? '$' + s : 'RWF ' + s;
  }
  function tick(text) {
    var li = h('li'), ic = box.querySelector('template').content.firstElementChild.cloneNode(true);
    li.appendChild(ic); li.appendChild(h('span', '', T(text))); return li;
  }
  function choose(name) {
    var s = form.elements.service, value = SERVICE + ': ' + name;
    for (var i = 0; i < s.options.length; i++) if (s.options[i].value === value) s.selectedIndex = i;
  }
  function render(data) {
    var grid = h('div', 'plan-grid care-grid'); grid.setAttribute('data-n', data.plans.length);
    data.plans.forEach(function (p) {
      var c = h('div', 'plan' + (p.popular ? ' hi' : ''));
      c.appendChild(h('h3', '', T(p.name)));
      if (p.price) { c.appendChild(h('div', 'price', money(p.price, data.currency))); c.appendChild(h('p', 'per', T('per month'))); }
      else c.appendChild(h('div', 'price ask', T('Price on request')));
      if (p.summary) c.appendChild(h('p', 'plan-sum', T(p.summary)));
      var ul = h('ul', 'ticks'); p.items.forEach(function (i) { ul.appendChild(tick(i)); }); c.appendChild(ul);
      var a = h('a', 'btn ' + (p.popular ? 'btn-solid' : 'btn-ghost'), T('Choose {plan}', { plan: T(p.name) })); a.href = '#request';
      a.addEventListener('click', function () { choose(p.name); }); c.appendChild(a);
      grid.appendChild(c);
      var o = h('option', '', T(SERVICE) + ': ' + T(p.name)); o.value = SERVICE + ': ' + p.name; form.elements.service.appendChild(o);
    });
    box.querySelector('.quote-empty').hidden = true; box.appendChild(grid);
  }
  fetch('/api/plans').then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) { if (d && d.ok && d.plans.length) render(d); })
    .catch(function () {})
    .then(function () { box.removeAttribute('data-loading'); });
})();
