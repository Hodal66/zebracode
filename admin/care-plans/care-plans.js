(function(){
  var MAX = 4, plans = [], dirty = false, seq = 0;
  var $ = function(id){ return document.getElementById(id); };
  function el(tag, cls, text){ var n = document.createElement(tag); if(cls) n.className = cls; if(text !== undefined) n.textContent = text; return n; }

  // ---------- theme, menu and sign out work as on the inquiries page
  function setTheme(t){ document.documentElement.setAttribute('data-theme', t); $('themeLabel').textContent = t === 'dark' ? 'Light theme' : 'Dark theme'; try{ localStorage.setItem('zc_admin_theme', t); }catch(e){} }
  var saved = null; try{ saved = localStorage.getItem('zc_admin_theme'); }catch(e){}
  setTheme(saved || (window.matchMedia && matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'));
  $('themeBtn').addEventListener('click', function(){ setTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark'); });
  function menu(open){ $('side').classList.toggle('open', open); $('scrim').classList.toggle('open', open); }
  $('menuBtn').addEventListener('click', function(){ menu(true); });
  $('scrim').addEventListener('click', function(){ menu(false); });
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape') menu(false); });
  $('logoutBtn').addEventListener('click', function(){ api('/api/admin/logout', 'POST', {}).then(function(){ dirty = false; location.href = '/admin/'; }).catch(function(){ toast('Could not sign out. Check your connection.'); }); });
  window.addEventListener('beforeunload', function(e){ if(dirty){ e.preventDefault(); e.returnValue = ''; } });

  function api(path, method, body){
    var init = {method: method || 'GET', credentials:'same-origin', headers:{}};
    if(body){ init.headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(body); }
    return fetch(path, init).then(function(r){ return r.json().catch(function(){ return {}; }).then(function(j){ return {status:r.status, data:j}; }); });
  }
  function toast(t){ var n = $('toast'); n.textContent = t; n.classList.add('show'); clearTimeout(toast.t); toast.t = setTimeout(function(){ n.classList.remove('show'); }, 3000); }
  function fail(t){ $('formMsg').textContent = t; if(t) $('formMsg').scrollIntoView({block:'center'}); }
  function changed(){ dirty = true; $('formMsg').textContent = ''; }

  // ---------- one card per plan. `plans` always holds what is in the fields.
  function field(card, label, input, hint){
    var id = 'f' + (++seq), l = el('label', null, label); l.htmlFor = id; input.id = id;
    card.appendChild(l); card.appendChild(input);
    if(hint){ var p = el('p','hint',hint); p.id = id + 'h'; input.setAttribute('aria-describedby', p.id); card.appendChild(p); }
  }
  function text(p, key, max){ var i = el('input'); i.type = 'text'; i.maxLength = max; i.value = p[key]; i.addEventListener('input', function(){ p[key] = i.value; changed(); }); return i; }
  function check(card, label, on, go){
    var l = el('label','check'), i = el('input'); i.type = 'checkbox'; i.checked = on;
    i.addEventListener('change', function(){ go(i.checked); changed(); }); l.appendChild(i); l.appendChild(document.createTextNode(label)); card.appendChild(l);
  }
  function button(box, label, cls, off, go){ var b = el('button','btn ghost sm' + (cls ? ' ' + cls : ''), label); b.type = 'button'; b.disabled = off; b.addEventListener('click', go); box.appendChild(b); }

  function render(){
    var box = $('plans'); box.textContent = '';
    plans.forEach(function(p, n){
      var card = el('section','p-card' + (p.visible ? ' live' : '')); card.setAttribute('aria-label', 'Plan ' + (n + 1));
      field(card, 'Name', text(p, 'name', 30));
      var price = el('input'); price.type = 'text'; price.inputMode = 'numeric'; price.placeholder = 'Price on request'; price.value = p.price;
      price.addEventListener('input', function(){ p.price = price.value; changed(); });
      field(card, 'Price per month', price, 'Whole number. Leave empty to show “Price on request”.');
      field(card, 'Short description', text(p, 'summary', 160));
      var t = el('textarea'); t.rows = 7; t.value = p.items; t.addEventListener('input', function(){ p.items = t.value; changed(); });
      field(card, 'What is included', t, 'One per line.');
      check(card, 'Show on website', p.visible, function(v){ p.visible = v; card.classList.toggle('live', v); });
      check(card, 'Highlight this plan', p.popular, function(v){ plans.forEach(function(x){ x.popular = false; }); p.popular = v; render(); });
      var acts = el('div','p-acts');
      button(acts, 'Move left', '', n === 0, function(){ plans.splice(n - 1, 0, plans.splice(n, 1)[0]); changed(); render(); });
      button(acts, 'Move right', '', n === plans.length - 1, function(){ plans.splice(n + 1, 0, plans.splice(n, 1)[0]); changed(); render(); });
      button(acts, 'Remove', 'del', false, function(){ plans.splice(n, 1); changed(); render(); toast('Plan removed. Save to confirm.'); });
      card.appendChild(acts); box.appendChild(card);
    });
    $('addBtn').hidden = plans.length >= MAX;
  }
  function fill(d){
    $('currency').value = d.currency; $('draftNote').hidden = d.saved;
    plans = d.plans.map(function(p){ return {name:p.name, summary:p.summary, price:p.price === null ? '' : String(p.price), popular:p.popular, visible:p.visible, items:p.items.join('\n')}; });
    dirty = false; render();
  }

  $('currency').addEventListener('change', changed);
  $('addBtn').addEventListener('click', function(){
    plans.push({name:'', summary:'', price:'', popular:false, visible:false, items:''}); changed(); render();
    $('plans').lastChild.querySelector('input').focus();
  });
  $('plansForm').addEventListener('submit', function(e){
    e.preventDefault(); fail('');
    var bad = null, out = plans.map(function(p, n){
      var raw = p.price.replace(/[\s,]/g, ''), price = raw === '' ? null : Number(raw); // "25,000" and "25 000" are fine
      if(raw !== '' && !/^\d+$/.test(raw)) bad = bad || 'The price of ' + (p.name || 'plan ' + (n + 1)) + ' must be a whole number, or empty.';
      return {name:p.name, summary:p.summary, price:price, popular:p.popular, visible:p.visible, items:p.items.split('\n')};
    });
    if(bad){ fail(bad); return; }
    var b = $('saveBtn'); b.disabled = true; b.textContent = 'Saving…';
    function done(){ b.disabled = false; b.textContent = 'Save changes'; }
    api('/api/plans', 'PUT', {currency:$('currency').value, plans:out}).then(function(r){
      done();
      if(r.status === 401){ fail('You were signed out. Sign in again in another tab, then save here.'); return; }
      if(!r.data.ok){ fail(r.data.error || 'Could not save.'); return; }
      fill(r.data);
      var live = r.data.plans.filter(function(p){ return p.visible; }).length;
      toast(live ? 'Saved. ' + live + (live === 1 ? ' plan is' : ' plans are') + ' on your website.' : 'Saved. No plans are on your website yet.');
    }).catch(function(){ done(); fail('Network error. Your changes are not saved yet.'); });
  });

  api('/api/plans?all=1').then(function(r){
    if(r.status === 401){ location.replace('/admin/'); return; }
    $('app').hidden = false;
    if(!r.data.ok){ $('saveBtn').disabled = true; $('addBtn').hidden = true; fail(r.data.error || 'Could not load the plans.'); return; }
    fill(r.data);
  }).catch(function(){ $('app').hidden = false; $('saveBtn').disabled = true; $('addBtn').hidden = true; fail('Network error. Check your connection and reload.'); });
})();
