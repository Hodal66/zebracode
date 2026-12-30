/* Guided estimate wizard (Start a Project). Estimates are automatic and are NOT quotes. */
(function () {
  'use strict';
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  var T = window.zcT || function (s) { return s; }; // option values stay English for the team; only labels are translated
  var typeOptions = ['Business Website', 'E-commerce Website', 'Pharmacy Website', 'Restaurant Website', 'Hotel Website', 'School Website', 'Portfolio Website', 'Blog/News Website', 'Real Estate Website', 'Booking Website', 'Marketplace', 'Web Application', 'Custom Website', 'Other'];
  var complexityOptions = [['Basic', 1], ['Standard', 1.6], ['Advanced', 2.4], ['Enterprise', 3.6]];
  var timelineOptions = [['1–2 weeks', 1.4], ['2–4 weeks', 1.15], ['1–2 months', 1], ['Flexible', 0.9]];
  var state = { type: '', complexity: '', timeline: '', idea: '', name: '', email: '', phone: '', company: '', country: '' };
  var step = 1, sending = false;
  var body = document.getElementById('quoteBody'), label = document.getElementById('stepLabel'), dots = document.querySelectorAll('.qsteps span');
  var next = document.getElementById('nextBtn'), back = document.getElementById('backBtn');
  if (!body) return;

  function h(tag, attrs, text) { var n = document.createElement(tag); if (attrs) Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); }); if (text !== undefined) n.textContent = text; return n; }
  function err(msg) { var e = document.getElementById('wizardError'); if (e) e.textContent = msg; }
  function group(options, field) {
    var grid = h('div', { 'class': 'opt-grid', role: 'group' });
    options.forEach(function (item) {
      var v = Array.isArray(item) ? item[0] : item, on = state[field] === v;
      var b = h('button', { type: 'button', 'class': 'opt' + (on ? ' sel' : ''), 'aria-pressed': on ? 'true' : 'false' }, T(v));
      b.addEventListener('click', function () {
        state[field] = v; err('');
        grid.querySelectorAll('.opt').forEach(function (x) { var s = x === b; x.classList.toggle('sel', s); x.setAttribute('aria-pressed', s ? 'true' : 'false'); });
      });
      grid.appendChild(b);
    });
    return grid;
  }
  function tf(id, lab, val, o) {
    o = o || {}; var w = h('div', { 'class': 'field' });
    w.appendChild(h('label', { 'for': id }, T(lab)));
    var i = o.multiline ? h('textarea', { id: id, rows: '4' }) : h('input', { id: id, type: o.type || 'text' });
    if (o.ph) i.setAttribute('placeholder', T(o.ph)); if (o.ac) i.setAttribute('autocomplete', o.ac);
    i.setAttribute('aria-describedby', id + '-e'); i.value = val; w.appendChild(i); w.appendChild(h('span', { 'class': 'err', id: id + '-e', role: 'alert' })); return w;
  }
  function ferr(id, m) { var i = document.getElementById(id), e = document.getElementById(id + '-e'); e.textContent = m; if (m) i.setAttribute('aria-invalid', 'true'); else i.removeAttribute('aria-invalid'); }
  function est() {
    var c = 1, t = 1; complexityOptions.forEach(function (x) { if (x[0] === state.complexity) c = x[1]; }); timelineOptions.forEach(function (x) { if (x[0] === state.timeline) t = x[1]; });
    var low = Math.round((350 * c * t) / 10) * 10; return { low: low, high: Math.round(low * 1.6 / 10) * 10 };
  }
  function summary() {
    var dl = h('dl', { 'class': 'wiz-summary' });
    [['Project type', state.type, 1], ['Complexity', state.complexity, 1], ['Timeline', state.timeline, 1], ['Name', state.name], ['Email', state.email], ['Phone / WhatsApp', state.phone], ['Company', state.company], ['Country', state.country]]
      .forEach(function (r) { if (!r[1]) return; dl.appendChild(h('dt', null, T(r[0]))); dl.appendChild(h('dd', null, r[2] ? T(r[1]) : r[1])); });
    return dl;
  }
  function mailto() {
    var e = est();
    var lines = ['Project type: ' + state.type, 'Complexity: ' + state.complexity, 'Timeline: ' + state.timeline, 'Automatic estimate (not a quote): $' + e.low + ' – $' + e.high, '', 'Name: ' + state.name, 'Email: ' + state.email, 'Phone: ' + (state.phone || '-'), 'Company: ' + (state.company || '-'), 'Country: ' + (state.country || '-'), '', state.idea || ''];
    return 'mailto:info@zebracode.app?subject=' + encodeURIComponent('Project request: ' + state.type + ' (' + state.name + ')') + '&body=' + encodeURIComponent(lines.join('\n'));
  }
  function render(focus) {
    dots.forEach(function (d) { d.classList.toggle('active', parseInt(d.getAttribute('data-s'), 10) <= Math.min(step, 4)); });
    label.textContent = step <= 4 ? T('Step {n} of 4', { n: step }) : T(step === 5 ? 'Your estimate' : 'Request received');
    back.style.visibility = step > 1 && step < 6 ? 'visible' : 'hidden';
    next.disabled = false; next.style.display = step === 6 ? 'none' : '';
    next.textContent = T(step === 4 ? 'See Estimate' : (step === 5 ? 'Submit Request' : 'Continue'));
    body.textContent = ''; var hd;
    if (step === 1) { hd = h('h3', { tabindex: '-1' }, T('What do you want to build?')); body.appendChild(hd); body.appendChild(group(typeOptions, 'type')); }
    else if (step === 2) { hd = h('h3', { tabindex: '-1' }, T('How complex is your project?')); body.appendChild(hd); body.appendChild(group(complexityOptions, 'complexity')); }
    else if (step === 3) { hd = h('h3', { tabindex: '-1' }, T('How quickly do you need it?')); body.appendChild(hd); body.appendChild(group(timelineOptions, 'timeline')); }
    else if (step === 4) {
      hd = h('h3', { tabindex: '-1' }, T('Tell us about your project')); body.appendChild(hd);
      body.appendChild(tf('wz-idea', 'Project description (optional)', state.idea, { multiline: true, ph: 'Describe what you want us to build…' }));
      var r1 = h('div', { 'class': 'form-row' }); r1.appendChild(tf('wz-name', 'Full name', state.name, { ac: 'name' })); r1.appendChild(tf('wz-email', 'Email address', state.email, { type: 'email', ac: 'email', ph: 'you@company.com' })); body.appendChild(r1);
      var r2 = h('div', { 'class': 'form-row' }); r2.appendChild(tf('wz-phone', 'Phone / WhatsApp (optional)', state.phone, { ac: 'tel' })); r2.appendChild(tf('wz-company', 'Company (optional)', state.company, { ac: 'organization' })); body.appendChild(r2);
      body.appendChild(tf('wz-country', 'Country (optional)', state.country, { ac: 'country-name' }));
    } else if (step === 5) {
      var e = est(); hd = h('h3', { tabindex: '-1' }, T('Your estimate')); body.appendChild(hd);
      var box = h('div', { 'class': 'quote-result' }); box.appendChild(h('p', { 'class': 'price-note' }, T('Estimated starting price'))); box.appendChild(h('div', { 'class': 'price-tag' }, '$' + e.low + ' – $' + e.high));
      box.appendChild(h('p', { style: 'max-width:46ch;margin:14px auto 0' }, T('This is an automatic estimate based on your answers, not a quote. Your final price is confirmed after our team reviews your requirements.'))); body.appendChild(box);
      body.appendChild(summary()); body.appendChild(h('p', { 'class': 'wiz-note' }, T('Nothing has been sent yet. “Submit Request” sends these details to our team and we will reply to {email}.', { email: state.email })));
    } else {
      hd = h('h3', { tabindex: '-1' }, T('Request received. Thank you, {name}!', { name: state.name.split(' ')[0] })); body.appendChild(hd);
      body.appendChild(h('p', { 'class': 'wiz-note', role: 'status' }, T('Our team will review your requirements and reply to {email} within one business day with a confirmed quote.', { email: state.email }))); if (state.ticket) body.appendChild(h('p', { 'class': 'wiz-note' }, T('Your ticket ID is {ticket}.', { ticket: '#' + state.ticket })));
      body.appendChild(summary());
    }
    body.appendChild(h('div', { id: 'wizardError', 'class': 'wizard-error', role: 'alert' }));
    if (focus && hd) hd.focus();
  }
  function validate() {
    err('');
    if (step === 1 && !state.type) { err(T('Please choose a project type to continue.')); return false; }
    if (step === 2 && !state.complexity) { err(T('Please choose how complex your project is.')); return false; }
    if (step === 3 && !state.timeline) { err(T('Please choose a timeline.')); return false; }
    if (step === 4) {
      ['idea', 'name', 'email', 'phone', 'company', 'country'].forEach(function (k) { state[k] = document.getElementById('wz-' + k).value.trim(); });
      var ne = state.name ? '' : T('Please enter your full name.'), ee = !state.email ? T('Please enter your email address.') : (EMAIL_RE.test(state.email) ? '' : T('Please enter a valid email address.'));
      ferr('wz-name', ne); ferr('wz-email', ee);
      if (ne || ee) { err(T('Please fix the highlighted fields.')); document.getElementById(ne ? 'wz-name' : 'wz-email').focus(); return false; }
    }
    return true;
  }
  next.addEventListener('click', function () {
    if (step <= 4) { if (!validate()) return; step++; render(true); return; }
    if (step !== 5 || sending) return;
    sending = true; next.disabled = true; next.textContent = T('Sending…'); err('');
    var e = est();
    window.zcPostInquiry({ source: 'quote', name: state.name, email: state.email, phone: state.phone, company: state.company, country: state.country, message: state.idea, project_type: state.type, complexity: state.complexity, timeline: state.timeline, estimate_low: e.low, estimate_high: e.high, page: '/start-a-project/' })
      .then(function (r) {
        sending = false;
        if (r.ok) { state.ticket = r.data.ticket; step = 6; render(true); return; }
        next.disabled = false; next.textContent = T('Submit Request');
        if (r.status === 429) { err(T(r.data.error || 'Too many requests. Please try again in a few minutes.')); return; }
        fail();
      }).catch(function () { sending = false; next.disabled = false; next.textContent = T('Submit Request'); fail(); });
    function fail() { err(T('We could not send this online. Opening your email app instead; your request is only sent once you press send there.')); setTimeout(function () { window.location.href = mailto(); }, 900); }
  });
  back.addEventListener('click', function () { if (step > 1) { step--; render(true); } });
  render(false);
})();
