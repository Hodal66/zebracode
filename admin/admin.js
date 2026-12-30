(function(){
  var STATUS = {new:'New', in_progress:'In progress', won:'Won', lost:'Lost', spam:'Spam'};
  var COLOR = {new:'var(--new)', in_progress:'var(--prog)', won:'var(--won)', lost:'var(--lost)', spam:'var(--spam)'};
  var SOURCE = {contact:'Contact form', quote:'Quote wizard', service:'Service request', academy:'Academy'};
  var PALETTE = ['#2f6fed','#7c5cff','#0ea5a4','#e0782b','#d4466a','#3b9d5f'];
  var PAGE = 40;
  var state = {items:[], counts:{}, team:[], status:'', q:'', source:'', days:0, shown:PAGE, open:null, loaded:false};
  var $ = function(id){ return document.getElementById(id); };
  function el(tag, cls, text){ var n = document.createElement(tag); if(cls) n.className = cls; if(text !== undefined) n.textContent = text; return n; }

  // ---------- theme (remembered, never required)
  function setTheme(t){ document.documentElement.setAttribute('data-theme', t); $('themeLabel').textContent = t === 'dark' ? 'Light theme' : 'Dark theme'; try{ localStorage.setItem('zc_admin_theme', t); }catch(e){} }
  var saved = null; try{ saved = localStorage.getItem('zc_admin_theme'); }catch(e){}
  setTheme(saved || (window.matchMedia && matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'));
  $('themeBtn').addEventListener('click', function(){ setTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark'); });

  // ---------- helpers
  function api(path, opts){
    opts = opts || {}; var init = {method: opts.method || 'GET', credentials:'same-origin', headers:{}};
    if(opts.body){ init.headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(opts.body); }
    return fetch(path, init).then(function(r){ return r.json().catch(function(){ return {}; }).then(function(j){ return {status:r.status, data:j}; }); });
  }
  function toast(t){ var n = $('toast'); n.textContent = t; n.classList.add('show'); clearTimeout(toast.t); toast.t = setTimeout(function(){ n.classList.remove('show'); }, Math.max(2200, t.length * 70)); }
  function ago(d){
    var s = Math.max(0, (Date.now() - new Date(d).getTime()) / 1000);
    if(s < 60) return 'Just now'; if(s < 3600) return Math.floor(s/60) + ' min ago'; if(s < 86400) return Math.floor(s/3600) + ' h ago';
    if(s < 86400*7) return Math.floor(s/86400) + ' d ago';
    return new Date(d).toLocaleDateString(undefined,{day:'numeric',month:'short'});
  }
  function full(d){ var x = new Date(d); return x.toLocaleDateString(undefined,{day:'numeric',month:'long',year:'numeric'}) + ' · ' + x.toLocaleTimeString(undefined,{hour:'2-digit',minute:'2-digit'}); }
  function initials(n){ var p = String(n||'?').trim().split(/\s+/); return ((p[0]||'?')[0] + (p.length > 1 ? p[p.length-1][0] : '')).toUpperCase(); }
  function tint(n){ var h = 0; for(var i = 0; i < n.length; i++) h = (h*31 + n.charCodeAt(i)) >>> 0; return PALETTE[h % PALETTE.length]; }
  function avatar(n, cls){ var a = el('span','av' + (cls ? ' ' + cls : ''), initials(n)); a.style.background = tint(n||'?'); return a; }
  function badge(s){ return el('span','badge s-' + s, STATUS[s] || s); }
  function showLogin(){ $('app').hidden = true; $('login').hidden = false; closeDrawer(); }
  function showApp(){ $('login').hidden = true; $('app').hidden = false; }

  // ---------- data
  function load(){
    if(!state.loaded) renderSkeleton();
    return api('/api/admin/inquiries?status=' + encodeURIComponent(state.status) + '&q=' + encodeURIComponent(state.q)).then(function(r){
      if(r.status === 401){ showLogin(); return; }
      showApp();
      if(!r.data.ok){ renderError(r.data.error || 'Could not load inquiries.'); return; }
      state.items = r.data.items; state.counts = r.data.counts; state.team = r.data.team || []; state.loaded = true;
      renderAll();
    }).catch(function(){ showApp(); renderError('Network error. Check your connection.'); });
  }
  function filtered(){
    var cutoff = state.days ? Date.now() - state.days*86400000 : 0;
    return state.items.filter(function(it){ return (!state.source || it.source === state.source) && (!cutoff || new Date(it.created_at).getTime() >= cutoff); });
  }

  // ---------- rendering
  function renderAll(){ renderKpis(); renderTabs(); renderChart(); renderSources(); renderTable(); }
  function total(){ var t = 0; Object.keys(state.counts).forEach(function(k){ t += state.counts[k]; }); return t; }
  function weekCount(){ var c = Date.now() - 7*86400000; return state.items.filter(function(i){ return new Date(i.created_at).getTime() >= c; }).length; }

  function renderKpis(){
    var box = $('kpis'); box.textContent = '';
    var c = state.counts, nNew = c.new || 0;
    var cards = [
      ['new','New', nNew, nNew ? 'Waiting for your reply' : 'All caught up'],
      ['in_progress','In progress', c.in_progress || 0, 'Being handled'],
      ['won','Won', c.won || 0, (c.won || c.lost) ? Math.round(100 * (c.won||0) / ((c.won||0) + (c.lost||0))) + '% of closed' : 'No closed inquiries yet'],
      ['','All inquiries', total(), weekCount() + ' in the last 7 days']
    ];
    cards.forEach(function(k){
      var b = el('button','kpi' + (state.status === k[0] ? ' active' : '')); b.type = 'button'; b.setAttribute('aria-pressed', state.status === k[0] ? 'true':'false');
      var lab = el('div','lab'); var d = el('span','dot'); d.style.background = k[0] ? COLOR[k[0]] : 'var(--blue)'; lab.appendChild(d); lab.appendChild(document.createTextNode(k[1]));
      b.appendChild(lab); b.appendChild(el('div','num',String(k[2]))); b.appendChild(el('div','hint',k[3]));
      b.addEventListener('click', function(){ state.status = k[0]; state.shown = PAGE; load(); });
      box.appendChild(b);
    });
    var nc = $('navCount'); nc.hidden = !nNew; nc.textContent = nNew;
    $('subtitle').textContent = total() ? total() + ' request' + (total() === 1 ? '' : 's') + ' from your website' : 'Requests from your website';
  }
  function renderTabs(){
    var t = $('tabs'); t.textContent = '';
    [['','All']].concat(Object.keys(STATUS).map(function(k){ return [k, STATUS[k]]; })).forEach(function(s){
      var b = el('button','tab' + (state.status === s[0] ? ' on':''), s[1]); b.type = 'button'; b.setAttribute('aria-pressed', state.status === s[0] ? 'true':'false');
      b.addEventListener('click', function(){ state.status = s[0]; state.shown = PAGE; load(); }); t.appendChild(b);
    });
  }
  function renderChart(){
    var box = $('chart'); box.textContent = '';
    var days = [], today = new Date(); today.setHours(0,0,0,0);
    for(var i = 13; i >= 0; i--){ var d = new Date(today); d.setDate(d.getDate() - i); days.push({d:d, n:0}); }
    state.items.forEach(function(it){ var t = new Date(it.created_at); t.setHours(0,0,0,0); days.forEach(function(x){ if(x.d.getTime() === t.getTime()) x.n++; }); });
    var max = Math.max.apply(null, days.map(function(x){ return x.n; }).concat([1])), sum = days.reduce(function(a,x){ return a + x.n; }, 0);
    days.forEach(function(x, i){
      var col = el('div','col'); col.title = x.d.toLocaleDateString(undefined,{weekday:'short',day:'numeric',month:'short'}) + ': ' + x.n;
      var bar = el('div','bar' + (x.n ? '' : ' zero')); bar.style.height = x.n ? Math.max(8, Math.round(x.n / max * 92)) + '%' : '3px';
      col.appendChild(bar); col.appendChild(el('small', null, i % 2 === 0 || window.innerWidth > 700 ? String(x.d.getDate()) : ''));
      box.appendChild(col);
    });
    $('chartSub').textContent = sum + ' new inquir' + (sum === 1 ? 'y' : 'ies') + ' in the last 14 days';
  }
  function renderSources(){
    var box = $('sources'); box.textContent = '';
    var cnt = {}; state.items.forEach(function(i){ cnt[i.source] = (cnt[i.source] || 0) + 1; });
    var keys = Object.keys(cnt).sort(function(a,b){ return cnt[b] - cnt[a]; }), max = keys.length ? cnt[keys[0]] : 1;
    if(!keys.length){ box.appendChild(el('p','muted','No data yet.')); return; }
    keys.forEach(function(k){
      var r = el('div','r'); r.appendChild(el('span',null,SOURCE[k] || k));
      var tr = el('div','track'), f = el('i'); f.style.width = Math.round(cnt[k]/max*100) + '%'; tr.appendChild(f); r.appendChild(tr); r.appendChild(el('b',null,String(cnt[k]))); box.appendChild(r);
    });
  }
  function renderSkeleton(){ var t = $('table'); t.textContent = ''; for(var i = 0; i < 5; i++) t.appendChild(el('div','skel')); }
  function renderError(msg){ var t = $('table'); t.textContent = ''; var e = el('div','empty'); e.appendChild(el('b',null,'Something went wrong')); e.appendChild(document.createTextNode(msg)); t.appendChild(e); }

  function renderTable(){
    var t = $('table'); t.textContent = '';
    var items = filtered();
    if(!items.length){
      var any = state.q || state.status || state.source || state.days;
      var e = el('div','empty'); e.appendChild(el('b',null, any ? 'No matches' : 'No inquiries yet'));
      e.appendChild(document.createTextNode(any ? 'Try a different search or clear the filters.' : 'New requests from the website will appear here.')); t.appendChild(e); return;
    }
    var h = el('div','row head'); ['Contact','Request','Budget','Received','Status'].forEach(function(x){ h.appendChild(el('span',null,x)); }); t.appendChild(h);
    items.slice(0, state.shown).forEach(function(it){
      var r = el('button','row' + (it.status === 'new' ? ' unread':'')); r.type = 'button';
      var who = el('div','who'); who.appendChild(avatar(it.name));
      var wt = el('div'); wt.style.minWidth = 0; wt.appendChild(el('b',null,it.name)); wt.appendChild(el('span',null,it.email)); who.appendChild(wt);
      var what = el('div','what'); var b = el('b'); b.appendChild(el('span','chip',SOURCE[it.source] || it.source));
      b.appendChild(document.createTextNode(it.source === 'quote' ? (it.project_type || 'Quote request') : (it.service || 'General inquiry'))); what.appendChild(b);
      what.appendChild(el('span',null, it.source === 'quote' ? ([it.complexity, it.timeline].filter(Boolean).join(' · ')) : (it.message || '').slice(0,80)));
      var bud = el('span','muted budget', it.budget || (it.estimate_low ? '$' + it.estimate_low + '–' + it.estimate_high : '–'));
      var when = el('span','muted when', ago(it.created_at)); when.title = full(it.created_at);
      r.appendChild(who); r.appendChild(what); r.appendChild(bud); r.appendChild(when); r.appendChild(badge(it.status));
      r.addEventListener('click', function(){ openDrawer(it.id); }); t.appendChild(r);
    });
    if(items.length > state.shown){ var m = el('div','more'); var bt = el('button','btn ghost sm','Show more (' + (items.length - state.shown) + ')'); bt.type = 'button'; bt.addEventListener('click', function(){ state.shown += PAGE; renderTable(); }); m.appendChild(bt); t.appendChild(m); }
  }

  // ---------- drawer
  function openDrawer(id){
    var it = state.items.filter(function(x){ return x.id === id; })[0]; if(!it) return; state.open = id;
    var d = $('drawer'); d.textContent = '';
    var head = el('div','d-head'); head.appendChild(avatar(it.name));
    var ht = el('div'); ht.appendChild(el('h2',null,it.name)); ht.appendChild(el('p','sub','#' + it.ticket + ' · ' + (SOURCE[it.source] || 'Inquiry') + ' · ' + ago(it.created_at))); head.appendChild(ht);
    var cl = el('button','d-close','×'); cl.type = 'button'; cl.setAttribute('aria-label','Close'); cl.addEventListener('click', closeDrawer); head.appendChild(cl); d.appendChild(head);
    var body = el('div','d-body');
    var act = el('div','d-actions');
    var reply = el('a','btn sm','Reply by email'); reply.href = 'mailto:' + it.email + '?subject=' + encodeURIComponent('Re: your ZEBRACODE inquiry #' + it.ticket); act.appendChild(reply);
    var digits = (it.phone || '').replace(/\D/g,'');
    if(digits.length >= 8){ var wa = el('a','btn ghost sm','WhatsApp'); wa.href = 'https://wa.me/' + digits; wa.target = '_blank'; wa.rel = 'noopener'; act.appendChild(wa); var tel = el('a','btn ghost sm','Call'); tel.href = 'tel:+' + digits; act.appendChild(tel); }
    var cp = el('button','btn ghost sm','Copy email'); cp.type = 'button'; cp.addEventListener('click', function(){ try{ navigator.clipboard.writeText(it.email).then(function(){ toast('Email copied'); }); }catch(e){ toast(it.email); } }); act.appendChild(cp);
    body.appendChild(act);
    body.appendChild(el('label',null,'Status'));
    var pills = el('div','pills'), chosen = it.status;
    Object.keys(STATUS).forEach(function(k){ var p = el('button','pill' + (k === chosen ? ' on':''), STATUS[k]); p.type = 'button'; p.addEventListener('click', function(){ chosen = k; Array.prototype.forEach.call(pills.children, function(x){ x.classList.toggle('on', x === p); }); }); pills.appendChild(p); });
    body.appendChild(pills);
    var al = el('label',null,'Assigned to'); al.htmlFor = 'assignTo'; body.appendChild(al);
    var sel = el('select'); sel.id = 'assignTo';
    var names = state.team.slice(), was = it.assigned_to || '';
    if(was && names.indexOf(was) < 0) names.push(was);
    [''].concat(names).forEach(function(n){ var o = el('option', null, n || 'Nobody yet'); o.value = n; sel.appendChild(o); });
    sel.value = was; body.appendChild(sel);
    body.appendChild(el('p','muted','Set automatically for new tickets. If you change it, the customer and the new person each get an email.'));
    var dl = el('dl','dl');
    [['Received', full(it.created_at)],['Email',it.email],['Phone',it.phone],['Company',it.company],['Country',it.country],['Service',it.service],['Project',it.project_type],['Complexity',it.complexity],['Timeline',it.timeline],['Budget',it.budget],['Estimate', it.estimate_low ? '$' + it.estimate_low + ' – $' + it.estimate_high : ''],['Sent from',it.page]]
      .forEach(function(p){ if(!p[1]) return; dl.appendChild(el('dt',null,p[0])); dl.appendChild(el('dd',null,p[1])); });
    body.appendChild(el('label',null,'Details')); body.appendChild(dl);
    if(it.message){ body.appendChild(el('label',null,'Message')); body.appendChild(el('div','msgbox',it.message)); }
    body.appendChild(el('label',null,'Internal notes'));
    var ta = el('textarea'); ta.rows = 5; ta.maxLength = 5000; ta.value = it.notes || ''; ta.placeholder = 'Only your team sees this…'; body.appendChild(ta);
    var save = el('button','btn','Save changes'); save.type = 'button'; save.style.marginTop = '18px';
    save.addEventListener('click', function(){
      save.disabled = true;
      var patch = {id:id, status:chosen, notes:ta.value};
      if(sel.value !== was) patch.assigned_to = sel.value;
      api('/api/admin/inquiries', {method:'PATCH', body:patch}).then(function(r){
        save.disabled = false;
        if(r.status === 401){ showLogin(); return; }
        if(!r.data.ok){ toast(r.data.error || 'Could not save'); return; }
        toast(savedText(r.data.emails)); closeDrawer(); load();
      }).catch(function(){ save.disabled = false; toast('Network error'); });
    });
    body.appendChild(save); d.appendChild(body);
    d.classList.add('open'); d.setAttribute('aria-hidden','false'); $('scrim').classList.add('open'); cl.focus();
  }
  // Say exactly which emails went out, and why one did not.
  function savedText(m){
    if(!m) return 'Saved';
    if(m.customer.sent && m.member.sent) return 'Saved. Customer and team member emailed.';
    return 'Saved. ' + [['Customer', m.customer], ['Team member', m.member]].map(function(x){
      return x[0] + (x[1].sent ? ' emailed.' : ' not emailed: ' + x[1].reason + '.'); }).join(' ');
  }
  function closeDrawer(){ $('drawer').classList.remove('open'); $('drawer').setAttribute('aria-hidden','true'); $('scrim').classList.remove('open'); state.open = null; }
  $('scrim').addEventListener('click', closeDrawer);
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape'){ closeDrawer(); $('side').classList.remove('open'); } });

  // ---------- events
  $('loginForm').addEventListener('submit', function(e){
    e.preventDefault(); var btn = $('loginBtn'), msg = $('loginMsg'); msg.textContent = '';
    if(!$('email').value.trim() || !$('password').value){ msg.textContent = 'Enter your email and password.'; return; }
    btn.disabled = true; btn.textContent = 'Signing in…';
    api('/api/admin/login', {method:'POST', body:{email:$('email').value, password:$('password').value}}).then(function(r){
      btn.disabled = false; btn.textContent = 'Sign in';
      if(r.data.ok){ $('password').value = ''; load(); } else msg.textContent = r.data.error || 'Sign in failed.';
    }).catch(function(){ btn.disabled = false; btn.textContent = 'Sign in'; msg.textContent = 'Network error. Try again.'; });
  });
  $('logoutBtn').addEventListener('click', function(){ api('/api/admin/logout', {method:'POST'}).then(function(){ state.loaded = false; showLogin(); }); });
  $('refreshBtn').addEventListener('click', function(){ load().then(function(){ toast('Updated'); }); });
  $('menuBtn').addEventListener('click', function(){ $('side').classList.toggle('open'); });
  $('navInbox').addEventListener('click', function(e){ e.preventDefault(); $('side').classList.remove('open'); window.scrollTo({top:0,behavior:'smooth'}); });
  $('fSource').addEventListener('change', function(e){ state.source = e.target.value; state.shown = PAGE; renderTable(); });
  $('fDate').addEventListener('change', function(e){ state.days = parseInt(e.target.value, 10) || 0; state.shown = PAGE; renderTable(); });
  var timer; $('search').addEventListener('input', function(e){ clearTimeout(timer); timer = setTimeout(function(){ state.q = e.target.value.trim(); state.shown = PAGE; load(); }, 250); });
  setInterval(function(){ if(!document.hidden && !state.open && !$('app').hidden) load(); }, 60000);
  load();
})();
