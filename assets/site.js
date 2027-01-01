/* ZEBRACODE site behaviour: small, dependency-free. */
(function () {
  'use strict';

  // ---- a missing /fr/, /sw/ or /rw/ address gets the 404 page in that language
  var nfLang = location.pathname.match(/^\/(fr|sw|rw)\//);
  if (nfLang && document.querySelector('.notfound') && document.documentElement.lang === 'en') {
    fetch('/' + nfLang[1] + '/404.html').then(function (r) { return r.ok ? r.text() : Promise.reject(); }).then(function (h) {
      var d = new DOMParser().parseFromString(h, 'text/html');
      document.documentElement.lang = nfLang[1]; document.title = d.title; document.body.innerHTML = d.body.innerHTML;
      var dict = document.createElement('script'); dict.src = '/assets/i18n/' + nfLang[1] + '.js';
      dict.onload = function () { var again = document.createElement('script'); again.src = '/assets/site.js'; document.body.appendChild(again); };
      document.head.appendChild(dict);
    }).catch(function () {});
    return;
  }
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  // ---- header state + scroll progress (one rAF-throttled handler)
  var header = $('#siteHeader'), bar = $('#scrollBar'), ticking = false;
  function onScroll() {
    header.classList.toggle('scrolled', window.scrollY > 30);
    var max = document.documentElement.scrollHeight - window.innerHeight;
    bar.style.transform = 'scaleX(' + (max > 0 ? Math.min(window.scrollY / max, 1) : 0) + ')';
    ticking = false;
  }
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();

  // ---- mobile menu (focus trap, Escape, scroll lock, inert when closed)
  var mm = $('#mobileMenu'), openBtn = $('#menuBtn'), closeBtn = $('#menuClose');
  function focusables() { return $$('a[href],button,summary', mm); }
  function openMenu() {
    mm.classList.add('open'); mm.removeAttribute('inert'); mm.setAttribute('aria-hidden', 'false');
    openBtn.setAttribute('aria-expanded', 'true'); document.body.style.overflow = 'hidden';
    setTimeout(function () { var f = focusables(); if (f[0]) f[0].focus(); }, 60);
  }
  function closeMenu() {
    if (!mm.classList.contains('open')) return;
    mm.classList.remove('open'); mm.setAttribute('inert', ''); mm.setAttribute('aria-hidden', 'true');
    openBtn.setAttribute('aria-expanded', 'false'); document.body.style.overflow = ''; openBtn.focus();
  }
  if (openBtn) { openBtn.addEventListener('click', openMenu); closeBtn.addEventListener('click', closeMenu); }
  $$('.mm-links a', mm).forEach(function (a) { a.addEventListener('click', function () { mm.classList.remove('open'); mm.setAttribute('inert', ''); document.body.style.overflow = ''; }); });
  document.addEventListener('keydown', function (e) {
    if (!mm || !mm.classList.contains('open')) return;
    if (e.key === 'Escape') return closeMenu();
    if (e.key === 'Tab') {
      var f = focusables(), first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });
  window.addEventListener('resize', function () { if (window.innerWidth > 1300 && mm.classList.contains('open')) closeMenu(); });

  // ---- reveal on scroll
  var items = $$('[data-reveal]');
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { threshold: 0.08, rootMargin: '0px 0px -4% 0px' });
    items.forEach(function (el, i) { el.style.transitionDelay = (i % 4) * 60 + 'ms'; io.observe(el); });
  } else { items.forEach(function (el) { el.classList.add('in'); }); }

  // ---- count-up (final numbers are already in the HTML)
  var counters = $$('[data-count]');
  if (counters.length && 'IntersectionObserver' in window && !reduce) {
    var co = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        var el = e.target, end = parseFloat(el.getAttribute('data-count')), t0 = null; co.unobserve(el);
        (function tick(ts) { if (t0 === null) t0 = ts; var k = Math.min((ts - t0) / 1200, 1); el.textContent = Math.round(end * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(tick); })(performance.now());
      });
    }, { threshold: 0.6 });
    counters.forEach(function (el) { co.observe(el); });
  }

  // ---- portfolio filter
  var chips = $$('[data-filter]');
  if (chips.length) {
    var cards = $$('#projGrid .proj-card'), empty = $('#emptyMsg');
    chips.forEach(function (c) {
      c.addEventListener('click', function () {
        var f = c.getAttribute('data-filter'), shown = 0;
        chips.forEach(function (x) { var on = x === c; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); });
        cards.forEach(function (card) { var m = f === 'all' || card.getAttribute('data-cats').split(' ').indexOf(f) > -1; card.hidden = !m; if (m) { shown++; card.classList.add('in'); } });
        empty.hidden = shown > 0;
      });
    });
  }

  // ---- pricing billing toggle
  var bills = $$('[data-billing]');
  bills.forEach(function (b) {
    b.addEventListener('click', function () {
      var annual = b.getAttribute('data-billing') === 'annual';
      bills.forEach(function (x) { var on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); });
      $$('.pm').forEach(function (e) { e.hidden = annual; }); $$('.pa').forEach(function (e) { e.hidden = !annual; });
    });
  });

  // ---- language switcher: close on outside click or Escape
  document.addEventListener('click', function (e) { $$('.lang-switch[open]').forEach(function (d) { if (!d.contains(e.target)) d.removeAttribute('open'); }); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') $$('.lang-switch[open]').forEach(function (d) { d.removeAttribute('open'); }); });

  // ---- inquiry forms -> /api/inquiries (never claims success unless the server confirms)
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  // UI text for non-English pages comes from /assets/i18n/<lang>.js (window.ZC_I18N); English is the fallback.
  var T = window.zcT = function (s, vars) { var d = window.ZC_I18N, out = (d && d[s]) || s; if (vars) Object.keys(vars).forEach(function (k) { out = out.split('{' + k + '}').join(vars[k]); }); return out; };
  var CONTACT = { email: 'info@zebracode.app' };

  // ---- the banner back to the academy, for people who came from there
  var crossing = document.createElement('script'); crossing.src = '/assets/crossing.js'; document.head.appendChild(crossing);

  // ---- analytics (Microsoft Clarity, and Google Analytics through Tag Manager): loaded only after the visitor clicks Accept
  (function () {
    // -2: the first banner named only Clarity, so an old Accept is asked again. An old Decline still counts.
    var KEY = 'zc-analytics-consent-2', OLD = 'zc-analytics-consent', choice = null, lang = document.documentElement.lang || 'en';
    try { choice = localStorage.getItem(KEY) || (localStorage.getItem(OLD) === 'no' ? 'no' : null); } catch (e) {}
    function save(v) { try { localStorage.removeItem(OLD); if (v) localStorage.setItem(KEY, v); else localStorage.removeItem(KEY); } catch (e) {} }
    function load() {
      if (window.clarity) return;
      window.clarity = function () { (window.clarity.q = window.clarity.q || []).push(arguments); };
      var s = document.createElement('script'); s.async = true; s.src = 'https://www.clarity.ms/tag/zrof81wuks?ref=bwt';
      document.head.appendChild(s);
      window.clarity('consent');
      // Google Tag Manager (GTM-5QLBZZ59), also only after Accept
      window.dataLayer = window.dataLayer || [];
      window.gtag = function () { window.dataLayer.push(arguments); };
      window.gtag('js', new Date());
      window.dataLayer.push({ 'gtm.start': new Date().getTime(), event: 'gtm.js' });
      var g = document.createElement('script'); g.async = true; g.src = 'https://www.googletagmanager.com/gtm.js?id=GTM-5QLBZZ59';
      document.head.appendChild(g);
    }
    document.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('[data-consent-reset]')) { save(null); location.reload(); }
    });
    if (choice === 'yes') { load(); return; }
    if (choice === 'no') return;
    var privacy = (lang === 'en' ? '' : '/' + lang) + '/privacy/';
    var b = document.createElement('div');
    b.className = 'consent'; b.setAttribute('role', 'region'); b.setAttribute('aria-label', T('Cookie choice'));
    b.innerHTML = '<p>' + T('We use Google Analytics (through Google Tag Manager) and Microsoft Clarity to see how visitors use this site so we can improve it. They set cookies and record visits. Clarity hides text you type. Google may receive contact details you enter, as a hashed code.') +
      ' <a href="' + privacy + '">' + T('Privacy Policy') + '</a></p><div class="consent-btns">' +
      '<button type="button" class="btn btn-solid btn-sm" data-c="yes">' + T('Accept') + '</button>' +
      '<button type="button" class="btn btn-ghost btn-sm" data-c="no">' + T('Decline') + '</button></div>';
    b.addEventListener('click', function (e) {
      var c = e.target.closest && e.target.closest('[data-c]'); if (!c) return;
      save(c.getAttribute('data-c')); if (c.getAttribute('data-c') === 'yes') load();
      b.remove(); document.body.classList.remove('has-consent');
    });
    document.body.appendChild(b); document.body.classList.add('has-consent');
  })();
  // ---- our own count of visits (api/_lib/visits.py): no cookie, nothing stored here, and not after Decline
  (function () {
    var no = null, source = '';
    try { no = localStorage.getItem('zc-analytics-consent-2') || localStorage.getItem('zc-analytics-consent'); } catch (e) {}
    if (no === 'no' || navigator.globalPrivacyControl || navigator.webdriver || $('.notfound')) return;
    try { var ref = new URL(document.referrer); if (ref.origin !== location.origin) source = ref.hostname; } catch (e) {}
    source = new URLSearchParams(location.search).get('utm_source') || source;
    fetch('/api/visits', { method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path: location.pathname, lang: document.documentElement.lang, source: source }) }).catch(function () {});
  })();

  // ---- floating "Book a free call" button, above the WhatsApp one, on every page except the booking page
  (function () {
    var wa = $('.wa-float'), lang = document.documentElement.lang || 'en';
    if (!wa || /\/book-a-call\/$/.test(location.pathname)) return;
    var a = document.createElement('a');
    a.className = 'call-float'; a.href = (lang === 'en' ? '' : '/' + lang) + '/book-a-call/';
    a.innerHTML = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>';
    a.appendChild(document.createTextNode({ fr: 'Réserver un appel gratuit', sw: 'Weka miadi ya simu ya bure', rw: 'Saba guhamagarwa ku buntu' }[lang] || 'Book a free call'));
    wa.parentNode.insertBefore(a, wa); wa.parentNode.setAttribute('aria-label', 'ZEBRACODE');
  })();
  function postInquiry(payload) {
    // The page of ours that led here, from the browser itself: no cookie, and never another website's address.
    try { var ref = new URL(document.referrer); if (ref.origin === location.origin) payload.came_from = ref.pathname; } catch (e) {}
    return fetch('/api/inquiries', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok && j.ok === true, status: r.status, data: j }; }); });
  }
  window.zcPostInquiry = postInquiry;
  var params = new URLSearchParams(location.search);

  // ---- newsletter signup (footer)
  $$('form[data-newsletter]').forEach(function (form) {
    var inp = form.elements.email, btn = $('button', form), status = $('.status', form), busy = false;
    function say(text, cls) {
      status.textContent = text; status.className = 'status' + (cls ? ' ' + cls : '');
      if (cls === 'field') { status.className = 'status bad'; inp.setAttribute('aria-invalid', 'true'); inp.focus(); } else inp.removeAttribute('aria-invalid');
    }
    form.addEventListener('submit', function (e) {
      e.preventDefault(); if (busy) return;
      var email = inp.value.trim(), label = btn.textContent;
      if (!EMAIL_RE.test(email)) { say(email ? T('Please enter a valid email address.') : T('Please enter your email address.'), 'field'); return; }
      busy = true; btn.disabled = true; btn.textContent = T('Sending…'); say('');
      function done() { busy = false; btn.disabled = false; btn.textContent = label; }
      fetch('/api/newsletter', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: email, lang: document.documentElement.lang, page: location.pathname, website: form.elements.website.value }) })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok && j.ok === true, data: j }; }); })
        .then(function (r) {
          done();
          if (r.ok) { form.reset(); say(T('Almost done. Open the email we sent to {email} and confirm. If you are already subscribed, there is nothing more to do.', { email: email }), 'ok'); return; }
          if (r.data.errors && r.data.errors.email) { say(T(r.data.errors.email), 'field'); return; }
          say(T(r.data.error || 'We could not send the confirmation email right now. Please try again later.'), 'bad');
        }).catch(function () { done(); say(T('We could not send the confirmation email right now. Please try again later.'), 'bad'); });
    });
  });

  $$('form[data-inquiry]').forEach(function (form) {
    var svc = form.elements.service, msg = form.elements.message, status = $('.status', form), busy = false;
    var wanted = params.get('service');
    if (svc && wanted) { for (var i = 0; i < svc.options.length; i++) { if (svc.options[i].value.toLowerCase() === wanted.toLowerCase()) { svc.selectedIndex = i; break; } } }
    var plan = params.get('plan');
    if (plan && msg && !msg.value) msg.value = T(plan === 'Free' ? 'I would like to start the SwiftMarket {plan} plan. Please tell me how to get set up.' : 'I would like to start the SwiftMarket {plan} plan with the free trial. Please tell me how to get set up.', { plan: plan });

    function setErr(name, text) {
      var inp = form.elements[name], e = $('#' + inp.id + '-e', form); if (!e) return;
      e.textContent = text || ''; if (text) inp.setAttribute('aria-invalid', 'true'); else inp.removeAttribute('aria-invalid');
    }
    function say(text, cls) { status.textContent = text; status.className = 'status' + (cls ? ' ' + cls : ''); }
    form.addEventListener('submit', function (e) {
      e.preventDefault(); if (busy) return;
      var f = form.elements, name = f.name.value.trim(), email = f.email.value.trim(), message = f.message.value.trim();
      var nE = name ? '' : T('Please enter your full name.');
      var eE = !email ? T('Please enter your email address.') : (EMAIL_RE.test(email) ? '' : T('Please enter a valid email address.'));
      var mE = message.length >= 10 ? '' : T('Please add a few details (at least 10 characters).');
      setErr('name', nE); setErr('email', eE); setErr('message', mE);
      if (nE || eE || mE) { say(T('Please fix the highlighted fields.'), 'bad'); (nE ? f.name : eE ? f.email : f.message).focus(); return; }
      busy = true; var btn = $('button[type=submit]', form), label = btn.textContent; btn.disabled = true; btn.textContent = T('Sending…'); say('');
      var source = form.getAttribute('data-source');
      postInquiry({
        source: source, name: name, email: email, message: message, page: form.getAttribute('data-page') || location.pathname,
        phone: f.phone ? f.phone.value.trim() : '', company: f.company ? f.company.value.trim() : '', service: svc ? svc.value : '',
        budget: f.budget ? f.budget.value : '', timeline: f.timeline ? f.timeline.value : '', website: f.website.value
      }).then(function (r) {
        busy = false; btn.disabled = false; btn.textContent = label;
        if (r.ok) { form.reset(); if (svc && svc.getAttribute('data-default')) { for (var i = 0; i < svc.options.length; i++) if (svc.options[i].value === svc.getAttribute('data-default')) svc.selectedIndex = i; } say(T('Thank you, {name}. We received your request and will reply to {email} within one business day.', { name: name.split(' ')[0], email: email }) + (r.data.ticket ? ' ' + T('Your ticket ID is {ticket}.', { ticket: '#' + r.data.ticket }) : ''), 'ok'); return; }
        if (r.status === 422 && r.data.errors) { Object.keys(r.data.errors).forEach(function (k) { if (f[k]) setErr(k, T(r.data.errors[k])); }); say(T('Please fix the highlighted fields.'), 'bad'); return; }
        if (r.status === 429) { say(T(r.data.error || 'Too many requests. Please try again in a few minutes.'), 'bad'); return; }
        fallback();
      }).catch(function () { busy = false; btn.disabled = false; btn.textContent = label; fallback(); });
      function fallback() {
        var body = ['Name: ' + name, 'Email: ' + email, 'Phone: ' + (f.phone ? f.phone.value : ''), 'Service: ' + (svc ? svc.value : ''), '', message].join('\n');
        window.location.href = 'mailto:' + CONTACT.email + '?subject=' + encodeURIComponent('Website enquiry: ' + (svc && svc.value ? svc.value : 'General')) + '&body=' + encodeURIComponent(body);
        say(T('We could not send this online, so we opened your email app. Your message is only sent once you press send there. You can also email {email} or message us on WhatsApp.', { email: CONTACT.email }), 'bad');
      }
    });
  });
})();
