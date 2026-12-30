// The notification bell on every dashboard page: new students, payments, requests, calls and subscribers.
(function(){
  var $ = function(id){ return document.getElementById(id); }, KEY = 'zc_admin_seen', WEEK = 7*86400000;
  var crossing = document.createElement('script'); crossing.src = '/assets/crossing.js'; document.head.appendChild(crossing); // the banner back to the academy
  var items = [], toConfirm = 0, bells = [], opener = null, title = document.title;
  var ICON = {
    payment:'<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M3 10h18"/>', paid:'<path d="m5 12 5 5 9-10"/>',
    student:'<path d="m2 9 10-5 10 5-10 5z"/><path d="M6 11v5c3 3 9 3 12 0v-5"/>', call:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    newsletter:'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>', ticket:'<path d="M4 5h16v11H9l-5 4z"/>',
    bell:'<path d="M6 9a6 6 0 0 1 12 0c0 6 2 7 2 7H4s2-1 2-7"/><path d="M10 20a2 2 0 0 0 4 0"/>'
  };
  function el(tag, cls, text){ var n = document.createElement(tag); if(cls) n.className = cls; if(text !== undefined) n.textContent = text; return n; }
  function icon(k){ var s = el('span','bell-ic'); s.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' + ICON[k] + '</svg>'; return s; }
  function ago(d){
    var s = Math.max(0, (Date.now() - new Date(d).getTime()) / 1000);
    return s < 60 ? 'Just now' : s < 3600 ? Math.floor(s/60) + ' min ago' : s < 86400 ? Math.floor(s/3600) + ' h ago' : s < 86400*7 ? Math.floor(s/86400) + ' d ago'
      : new Date(d).toLocaleDateString(undefined,{day:'numeric',month:'short'});
  }
  // Each browser remembers when its bell was last opened. The first time, the last 7 days count as new.
  function seen(){ var v = 0; try{ v = Number(localStorage.getItem(KEY)); }catch(e){} return v || Date.now() - WEEK; }
  function isNew(n){ return new Date(n.at).getTime() > seen(); }

  var panel = el('section','bell-panel'); panel.id = 'bellPanel'; panel.hidden = true; panel.tabIndex = -1; panel.setAttribute('aria-label','Notifications'); document.body.appendChild(panel);
  document.querySelectorAll('.topbar').forEach(function(bar){
    var b = el('button','bell'); b.type = 'button'; b.setAttribute('aria-controls','bellPanel'); b.setAttribute('aria-expanded','false');
    b.appendChild(icon('bell')); b.appendChild(el('span','bell-n')); b.addEventListener('click', function(){ if(panel.hidden) open(b); else close(); });
    bar.appendChild(b); bells.push(b);
  });

  function count(){
    var n = items.filter(function(x){ return x.todo || isNew(x); }).length;
    bells.forEach(function(b){ var c = b.querySelector('.bell-n'); c.hidden = !n; c.textContent = n > 99 ? '99+' : n; b.setAttribute('aria-label', n ? 'Notifications, ' + n + ' to look at' : 'Notifications'); });
    document.title = (n ? '(' + n + ') ' : '') + title;
    var s = $('studentCount'), t = $('payTodo');
    if(s){ s.hidden = !toConfirm; s.textContent = toConfirm; }
    if(t){ t.hidden = !toConfirm; t.textContent = toConfirm === 1 ? '1 student says they paid. Check it and confirm the payment' : toConfirm + ' students say they paid. Check and confirm the payments'; }
  }
  function draw(){
    panel.textContent = ''; panel.appendChild(el('h2',null,'Notifications'));
    if(!items.length){ panel.appendChild(el('p','sub','Nothing yet. New students, payments, requests, calls and subscribers will show here.')); return; }
    items.forEach(function(n){
      var a = el('a','bell-row' + (isNew(n) ? ' new' : '')), m = el('span','bell-tx'); a.href = n.href; a.appendChild(icon(n.kind));
      m.appendChild(el('b',null,n.title)); m.appendChild(el('span',null,n.text + ' · ' + ago(n.at))); a.appendChild(m);
      if(n.todo) a.appendChild(el('span','bell-do','To confirm')); else if(isNew(n)) a.appendChild(el('span','bell-dot'));
      a.addEventListener('click', function(){ close(); if(a.href === location.href) window.dispatchEvent(new Event('hashchange')); });
      panel.appendChild(a);
    });
  }
  function open(b){
    opener = b; draw(); panel.hidden = false; b.setAttribute('aria-expanded','true'); panel.style.top = b.getBoundingClientRect().bottom + 8 + 'px'; panel.scrollTop = 0; panel.focus();
    // The newest item's own time, so a wrong clock on this computer hides nothing.
    var last = items.reduce(function(t, n){ return Math.max(t, new Date(n.at).getTime()); }, seen());
    try{ localStorage.setItem(KEY, last); }catch(e){}
    count();
  }
  function close(){ if(panel.hidden) return; panel.hidden = true; opener.setAttribute('aria-expanded','false'); }
  document.addEventListener('click', function(e){ if(!panel.contains(e.target) && !e.target.closest('.bell')) close(); });
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape' && !panel.hidden){ close(); opener.focus(); } });

  function load(){
    return fetch('/api/admin/inquiries?view=notices', {credentials:'same-origin'}).then(function(r){ return r.json(); }).then(function(r){
      items = r.ok ? r.items : []; toConfirm = r.ok ? r.to_confirm : 0; count();
    }).catch(function(){}); // the next try is a minute away
  }
  window.zcBell = load;
  setInterval(function(){ if(!document.hidden && panel.hidden) load(); }, 60000);
  load();
})();
