/* Newsletters and their subscribers, shown at /admin/#newsletter. Uses the helpers admin.js shares as window.zcAdmin. */
(function(){
  var A = window.zcAdmin, el = A.el, $ = function(id){ return document.getElementById(id); };
  var API_URL = '/api/admin/subscribers?do=newsletters';
  var LABEL = {confirmed:'Subscribed', pending:'Not confirmed', unsubscribed:'Unsubscribed'};
  var LANG = {en:'English', fr:'French', sw:'Kiswahili', rw:'Kinyarwanda'};
  var items = [], status = 'confirmed';
  var pane = 'issues', issues = {items:[]}, open = null, dirty = false, busy = false, timer = 0; // open: the newsletter on screen, {} for a new one
  var STATE = {draft:'Draft', sending:'Sending', sent:'Sent', stopped:'Stopped'};

  function load(){
    return A.api('/api/admin/subscribers').then(function(r){
      if(r.status === 401){ A.showLogin(); return; }
      if(!r.data.ok){ empty('Something went wrong', r.data.error || 'Could not load subscribers.'); return; }
      items = r.data.items; render(); return loadIssues();
    }).catch(function(){ empty('Something went wrong', 'Network error. Check your connection.'); });
  }
  function loadIssues(){
    return A.api(API_URL).then(function(r){
      if(r.status === 401){ A.showLogin(); return; }
      if(!r.data.ok){ message($('issuesPane'), 'Something went wrong', r.data.error || 'Could not load newsletters.'); return; }
      issues = r.data; panes(); if(!open) list(); return true;
    }).catch(function(){ if(!open) message($('issuesPane'), 'Something went wrong', 'Network error. Check your connection.'); });
  }
  function message(t, title, text){ var e = el('div','empty'); t.textContent = ''; e.appendChild(el('b',null,title)); e.appendChild(document.createTextNode(text)); t.appendChild(e); }
  function button(text, cls, run){ var b = el('button', 'btn sm' + (cls ? ' ' + cls : ''), text); b.type = 'button'; b.addEventListener('click', run); return b; }
  function people(lang){ return items.filter(function(i){ return i.status === 'confirmed' && (!lang || i.lang === lang); }).length; }
  function count(n){ return n + (n === 1 ? ' person' : ' people'); }
  function audience(it){ return it.audience ? 'Subscribers in ' + LANG[it.audience] : 'All subscribers'; }
  function act(body){
    return A.api(API_URL, {method:'POST', body:body}).then(function(r){
      if(r.status === 401){ A.showLogin(); return null; }
      return r.data;
    }).catch(function(){ return {ok:false, error:'Network error. Check your connection.', errors:{}}; });
  }
  // A question with its own button text; the shared one always says "Delete permanently".
  function question(title, text, yes, run){
    var d = el('dialog','confirm'), h = el('h2',null,title), row = el('div','confirm-btns'), no = button('Cancel', 'ghost', function(){ d.close(); });
    h.id = 'nlAsk'; d.setAttribute('aria-labelledby', 'nlAsk'); d.appendChild(h); d.appendChild(el('p',null,text));
    row.appendChild(no); row.appendChild(button(yes, '', function(){ d.close(); run(); })); d.appendChild(row);
    d.addEventListener('close', function(){ d.remove(); }); document.body.appendChild(d); d.showModal(); no.focus();
  }

  function panes(){
    var t = $('newsPanes'); t.textContent = '';
    [['issues', 'Newsletters (' + issues.items.length + ')'], ['subs', 'Subscribers (' + people() + ')']].forEach(function(p){
      var on = p[0] === pane, b = el('button', 'tab' + (on ? ' on' : ''), p[1]); b.type = 'button'; b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.addEventListener('click', function(){ pane = p[0]; panes(); }); t.appendChild(b);
    });
    $('issuesPane').hidden = pane !== 'issues'; $('subsPane').hidden = pane !== 'subs';
  }
  function list(){
    var t = $('issuesPane'); open = null; dirty = false;
    if(!issues.items.length){ message(t, 'No newsletters yet', 'Press "Write newsletter" to start your first one.'); return; }
    t.textContent = ''; var table = el('div','table'), h = el('div','row issue head'); ['Subject','Status','Sent to','Date'].forEach(function(x){ h.appendChild(el('span',null,x)); }); table.appendChild(A.line(h, el('div','row-acts')));
    issues.items.forEach(function(it){
      var r = el('button','row issue'), d = it.finished_at || it.started_at || it.updated_at, w = el('span','muted when',A.ago(d)); r.type = 'button'; w.title = A.full(d);
      r.appendChild(el('b',null,it.subject)); r.appendChild(el('span','badge s-' + it.status, STATE[it.status]));
      r.appendChild(el('span','muted to', it.status === 'draft' ? '–' : it.status === 'sent' ? count(it.sent) : it.sent + ' of ' + (it.sent + it.failed + it.waiting))); r.appendChild(w);
      r.addEventListener('click', function(){ show(it); });
      var acts = el('div','row-acts');
      if(it.status === 'draft') acts.appendChild(A.iconBtn('trash', 'Delete: ' + it.subject, function(){ askDeleteDraft(it); }));
      table.appendChild(A.line(r, acts));
    });
    t.appendChild(table);
  }
  function askDeleteDraft(it){
    A.ask('Delete this draft?', '"' + it.subject + '" will be removed for good. This cannot be undone.', function(){
      return act({action:'delete', id:it.id}).then(function(d){ if(!d) return; A.toast(d.ok ? 'Deleted' : d.error); return loadIssues(); });
    });
  }
  function show(it){ open = it; dirty = false; if(it.status && it.status !== 'draft') progress(it); else editor(it); }
  function leave(then){ if(dirty) question('Leave without saving?', 'Your latest changes to this newsletter will be lost.', 'Leave', then); else then(); }
  function back(){ leave(function(){ list(); loadIssues(); }); }
  function top(title){ var h = el('div','nl-top'); h.appendChild(button('Back', 'ghost', back)); h.appendChild(el('h2',null,title)); return h; }
  function frame(){ var f = el('iframe','nl-frame'); f.title = 'Preview of the email'; f.setAttribute('sandbox', ''); return f; }
  function preview(f, it){ return act({action:'preview', subject:it.subject, body:it.body, audience:it.audience}).then(function(d){ if(d && d.ok) f.srcdoc = d.html; }); }

  // ---------- writing
  function editor(it){
    var t = $('issuesPane'), grid = el('div','nl-edit'), left = el('div'), right = el('div'), f = frame(), err = {};
    t.textContent = ''; t.appendChild(top(it.id ? 'Edit draft' : 'New newsletter'));
    if(issues.not_ready) { var w = el('div','nl-info'); w.appendChild(el('p',null,issues.not_ready + ' You can write and save drafts until then.')); t.appendChild(w); }
    function field(id, label, input, hint){
      var l = el('label',null,label); l.htmlFor = input.id = id; left.appendChild(l); if(hint) left.appendChild(hint); left.appendChild(input);
      var e = err[id] = el('p','nl-err'); e.id = id + 'Err'; e.setAttribute('role','alert'); input.setAttribute('aria-describedby', e.id); left.appendChild(e); return input;
    }
    var subject = field('nlSubject', 'Subject', el('input')); subject.maxLength = 150; subject.value = it.subject || '';
    var aud = el('select'); [['', 'All subscribers (' + people() + ')']].concat(Object.keys(LANG).map(function(k){ return [k, 'Only ' + LANG[k] + ' (' + people(k) + ')']; })).forEach(function(o){ var x = el('option',null,o[1]); x.value = o[0]; aud.appendChild(x); });
    field('nlAudience', 'Send to', aud); aud.value = it.audience || '';
    var marks = el('div','nl-marks'), body = el('textarea'); body.maxLength = 20000; body.value = it.body || '';
    [['Heading', '# ', '', 'Heading'], ['Bold', '**', '**', 'bold text'], ['List', '- ', '', 'List item'], ['Link', '[', '](https://)', 'link text']].forEach(function(m){ marks.appendChild(button(m[0], 'ghost', function(){ mark(m); })); });
    field('nlBody', 'Text', body, marks);
    function mark(m){
      var s = body.selectionStart, e = body.selectionEnd, v = body.value, text = v.slice(s, e) || m[3], line = !m[2];
      if(line){ s = v.lastIndexOf('\n', s - 1) + 1; text = (v.slice(s, e) || m[3]).split('\n').map(function(x){ return m[1] + x; }).join('\n'); }
      var add = line ? text : m[1] + text + m[2]; body.setRangeText(add, s, e, 'end'); body.focus();
      if(m[0] === 'Link') body.setSelectionRange(s + add.length - 1, s + add.length - 1); else if(!line) body.setSelectionRange(s + m[1].length, s + m[1].length + text.length);
      changed();
    }
    function values(){ return {id:it.id || 0, subject:subject.value, body:body.value, audience:aud.value}; }
    function changed(){ dirty = true; clearTimeout(timer); timer = setTimeout(function(){ preview(f, values()); }, 400); }
    [subject, body, aud].forEach(function(x){ x.addEventListener('input', changed); });
    function errors(d){
      [['nlSubject','subject'],['nlBody','body'],['nlTest','to']].forEach(function(p){ var m = (d.errors || {})[p[1]] || ''; err[p[0]].textContent = m; $(p[0]).setAttribute('aria-invalid', m ? 'true' : 'false'); });
      if(!d.ok){ A.toast(d.error); var bad = left.querySelector('[aria-invalid=true]'); if(bad) bad.focus(); }
    }
    function run(b, action, extra){
      b.disabled = true; var v = values(); v.action = action; if(extra) v.to = extra;
      return act(v).then(function(d){ b.disabled = false; if(!d) return null; errors(d); return d.ok ? d : null; });
    }
    function save(b){ return run(b, 'save').then(function(d){ if(!d) return null; it = d.item; if(open) open = it; dirty = false; return it; }); }

    var acts = el('div','nl-acts'), saveB = button('Save draft', 'ghost', function(){ save(saveB).then(function(ok){ if(ok) A.toast('Draft saved'); }); });
    var sendB = button('Send newsletter', '', function(){
      save(sendB).then(function(ok){
        if(!ok) return; var n = people(it.audience), days = Math.ceil(n / issues.per_day);
        if(!n){ A.toast('There is nobody to send this to yet.'); return; }
        question('Send to ' + count(n) + '?', '"' + it.subject + '" goes to ' + (it.audience ? 'subscribers in ' + LANG[it.audience] : 'all subscribers') + '. Emails that went out cannot be taken back.' +
          (days > 1 ? ' At most ' + issues.per_day + ' newsletter emails go out per day, so this takes about ' + days + ' days.' : ''), 'Send now', function(){ send(it); });
      });
    });
    var test = el('input'); test.type = 'email'; test.value = issues.test_to || ''; var tw = el('div','nl-test');
    field('nlTest', 'Send a test to', test); left.insertBefore(tw, test); tw.appendChild(test);
    var testB = button('Send test', 'ghost', function(){ run(testB, 'test', test.value.trim() || ' ').then(function(ok){ if(ok) A.toast('Test sent to ' + test.value.trim()); }); }); tw.appendChild(testB);
    if(issues.not_ready) sendB.disabled = testB.disabled = true;
    acts.appendChild(sendB); acts.appendChild(saveB); left.appendChild(acts);
    right.appendChild(f); grid.appendChild(left); grid.appendChild(right); t.appendChild(grid); preview(f, values()); if(!it.id) subject.focus();
  }

  // ---------- sending
  function progress(it, why){
    var t = $('issuesPane'), box = el('div','nl-info'), all = it.sent + it.failed + it.waiting, acts = el('div','nl-acts'), f = t.querySelector('iframe[data-id="' + it.id + '"]'), text;
    open = it; dirty = false;
    if(busy) text = 'Sending now. ' + it.sent + ' of ' + (all || people(it.audience)) + ' sent.';
    else if(it.status === 'sent') text = 'Sent to ' + count(it.sent) + (it.finished_at ? ' on ' + A.full(it.finished_at) : '') + '.';
    else if(it.status === 'stopped') text = 'Stopped. ' + it.sent + ' of ' + all + ' sent.';
    else if(it.problem) text = it.sent + ' of ' + all + ' sent, then it paused: ' + it.problem;
    else text = it.sent + ' of ' + all + ' sent. ' + (why === 'limit' ? 'Today\'s newsletter limit is reached. ' : '');
    if(!busy && it.status === 'sending') text += issues.automatic ? ' The rest goes out automatically over the next days.' : ' Come back tomorrow and press "Send the next part".';
    if(it.failed) text += ' ' + count(it.failed) + ' could not be reached because the address was refused.';
    var p = el('p',null,text); p.setAttribute('role','status'); box.appendChild(p);
    if(it.status !== 'sent' && all){ var bar = el('progress'); bar.max = all; bar.value = it.sent + it.failed; bar.setAttribute('aria-label','Sent'); box.appendChild(bar); }
    if(it.status === 'sending') acts.appendChild(button('Stop', 'ghost', function(){ act({action:'stop', id:it.id}).then(function(d){ if(!d) return; if(!d.ok){ A.toast(d.error); return; } if(!busy) progress(d.item); else A.toast('Stopping'); }); }));
    if(!busy && it.status === 'sending') acts.insertBefore(button('Send the next part', '', function(){ send(it); }), acts.firstChild);
    if(!busy && it.status === 'stopped') acts.appendChild(button('Continue sending', '', function(){ send(it); }));
    if(acts.firstChild) box.appendChild(acts);
    if(!f){ f = frame(); f.dataset.id = it.id; preview(f, it); t.textContent = ''; t.appendChild(top(it.subject)); t.appendChild(box); t.appendChild(f); }
    else t.replaceChild(box, t.querySelector('.nl-info'));
  }
  function send(it){
    if(busy) return; busy = true;
    function onScreen(){ return open && open.id === it.id; }
    function part(){
      return act({action:'send', id:it.id}).then(function(d){
        if(d && d.ok){
          it = d.item;
          if(d.why === 'more' && it.status === 'sending'){ if(onScreen()) progress(it); return part(); }
        }
        busy = false; if(!d) return;
        if(!d.ok) A.toast(d.error); else if(d.why === 'busy') A.toast('Another window or the daily job is sending it right now.');
        if(onScreen()){ if(it.status === 'draft') editor(it); else progress(it, d.why); }
        return loadIssues();
      });
    }
    progress(it);
    return part();
  }
  window.addEventListener('beforeunload', function(e){ if(dirty) e.preventDefault(); });
  function empty(title, text){ message($('newsTable'), title, text); panes(); }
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
  $('newsWrite').addEventListener('click', function(){ leave(function(){ pane = 'issues'; panes(); show({}); }); });
  $('newsRefresh').addEventListener('click', function(){ load().then(function(ok){ if(ok) A.toast('Updated'); }); });
  route();
})();
