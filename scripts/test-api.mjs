// API smoke tests: contact form, spam protection, rate limit, admin login, session and logout.
// Runs against the in-memory store, so it never touches the real database or sends email.
// Vercel runs it on every deploy (see buildCommand in vercel.json); a failure stops the deploy.
process.env.INQUIRY_STORE = 'memory';
process.env.RESEND_API_KEY = '';
process.env.SESSION_SECRET = 'test-secret-0123456789abcdefghij';
process.env.ADMIN_EMAIL = 'admin@example.test';
process.env.ADMIN_PASSWORD = 'correct horse battery';

const { default: inquiries } = await import('../api/inquiries.js');
const { default: login } = await import('../api/admin/login.js');
const { default: logout } = await import('../api/admin/logout.js');
const { default: adminInquiries } = await import('../api/admin/inquiries.js');

let failed = 0, passed = 0;
const check = (name, cond, extra = '') => { if (cond) passed++; else { failed++; console.error(`FAIL ${name} ${extra}`); } };

let ipCounter = 0;
function call(handler, { method = 'POST', body, headers = {}, query = {}, ip } = {}) {
  const req = {
    method, body, query,
    headers: { 'content-type': 'application/json', host: 'zebracode.app', 'user-agent': 'test', 'x-forwarded-for': ip || `10.0.0.${++ipCounter}`, ...headers },
    socket: {},
  };
  return new Promise((resolve) => {
    const out = { status: 200, headers: {}, body: null };
    const res = {
      setHeader: (k, v) => { out.headers[k.toLowerCase()] = v; },
      getHeader: (k) => out.headers[k.toLowerCase()],
      status: (c) => { out.status = c; return res; },
      json: (o) => { out.body = o; resolve(out); return res; },
      send: (o) => { out.body = o; resolve(out); return res; },
      end: (o) => { out.body = o; resolve(out); return res; },
    };
    Promise.resolve(handler(req, res)).catch((e) => { out.status = 'threw'; out.body = e.message; resolve(out); });
  });
}

const good = { source: 'contact', name: 'Test Visitor', email: 'visitor@example.test', message: 'Hello, I would like a website for my shop.' };

// contact form
let r = await call(inquiries, { body: good });
check('valid enquiry is saved (201)', r.status === 201 && r.body.ok && r.body.id, JSON.stringify(r));
r = await call(inquiries, { body: { ...good, email: 'not-an-email' } });
check('invalid email is rejected (422)', r.status === 422 && r.body.errors?.email);
r = await call(inquiries, { body: { ...good, name: '' } });
check('missing name is rejected (422)', r.status === 422 && r.body.errors?.name);
r = await call(inquiries, { body: { ...good, message: 'short' } });
check('too-short message is rejected (422)', r.status === 422 && r.body.errors?.message);
r = await call(inquiries, { body: { source: 'quote', name: 'Q', email: 'q@example.test' } });
check('quote without project type is rejected (422)', r.status === 422 && r.body.errors?.project_type);
r = await call(inquiries, { body: { source: 'quote', name: 'Q', email: 'q@example.test', project_type: 'Website' } });
check('quote with project type is saved (201)', r.status === 201);
r = await call(inquiries, { method: 'GET' });
check('GET is not allowed (405)', r.status === 405);
r = await call(inquiries, { body: good, headers: { origin: 'https://evil.example' } });
check('cross-site post is refused (400)', r.status === 400);
r = await call(inquiries, { body: good, headers: { 'content-type': 'text/plain' } });
check('non-JSON post is refused (400)', r.status === 400);
r = await call(inquiries, { body: good, headers: { origin: 'https://zebracode.app' } });
check('same-site post with Origin header is accepted', r.status === 201, JSON.stringify(r));

// honeypot: pretends success, saves nothing
const before = (await listCount());
r = await call(inquiries, { body: { ...good, website: 'http://spam.example' } });
check('honeypot fakes success', r.status === 200 && r.body.ok);
check('honeypot saves nothing', (await listCount()) === before);

// rate limit: 5 per 10 minutes per visitor
const ip = '10.9.9.9';
for (let i = 0; i < 5; i++) await call(inquiries, { body: good, ip });
r = await call(inquiries, { body: good, ip });
check('6th enquiry in 10 minutes is rate-limited (429)', r.status === 429, JSON.stringify(r));

// admin
r = await call(adminInquiries, { method: 'GET' });
check('admin list needs sign-in (401)', r.status === 401);
r = await call(login, { body: { email: 'admin@example.test', password: 'wrong' } });
check('wrong password is refused (401)', r.status === 401);
r = await call(login, { body: { email: 'ADMIN@example.test ', password: 'correct horse battery' } });
const cookie = String(r.headers['set-cookie'] || '');
check('correct login sets an HttpOnly session cookie', r.status === 200 && /HttpOnly/i.test(cookie), JSON.stringify(r));
const session = cookie.split(';')[0];
r = await call(adminInquiries, { method: 'GET', headers: { cookie: session } });
check('signed-in admin can list enquiries', r.status === 200 && Array.isArray(r.body.items) && r.body.items.length >= 3, JSON.stringify(r).slice(0, 200));
check('hashed IP is never sent to the browser', r.body.items?.every((i) => !('ip_hash' in i)));
const id = r.body.items?.[0]?.id;
r = await call(adminInquiries, { method: 'PATCH', headers: { cookie: session }, body: { id, status: 'in_progress', notes: 'Called back' } });
check('admin can update status and notes', r.status === 200 && r.body.item?.status === 'in_progress', JSON.stringify(r));
r = await call(adminInquiries, { method: 'PATCH', headers: { cookie: session }, body: { id, status: 'bogus' } });
check('invalid status is rejected (422)', r.status === 422);
r = await call(adminInquiries, { method: 'GET', headers: { cookie: session.replace(/.$/, (c) => (c === 'A' ? 'B' : 'A')) } });
check('tampered session cookie is refused (401)', r.status === 401);
r = await call(logout, { method: 'POST', headers: { cookie: session } });
check('logout clears the cookie', /Max-Age=0|Expires=Thu, 01 Jan 1970/i.test(String(r.headers['set-cookie'] || '')), JSON.stringify(r.headers));

async function listCount() {
  const { listInquiries } = await import('../lib/db.js');
  return (await listInquiries({ limit: 1000 })).length;
}

console.log(`API tests: ${passed} passed, ${failed} failed`);
if (failed) process.exit(1);
