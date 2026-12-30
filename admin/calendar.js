// The small bookings calendar on the dashboard: free calls booked on the website and on Cal.com. All times are Kigali time.
(function(){
  var A = window.zcAdmin, el = A.el, box = document.getElementById('calendar'), KIGALI = {timeZone:'Africa/Kigali'};
  var data = null, month = '', day = '', asked = 0;

  function fmt(d, o){ return new Date(d).toLocaleString(undefined, Object.assign({}, KIGALI, o)); }
  function dayOf(d){ return new Date(new Date(d).getTime() + 7200000).toISOString().slice(0,10); } // Kigali is always UTC+2
  function hour(d){ return fmt(d, {hour:'2-digit', minute:'2-digit'}); }
  function named(iso, o){ return fmt(iso + 'T12:00:00+02:00', o); }
  function button(cls, text, label, go){ var b = el('button', cls, text); b.type = 'button'; if(label) b.setAttribute('aria-label', label); b.addEventListener('click', go); return b; }
  function dot(it){ return el('i', it.source === 'cal' ? 'cal-c' : ''); }

  function load(want){
    var n = ++asked;
    return A.api('/api/admin/inquiries?view=calendar&month=' + (want || month)).then(function(r){
      if(n !== asked || r.status === 401) return; // a newer request is on its way
      if(!r.data.ok) throw new Error();
      if(want) day = '';
      data = r.data; month = data.month; render();
    }).catch(function(){ if(n === asked && (!data || want)) fail(); });
  }
  function fail(){ box.textContent = ''; box.appendChild(el('h2', null, 'Bookings')); box.appendChild(el('p', 'sub', 'The bookings could not be loaded.')); box.appendChild(button('btn ghost sm', 'Try again', '', function(){ load(); })); }
  function go(step, id){ var d = new Date(month + '-15T00:00:00Z'); d.setUTCMonth(d.getUTCMonth() + step); load(d.toISOString().slice(0,7)).then(function(){ var b = document.getElementById(id); if(b) b.focus(); }); }

  function render(){
    var had = box.contains(document.activeElement) && document.activeElement.id; // redrawn every minute: keep keyboard users where they were
    box.textContent = '';
    var top = el('div','cal-top'), h = el('h2', null, named(month + '-01', {month:'long', year:'numeric'})); h.setAttribute('aria-live','polite'); top.appendChild(h);
    var prev = button('icon-btn','‹','Previous month', function(){ go(-1, 'calPrev'); }), next = button('icon-btn','›','Next month', function(){ go(1, 'calNext'); });
    prev.id = 'calPrev'; next.id = 'calNext';
    if(month !== data.today.slice(0,7)) top.appendChild(button('btn ghost sm','Today','', function(){ load(data.today.slice(0,7)); }));
    top.appendChild(prev); top.appendChild(next); box.appendChild(top);

    var by = {}, grid = el('div','cal-grid'); data.items.forEach(function(it){ var k = dayOf(it.at); (by[k] = by[k] || []).push(it); });
    ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].forEach(function(s){ var c = el('span', null, s); c.setAttribute('aria-hidden','true'); grid.appendChild(c); });
    var first = new Date(month + '-01T00:00:00Z'), last = new Date(Date.UTC(first.getUTCFullYear(), first.getUTCMonth() + 1, 0)).getUTCDate();
    for(var i = (first.getUTCDay() + 6) % 7; i > 0; i--) grid.appendChild(el('div'));
    for(var d = 1; d <= last; d++) (function(iso, d){
      var got = by[iso] || [];
      var b = button('cal-day' + (got.length ? ' has' : '') + (iso === data.today ? ' today' : '') + (iso === day ? ' on' : ''), String(d),
        named(iso, {weekday:'long', day:'numeric', month:'long'}) + ', ' + (got.length || 'no') + ' booking' + (got.length === 1 ? '' : 's'), function(){ day = day === iso ? '' : iso; render(); });
      b.id = 'cal-' + iso; b.setAttribute('aria-pressed', iso === day ? 'true' : 'false');
      if(got.length){ var ds = el('div','cal-dots'); got.slice(0,3).forEach(function(it){ ds.appendChild(dot(it)); }); b.appendChild(ds); }
      grid.appendChild(b);
    })(month + '-' + (d < 10 ? '0' : '') + d, d);
    box.appendChild(grid);

    var list = el('div','cal-list'), items = day ? by[day] || [] : data.next;
    list.appendChild(el('h3', null, day ? named(day, {weekday:'long', day:'numeric', month:'long'}) : 'Next bookings'));
    if(!items.length) list.appendChild(el('p','sub', day ? 'No bookings on this day.' : 'No upcoming bookings.'));
    items.forEach(function(it){ item(list, it); });
    box.appendChild(list);
    foot();
    var back = had && document.getElementById(had); if(back) back.focus();
  }

  function item(list, it){
    var a = el('a','cal-item'), t = el('span');
    if(it.source === 'cal'){ a.href = it.url; a.target = '_blank'; a.rel = 'noopener'; } else a.href = '#' + it.ticket; // admin.js opens the ticket
    a.appendChild(dot(it)); t.appendChild(el('b', null, it.name));
    t.appendChild(el('small', null, (day ? '' : fmt(it.at, {weekday:'short', day:'numeric', month:'short'}) + ', ') + hour(it.at) + ' to ' + hour(it.end) + ' · ' + (it.source === 'cal' ? 'Cal.com' : 'Website') + (it.pending ? ' · to confirm in Cal.com' : '')));
    a.appendChild(t); list.appendChild(a);
    if(it.missing) list.appendChild(button('btn ghost sm cal-add','Add to Cal.com', 'Add the call with ' + it.name + ' to Cal.com', function(e){
      var b = e.currentTarget; b.disabled = true;
      A.api('/api/admin/inquiries', {method:'POST', body:{id:it.id, add_to_cal:true}}).then(function(r){
        A.toast(r.data.ok ? 'Added to Cal.com' : r.data.error || 'Not added'); b.disabled = false; if(r.data.ok) load();
      }).catch(function(){ b.disabled = false; A.toast('Network error'); });
    }));
  }

  function foot(){
    var p = el('p','cal-foot' + (data.problem ? ' bad' : '')), a = el('a', null, data.connected ? 'Open Integrations' : 'Connect Cal.com'); a.href = '/admin/integrations/#calcom';
    if(data.connected && !data.problem){ p.textContent = 'Kigali time. Blue is your website, green is Cal.com.'; box.appendChild(p); return; }
    p.appendChild(document.createTextNode(data.problem ? data.problem + '. Bookings made there are missing here. ' : 'Kigali time. ')); p.appendChild(a); box.appendChild(p);
  }

  window.zcCalendar = function(){ load(); };
})();
