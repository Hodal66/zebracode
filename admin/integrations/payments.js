(function () {
  var Z = window.ZA, $ = Z.$, el = Z.el, URL_ = '/api/admin/payments', state = null;
  var KIND = { mobile_money: 'Mobile money', bank: 'Bank transfer', other: 'Other' };
  var HINT = {
    mobile_money: ['For example MTN MoMo.', 'Phone number or merchant code'],
    bank: ['The bank, for example Bank of Kigali.', 'Account number'],
    other: ['For example Cash at our office.', 'Number or code (optional)']
  };

  function use(r) { if (!r.ok) { Z.toast(r.error); return; } state = r; render(); }
  function load() { return Z.api(URL_).then(function (r) { if (r.ok) use(r); else { $('online').textContent = r.error; } }); }

  function render() {
    var o = state.online, box = $('online'); box.textContent = '';
    if (!o.connected) {
      box.appendChild(el('p', 'sub', o.unreadable ? 'The saved key can no longer be read, because the site’s SESSION_SECRET changed. Connect Flutterwave again.' : 'Not connected. Connect a Flutterwave account to take cards and mobile money.'));
      box.appendChild(Z.button('btn', 'Connect Flutterwave', connect));
    } else {
      var l = el('div', 'online-line'); l.appendChild(el('span', 'badge ' + (o.test ? 's-test' : 's-live'), o.test ? 'Test mode' : 'Connected')); l.appendChild(el('span', 'muted', 'Flutterwave key ending in ' + o.key_end)); box.appendChild(l);
      if (o.test) box.appendChild(el('p', 'sub', 'Customers do not see online payment while a test key is saved. You do, as long as you are signed in here: open a course with a fee and try a test payment. Then save the live key.'));
      ['card', 'momo'].forEach(function (k) {
        var c = Z.checkbox(k === 'card' ? 'Take cards' : 'Take mobile money (MoMo)', k, o[k]);
        c.input.addEventListener('change', function () {
          var v = { card: state.online.card, momo: state.online.momo }; v[k] = c.input.checked; c.input.disabled = true;
          Z.api(URL_, 'PATCH', v).then(function (r) { if (r.ok) { use(r); Z.toast('Saved'); } else { Z.toast(r.error); render(); } });
        });
        box.appendChild(c);
      });
      var f = el('div', 'form-foot'); f.appendChild(Z.button('btn ghost', 'Change keys', connect));
      f.appendChild(Z.button('btn ghost del', 'Disconnect', function () {
        Z.ask('Disconnect Flutterwave?', 'Customers can no longer pay online, and the saved key is deleted. Payments that are still pending can no longer be checked here.', 'Disconnect', function () { Z.api(URL_, 'DELETE', { gateway: true }).then(use); });
      })); box.appendChild(f);
    }
    var m = $('methods'); m.textContent = '';
    state.methods.forEach(function (x) {
      var r = el('div', 'method'), t = el('div'); t.appendChild(el('b', null, x.name));
      t.appendChild(el('span', 'muted', [KIND[x.kind], x.account_name, x.account_number].filter(Boolean).join(' · '))); r.appendChild(t);
      if (!x.visible) r.appendChild(el('span', 'badge s-hidden', 'Hidden'));
      var e = Z.button('btn ghost sm', 'Edit', function () { method(x); }); e.setAttribute('aria-label', 'Edit ' + x.name); r.appendChild(e); m.appendChild(r);
    });
  }

  function connect() {
    var on = state.online.connected;
    Z.drawer('Connect Flutterwave', '', function (b) {
      var f = Z.form(b, 'Check and save', function (v) { return Z.api(URL_, 'POST', { connect: { secret_key: v.secret_key.value, secret_hash: v.secret_hash.value } }); }, function (r) { use(r); Z.close(); Z.toast('Flutterwave is connected'); });
      f.appendChild(Z.field({ label: 'Secret key', name: 'secret_key', type: 'password', help: 'In Flutterwave under Settings, API keys. Start with the test key.' + (on ? ' Leave empty to keep the saved key.' : '') }));
      var h = Z.field({ label: 'Secret hash', name: 'secret_hash', help: 'A long random text that you make up. Enter the same one in Flutterwave under Settings, Webhooks.' + (on ? ' Leave empty to keep the saved one.' : '') }); h.input.autocomplete = 'off'; f.appendChild(h);
      var g = el('div', 'd-actions'); g.appendChild(Z.button('btn ghost sm', 'Generate', function () { var a = new Uint8Array(24); crypto.getRandomValues(a); h.input.value = Array.prototype.map.call(a, function (x) { return ('0' + x.toString(16)).slice(-2); }).join(''); }));
      g.appendChild(Z.button('btn ghost sm', 'Copy hash', function () { if (h.input.value) Z.copy(h.input.value, 'Hash'); })); f.appendChild(g);
      var u = Z.field({ label: 'Webhook URL', name: 'webhook', value: state.online.webhook_url, help: 'Enter this address in Flutterwave as the webhook URL, so payments are confirmed even if the customer closes the page.' }); u.input.readOnly = true;
      var c = el('div', 'copyline'); u.insertBefore(c, u.input); c.appendChild(u.input); c.appendChild(Z.button('btn ghost sm', 'Copy link', function () { Z.copy(state.online.webhook_url, 'Link'); })); f.appendChild(u);
      b.appendChild(el('p', 'help', 'The key and hash are stored encrypted and are never shown again.')); f.finish();
    });
  }

  function method(x) {
    Z.drawer(x ? x.name : 'New payment method', '', function (b) {
      var f = Z.form(b, 'Save', function (v) {
        var m = { kind: v.kind.value, name: v.name.value, account_name: v.account_name.value, account_number: v.account_number.value, instructions: v.instructions.value, visible: v.visible.checked };
        if (x) m.id = x.id; return Z.api(URL_, 'POST', { method: m });
      }, function (r) { use(r); Z.close(); Z.toast('Saved'); });
      x = x || null; var d = x || { kind: 'mobile_money', visible: true };
      var kind = Z.field({ label: 'Kind', name: 'kind', type: 'select', value: d.kind, options: Object.keys(KIND).map(function (k) { return [k, KIND[k]]; }) }); f.appendChild(kind);
      var name = Z.field({ label: 'Name', name: 'name', value: d.name, max: 60, help: ' ' }); f.appendChild(name);
      var an = Z.field({ label: 'Name on the account', name: 'account_name', value: d.account_name, max: 120 }); f.appendChild(an);
      var num = Z.field({ label: 'Number', name: 'account_number', value: d.account_number, max: 80 }); f.appendChild(num);
      f.appendChild(Z.field({ label: 'Instructions (optional)', name: 'instructions', type: 'textarea', value: d.instructions, max: 1000 }));
      function fit() { var h = HINT[kind.input.value]; name.help.textContent = 'As customers see it. ' + h[0]; num.querySelector('label').textContent = h[1]; an.querySelector('label').textContent = 'Name on the account' + (kind.input.value === 'other' ? ' (optional)' : ''); }
      kind.input.addEventListener('change', fit); fit();
      f.appendChild(Z.checkbox('Show it to customers', 'visible', d.visible)); f.finish();
      if (x) { var end = el('div', 'd-end'); end.appendChild(Z.button('btn ghost sm del', 'Delete', function () { Z.ask('Delete ' + x.name + '?', 'Customers will no longer see it. Payments already reported stay in your records.', 'Delete', function () { Z.api(URL_, 'DELETE', { method: x.id }).then(function (r) { use(r); if (r.ok) Z.close(); }); }); })); b.appendChild(end); }
    });
  }
  $('addMethod').addEventListener('click', function () { method(null); });
  load();
})();
