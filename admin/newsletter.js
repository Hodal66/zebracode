/* Newsletter subscribers, shown at /admin/#newsletter. Uses the helpers admin.js shares as window.zcAdmin. */
(function(){
  var A = window.zcAdmin, el = A.el, $ = function(id){ return document.getElementById(id); };
  var LABEL = {confirmed:'Subscribed', pending:'Not confirmed', unsubscribed:'Unsubscribed'};
  var LANG = {en:'English', fr:'French', sw:'Kiswahili', rw:'Kinyarwanda'};
  var items = [], status = 'confirmed';

  function load(){
    return A.api('/api/admin/subscribers').then(function(r){
      if(r.status === 401){ A.showLogin(); return; }
      if(!r.data.ok){ empty('Something went wrong', r.data.error || 'Could not load subscribers.'); return; }
      items = r.data.items; render(); return true;
    }).catch(function(){ empty('Something went wrong', 'Network error. Check your connection.'); });
  }
  function empty(title, text){ var t = $('newsTable'), e = el('div','empty'); t.textContent = ''; e.appendChild(el('b',null,title)); e.appendChild(document.createTextNode(text)); t.appendChild(e); }
  function when(it){ return it.status === 'confirmed' ? it.confirmed_at : it.status === 'unsubscribed' ? it.unsubscribed_at : it.created_at; }

  function render(){
    var tabs = $('newsTabs'); tabs.textContent = '';
    Object.keys(LABEL).forEach(function(k){
      var n = items.filter(function(i){ return i.status === k; }).length;
      var b = el('button', 'tab' + (k === status ? ' on' : ''), LABEL[k] + ' (' + n + ')'); b.type = 'button'; b.setAttribute('aria-pressed', k === status ? 'true' : 'false');
      b.addEventListener('click', function(){ status = k; render(); }); tabs.appendChild(b);
    });
    var shown = items.filter(function(i){ return i.status === status; }), t = $('newsTable'); t.textContent = '';
    if(!shown.length){
      empty({confirmed:'No subscribers yet', pending:'Nobody is waiting', unsubscribed:'Nobody has unsubscribed'}[status],
            {confirmed:'People appear here after they confirm by email.', pending:'New signups wait here until they confirm by email. After 30 days they are deleted.', unsubscribed:'People who leave are kept here so you do not write to them again.'}[status]);
      return;
    }
    var h = el('div','row news head'); ['Email','Language','Signed up on','Date','Status'].forEach(function(x){ h.appendChild(el('span',null,x)); }); t.appendChild(A.line(h, el('div','row-acts')));
    shown.forEach(function(it){
      var r = el('div','row news'), who = el('div','who'); who.appendChild(A.avatar(it.email)); who.appendChild(el('b',null,it.email)); r.appendChild(who);
      r.appendChild(el('span','muted lang',LANG[it.lang] || it.lang)); r.appendChild(el('span','muted from',it.page || '–'));
      var d = el('span','muted when',A.ago(when(it))); d.title = A.full(when(it)); r.appendChild(d);
      r.appendChild(el('span','badge s-' + it.status, LABEL[it.status]));
      var acts = el('div','row-acts'); acts.appendChild(A.iconBtn('trash', 'Delete: ' + it.email, function(){ askDelete(it); })); t.appendChild(A.line(r, acts));
    });
  }
  function askDelete(it){
    A.ask('Delete this address?', it.email + ' will be removed for good. This cannot be undone.', function(){
      return A.api('/api/admin/subscribers', {method:'DELETE', body:{id:it.id}}).then(function(r){
        if(r.status === 401){ A.showLogin(); return; }
        if(!r.data.ok){ A.toast(r.data.error || 'Could not delete'); return; }
        A.toast('Deleted'); return load();
      }).catch(function(){ A.toast('Network error'); });
    });
  }

  function route(){
    var on = location.hash === '#newsletter';
    $('newsView').hidden = !on; $('inboxView').hidden = on; $('side').classList.remove('open');
    [['navNews', on], ['navInbox', !on]].forEach(function(n){ $(n[0]).classList.toggle('on', n[1]); if(n[1]) $(n[0]).setAttribute('aria-current','page'); else $(n[0]).removeAttribute('aria-current'); });
    if(on) load();
  }
  window.addEventListener('hashchange', route);
  // After signing in on this page, admin.js shows the app again: load the list then.
  new MutationObserver(function(){ if(!$('app').hidden && !$('newsView').hidden) load(); }).observe($('app'), {attributes:true, attributeFilter:['hidden']});
  $('newsMenuBtn').addEventListener('click', function(){ $('side').classList.toggle('open'); });
  $('newsRefresh').addEventListener('click', function(){ load().then(function(ok){ if(ok) A.toast('Updated'); }); });
  route();
})();
