/* Academy pages: fees, dates and added courses from the dashboard, plus registration and payment.
   The pages are complete without this data; if it cannot be loaded they keep their standard text. */
(function () {
  'use strict';
  var T = window.zcT, lang = document.documentElement.lang || 'en', base = lang === 'en' ? '' : '/' + lang;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  function money(n) { return 'RWF ' + String(n).replace(/\B(?=(\d{3})+$)/g, ','); }
  function day(iso) {
    var d = new Date(iso + 'T12:00:00');
    try { return d.toLocaleDateString(lang === 'en' ? 'en-GB' : lang, { day: 'numeric', month: 'long', year: 'numeric' }); } catch (e) { return iso; }
  }
  function upcoming(iso) { var t = new Date(); return iso && iso >= t.getFullYear() + '-' + ('0' + (t.getMonth() + 1)).slice(-2) + '-' + ('0' + t.getDate()).slice(-2); }
  function json(r) { return r.json().catch(function () { return {}; }).then(function (j) { return { status: r.status, data: j }; }); }

  // ---- fees and dates on cards, and cards for courses added in the dashboard
  function facts(c) {
    var out = [];
    if (c.price) out.push(money(c.price));
    if (upcoming(c.start_date)) out.push(T('Starts {date}', { date: day(c.start_date) }));
    if (c.status === 'closed') out.push(T('Registration closed'));
    return out.join(' · ');
  }
  function addFacts(card, c) {
    var text = facts(c); if (!text) return;
    var p = document.createElement('span'); p.className = 'course-facts'; p.textContent = text;
    card.insertBefore(p, $('.more', card));
  }
  function addPicture(card, c) {
    if (!c.image) return;
    var i = document.createElement('img'); i.className = 'course-pic'; i.alt = ''; i.width = 960; i.height = 540; i.loading = 'lazy'; i.src = c.image;
    card.insertBefore(i, card.firstChild); card.classList.add('has-pic');
  }
  function newCard(like, c) {
    var card = like.cloneNode(true), was = $('.course-pic', card); if (was) was.remove(); card.classList.remove('has-pic');
    card.setAttribute('data-course', c.slug); card.href = base + '/academy/courses/' + c.slug + '/'; card.classList.add('in');
    $('h3', card).textContent = c.name; $('p', card).textContent = c.short; $('.meta', card).textContent = T(c.level);
    return card;
  }

  var form = $('[data-course-form]'), pick = form && form.elements.course; // pick: the Academy page, where people choose the course in the form
  var q = new URLSearchParams(location.search);
  function chosen() { return pick ? pick.value : form.getAttribute('data-course-form'); }
  function asking() { return chosen() === 'help'; }
  function showCourse(c, ways, direct) {
    if (c.price) $('[data-cf=price]').textContent = money(c.price);
    if (upcoming(c.start_date)) $('[data-cf=start_date]').textContent = day(c.start_date);
    ['duration', 'schedule', 'format'].forEach(function (k) { if (c[k]) $('[data-cf=' + k + ']').textContent = T(c[k]); });
    if (c.status !== 'open') { closeForm(); return; }
    showPay(c, ways, direct);
  }
  function showPay(c, ways, direct) {
    if (c.price && ways.length) {
      var v = { amount: money(c.price) };
      $('[data-pay-label]', form).textContent = ways.length === 2 ? T('Pay {amount} now with MoMo or card', v) : ways[0] === 'momo' ? T('Pay {amount} now with MoMo', v) : T('Pay {amount} now by card', v);
      if (direct.length) {
        $('[data-later-label]', form).textContent = T('Pay directly: {ways}', { ways: direct.join(', ') });
        $('[data-later-note]', form).textContent = T('Register, then pay to our account and tell us. We confirm it when it arrives.');
      }
      $('[data-pay]', form).hidden = false;
    }
    label();
  }
  function choose(by, ways, direct) {
    var c = by[chosen()], shut = !!c && c.status !== 'open';
    $('[data-pay]', form).hidden = true;
    $('[data-course-note]', form).textContent = c ? facts(c) : '';
    $('button[type=submit]', form).disabled = shut;
    if (c && !shut) showPay(c, ways, direct); else label();
    if (shut) say(T('Registration for this course is closed right now.'), 'bad');
  }
  function closeForm() { $$('input,textarea,button', form).forEach(function (x) { x.disabled = true; }); say(T('Registration for this course is closed right now.'), 'bad'); }
  function online() { return !$('[data-pay]', form).hidden && form.elements.pay.value === 'online'; }
  function label() {
    $('button[type=submit]', form).textContent = asking() ? T('Send question') : online() ? T('Continue to payment') : T('Register');
    if (pick) $('label[for=cf-message] em', form).hidden = asking();
  }
  function say(text, cls) { var s = $('.status', form); s.textContent = text; s.className = 'status' + (cls ? ' ' + cls : ''); }

  fetch('/api/academy').then(json).then(function (r) {
    if (!r.data.ok) return;
    var by = {}; r.data.courses.forEach(function (c) { by[c.slug] = c; });
    $$('.svc-card[data-course]').forEach(function (card) {
      var slug = card.getAttribute('data-course');
      if (by[slug]) { addFacts(card, by[slug]); addPicture(card, by[slug]); } else if (r.data.hidden.indexOf(slug) > -1) card.hidden = true;
    });
    var grid = $('[data-courses]');
    r.data.courses.forEach(function (c) {
      if (!c.custom) return;
      if (grid) { var card = newCard($('.svc-card', grid), c); $$('.course-facts', card).forEach(function (x) { x.remove(); }); card.hidden = false; addFacts(card, c); addPicture(card, c); grid.appendChild(card); }
      if (pick) { var o = document.createElement('option'); o.value = c.slug; o.textContent = c.name; pick.insertBefore(o, pick.lastElementChild); }
    });
    if (pick) {
      $$('option', pick).forEach(function (o) { if (r.data.hidden.indexOf(o.value) > -1) o.remove(); });
      var pay = function () { choose(by, r.data.pay, r.data.direct); };
      pick.addEventListener('change', pay); wanted(); pay();
    } else if (form) { var c = by[form.getAttribute('data-course-form')]; if (c) showCourse(c, r.data.pay, r.data.direct); else if (r.data.hidden.indexOf(form.getAttribute('data-course-form')) > -1 && !q.get('tx_ref')) location.replace(base + '/academy/courses/'); else closeForm(); }
  }).catch(function () {});

  if (!form) return;
  $$('input[name=pay]', form).forEach(function (r) { r.addEventListener('change', label); });
  function wanted() { // ?course= in the address chooses one
    if (!q.get('course') || pick.value) return;
    pick.value = q.get('course'); if (pick.selectedIndex < 0) pick.value = '';
  }
  if (pick) { wanted(); label(); pick.addEventListener('change', function () { ['course', 'message'].forEach(function (k) { setErr(k, ''); }); say(''); label(); }); }

  // ---- someone who already paid: the page leads to the academy instead of asking them to register again.
  // Known from this browser, which remembers the payment reference of each course, or from the academy when they are signed in there.
  var ACADEMY = 'https://academy.zebracode.app', KEPT = 'zc_courses', here = pick ? '' : form.getAttribute('data-course-form');
  function kept() { try { return JSON.parse(localStorage.getItem(KEPT)) || {}; } catch (e) { return {}; } }
  function keep(ref) { // no reference: forget this course
    if (!here) return;
    var k = kept(); if (ref) k[here] = ref; else delete k[here];
    try { localStorage.setItem(KEPT, JSON.stringify(k)); } catch (e) {}
  }
  function paid(url) { // url is empty for a course in person
    if (!here) return;
    var text = T('Continue to the academy'), old = $('.owned'), box = el('div', 'owned'), title = $('#register h2'), lead = title && title.nextElementSibling;
    if (old) { if (!url) return; old.remove(); }
    $$('#main a[href="#register"], #main a[data-owned]').forEach(function (a) {
      if (url) { a.href = url; a.textContent = text; a.setAttribute('data-owned', ''); } else a.hidden = true;
    });
    if (title) title.textContent = T('You are already registered');
    if (lead && lead.tagName === 'P') lead.textContent = T('Your payment for this course is confirmed.');
    if (url) { var go = el('a', 'btn btn-solid', text); go.href = url; box.appendChild(go); } else box.appendChild(el('p', '', T('We will write to you with the practical details before the course starts.')));
    form.hidden = true; form.parentNode.insertBefore(box, form);
  }
  if (here) {
    var was = kept()[here];
    if (was && !q.get('tx_ref')) fetch('/api/academy?do=payment&ref=' + encodeURIComponent(was)).then(json).then(function (r) {
      if (r.data.status === 'paid') paid(r.data.start);
      else if (r.status === 404 || r.data.status === 'refunded' || r.data.status === 'cancelled') keep('');
    }).catch(function () {});
    if (location.hostname === 'zebracode.app' || location.hostname === 'www.zebracode.app') fetch(ACADEMY + '/mine', { credentials: 'include' }).then(json).then(function (r) {
      var path = r.data.courses && r.data.courses[here]; if (path) paid(ACADEMY + path);
    }).catch(function () {});
  }

  // ---- where a payment stands. ?tx_ref= is in the address after Flutterwave, and in the "how to pay" email.
  // Our server is asked what really happened; the rest of the address is never trusted.
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text) n.textContent = text; return n; }
  function showPayment(ref, cancelled) {
    var old = $('.pay-result'); if (old) old.remove();
    var box = el('section', 'pay-result'), wrap = el('div', 'wrap'), head = el('p', 'pay-head', T('Checking your payment…')), tries = 0;
    head.setAttribute('role', 'status'); head.tabIndex = -1; box.setAttribute('aria-label', T('Payment'));
    wrap.appendChild(head); box.appendChild(wrap); $('#main').insertBefore(box, $('#main').firstChild);
    function draw(text, cls, d) {
      head.textContent = text; box.className = 'pay-result ' + cls;
      var was = $('.pay-direct', box); if (was) was.remove();
      was = $('.pay-start', box); if (was) was.remove();
      if (d && d.start) { var go = el('a', 'btn btn-solid pay-start', T('Continue to the academy')); go.href = d.start; wrap.appendChild(go); }
      if (d && d.direct && d.direct.length) wrap.appendChild(directBox(ref, d, draw));
    }
    var trouble = T('We could not check this payment. If you paid, contact us and we will confirm it.');
    function check() {
      return fetch('/api/academy?do=payment&ref=' + encodeURIComponent(ref)).then(json).then(function (r) {
        var d = r.data; if (!d.ok) return draw(trouble, 'wait');
        keep(d.status === 'refunded' || d.status === 'cancelled' ? '' : ref); if (d.status === 'paid') paid(d.start);
        if (d.status === 'pending' && !cancelled && ++tries < 10) { setTimeout(check, 6000); return; }
        stateOf(d, cancelled, draw);
      }).catch(function () { draw(trouble, 'wait'); });
    }
    return check().then(function () { head.focus({ preventScroll: true }); window.scrollTo(0, 0); });
  }
  function stateOf(d, cancelled, draw) {
    var v = { amount: d.amount ? money(d.amount) : '', ticket: '#' + d.ticket };
    if (d.status === 'paid') return draw(T('Payment received: {amount}. Your place is confirmed. Your ticket ID is {ticket}.', v), 'ok', d);
    if (d.status === 'reported') return draw(T('Thank you. We will check your payment of {amount} and email you when it is confirmed. Your ticket ID is {ticket}.', v), 'ok');
    if (d.status === 'review') return draw(T('We received a payment that needs a check by our team. We will contact you. Your ticket ID is {ticket}.', v), 'wait');
    if (d.status === 'refunded' || d.status === 'cancelled') return draw(T('This registration is closed. Contact us if you have a question. Your ticket ID is {ticket}.', v), 'wait');
    if (d.status === 'unpaid') return draw(T('You are registered. Your ticket ID is {ticket}.', v) + (d.amount && !d.direct.length ? ' ' + T('We will contact you about payment.') : ''), 'ok', d);
    if (d.status === 'pending' && !cancelled) return draw(T('Your payment is not confirmed yet. We will email you when it arrives. Your ticket ID is {ticket}.', v), 'wait');
    draw(T('The payment was not completed, but you are registered. Your ticket ID is {ticket}.', v) + (d.direct.length ? '' : ' ' + T('We will contact you about payment.')), 'wait', d);
  }
  function directBox(ref, d, draw) {
    var box = el('div', 'pay-direct');
    box.appendChild(el('h2', '', T('Pay {amount} directly', { amount: money(d.amount) })));
    box.appendChild(el('p', '', T('Use {ticket} as the reason for the payment, then tell us below that you paid.', { ticket: '#' + d.ticket })));
    var list = el('div', 'pay-ways');
    d.direct.forEach(function (m) {
      var w = el('div', 'pay-way'); w.appendChild(el('h3', '', m.name));
      var dl = el('dl', 'dl');
      if (m.account_name) { dl.appendChild(el('dt', '', T('Name'))); dl.appendChild(el('dd', '', m.account_name)); }
      if (m.account_number) {
        dl.appendChild(el('dt', '', T('Number'))); var dd = el('dd'), num = el('b', '', m.account_number), cp = el('button', 'linklike', T('Copy')); cp.type = 'button';
        cp.addEventListener('click', function () { if (navigator.clipboard) navigator.clipboard.writeText(m.account_number).then(function () { cp.textContent = T('Copied'); }).catch(function () {}); });
        dd.appendChild(num); dd.appendChild(document.createTextNode(' ')); dd.appendChild(cp); dl.appendChild(dd);
      }
      w.appendChild(dl); if (m.instructions) w.appendChild(el('p', 'pay-note', m.instructions)); list.appendChild(w);
    });
    box.appendChild(list);
    var f = el('form', 'pay-report'); f.noValidate = true;
    var a = el('div', 'field'), al = el('label', '', T('How did you pay?')), sel = el('select'); al.htmlFor = sel.id = 'pr-method';
    d.direct.forEach(function (m) { var o = el('option', '', m.name); o.value = m.id; sel.appendChild(o); }); a.appendChild(al); a.appendChild(sel);
    var b = el('div', 'field'), bl = el('label', '', T('Transaction ID or name on the paying account')), inp = el('input'); bl.htmlFor = inp.id = 'pr-proof'; inp.maxLength = 120; inp.type = 'text'; b.appendChild(bl); b.appendChild(inp);
    var btn = el('button', 'btn btn-solid', T('I have paid')), err = el('p', 'err'); btn.type = 'submit'; err.setAttribute('role', 'alert'); err.id = 'pr-err'; inp.setAttribute('aria-describedby', err.id);
    [a, b, btn, err].forEach(function (x) { f.appendChild(x); });
    f.addEventListener('submit', function (e) {
      e.preventDefault(); if (btn.disabled) return; err.textContent = '';
      if (!inp.value.trim()) { err.textContent = T('Please enter the transaction ID or the name on the paying account.'); inp.focus(); return; }
      btn.disabled = true;
      fetch('/api/academy?do=report', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ref: ref, method: parseInt(sel.value, 10), proof: inp.value.trim() }) })
        .then(json).then(function (r) { btn.disabled = false; if (r.data.ok) { stateOf(r.data, false, draw); window.scrollTo(0, 0); } else err.textContent = T(r.data.error || 'We could not save your request right now.'); })
        .catch(function () { btn.disabled = false; err.textContent = T('We could not save your request right now.'); });
    });
    box.appendChild(f); return box;
  }
  if (q.get('tx_ref')) showPayment(q.get('tx_ref'), q.get('status') === 'cancelled');

  // ---- registration
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/, busy = false;
  function setErr(name, text) {
    var inp = form.elements[name], e = $('#' + inp.id + '-e'); if (!e) return;
    e.textContent = text || ''; if (text) inp.setAttribute('aria-invalid', 'true'); else inp.removeAttribute('aria-invalid');
  }
  form.addEventListener('submit', function (e) {
    e.preventDefault(); if (busy) return;
    var f = form.elements, name = f.name.value.trim(), email = f.email.value.trim(), btn = $('button[type=submit]', form);
    var nE = name ? '' : T('Please enter your full name.');
    var eE = !email ? T('Please enter your email address.') : (EMAIL_RE.test(email) ? '' : T('Please enter a valid email address.'));
    var help = asking(), cE = chosen() ? '' : T('Please choose a course.'), mE = help && f.message.value.trim().length < 10 ? T('Please add a few details (at least 10 characters).') : '';
    if (pick) setErr('course', cE);
    setErr('name', nE); setErr('email', eE); setErr('message', mE);
    if (cE || nE || eE || mE) { say(T('Please fix the highlighted fields.'), 'bad'); (cE ? pick : nE ? f.name : eE ? f.email : f.message).focus(); return; }
    busy = true; btn.disabled = true; btn.textContent = T('Sending…'); say('');
    function done(text, cls) { busy = false; btn.disabled = false; label(); say(text, cls); }
    fetch(help ? '/api/inquiries' : '/api/academy', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(help ? {
      source: 'academy', name: name, email: email, phone: f.phone.value.trim(), message: f.message.value.trim(), service: '', page: location.pathname, website: f.website.value } : {
      course: chosen(), name: name, email: email, phone: f.phone.value.trim(), message: f.message.value.trim(),
      pay: online() ? 'online' : 'later', lang: lang, website: f.website.value }) }).then(json).then(function (r) {
      var d = r.data;
      if (d.ok) {
        if (d.pay_url) { say(T('Taking you to the payment page…'), 'ok'); location.assign(d.pay_url); return; }
        form.reset(); if (pick) pick.dispatchEvent(new Event('change'));
        if (help) { done(T('Thank you, {name}. We received your request and will reply to {email} within one business day.', { name: name.split(' ')[0], email: email }) + (d.ticket ? ' ' + T('Your ticket ID is {ticket}.', { ticket: '#' + d.ticket }) : ''), 'ok'); return; }
        if (d.ref) { // pay directly: show the accounts, and keep them after a reload
          try { history.replaceState(null, '', location.pathname + '?tx_ref=' + d.ref); } catch (x) {}
          done(''); showPayment(d.ref, true); return;
        }
        done((d.pay_failed ? T('You are registered, but online payment is not working right now. We will contact you about payment.')
          : T('Thank you, {name}. You are registered and we will write to {email}.', { name: name.split(' ')[0], email: email })) +
          (d.ticket ? ' ' + T('Your ticket ID is {ticket}.', { ticket: '#' + d.ticket }) : ''), d.pay_failed ? 'bad' : 'ok');
        return;
      }
      if (r.status === 422 && d.errors) Object.keys(d.errors).forEach(function (k) { if (f[k]) setErr(k, T(d.errors[k])); });
      if (r.status === 422) return done(T('Please fix the highlighted fields.'), 'bad');
      if (r.status === 409 || r.status === 429) return done(T(d.error), 'bad');
      fail();
    }).catch(fail);
    function fail() { done(T('We could not register you online. Please email {email} or message us on WhatsApp.', { email: 'info@zebracode.app' }), 'bad'); }
  });
  // Browsers restore the page as it was left when someone comes back from the payment page.
  window.addEventListener('pageshow', function (e) { if (e.persisted) { busy = false; $('button[type=submit]', form).disabled = false; label(); say(''); } });
})();
