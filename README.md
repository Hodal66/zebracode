# ZEBRACODE

Website for **ZEBRACODE**, a Kigali-based technology and digital solutions company.

- **Site:** static pages generated from data + templates (no framework, no client-side dependencies).
- **Inquiries:** every form posts to `/api/inquiries` (Vercel serverless function) and is stored in **Neon Postgres**.
- **Dashboard:** `/admin/` is a private, login-protected inbox for those inquiries (search, status, notes, CSV export).

## Structure

```
src/site.mjs            company facts (email, phone, WhatsApp, address, team, testimonials)
src/data/services.mjs   the services (one page each)
src/data/projects.mjs   portfolio (each item labelled product / concept / client)
src/data/courses.mjs    the 6 Academy courses
src/pages.mjs           page builders   |  src/templates.mjs  layout + components  |  src/ui.mjs  icons + visuals
scripts/build.mjs       generates every page, sitemap.xml and robots.txt into the repo root
scripts/check-links.mjs audits all links, anchors, assets, alt text, titles, descriptions
assets/                 site.css, site.js, wizard.js, previews/, og.png
api/ lib/ admin/        inquiry API, database/auth helpers, admin dashboard
```

The generated `index.html` files are committed, so Vercel serves them directly with no build step.

## Everyday tasks

```bash
npm install
node scripts/build.mjs          # regenerate pages after editing anything in src/
node scripts/check-links.mjs    # must report no problems before you push
node scripts/test-api.mjs       # contact form + admin API tests (in-memory, safe to run anywhere)
```

Vercel runs `check-links.mjs` and `test-api.mjs` on every deploy (`buildCommand` in `vercel.json`). If either fails, the deploy stops and the live site stays as it was.

- **Add an Insights article:** add an entry at the top of `POSTS` in `src/data/posts.mjs`, then rebuild. For its sharing image run `pip install fonttools brotli cairocffi pillow`, then `python3 scripts/make-og.py && node scripts/build.mjs`. Pages without an image fall back to `assets/og.png`.
- **Security headers:** the Content-Security-Policy lives in `vercel.json`. If you add an outside service (analytics, chat widget, new video host), add its domain there, or the browser will block it. The inline script hash covers `document.documentElement.classList.add('js')` only; keep other scripts in files.
- **Fonts** are self-hosted in `assets/fonts/` (SIL Open Font License, see the licence files there).

- **Edit a service / course / project:** change its entry in `src/data/`, rebuild, push.
- **Add a real testimonial:** add `{ quote, name, role, company }` to `testimonials` in `src/site.mjs`. The empty state disappears automatically. Only add feedback a client has approved.
- **Add a real client project:** add an entry with `kind: 'client'` in `src/data/projects.mjs`.
- **Change contact details:** `src/site.mjs`, then rebuild.

## Environment variables (Vercel → Project → Settings → Environment Variables)

| Name | Required | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | yes | Neon connection string (added by the Vercel ↔ Neon integration) |
| `SESSION_SECRET` | yes | 24+ random characters; signs the admin session cookie |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | yes | admin dashboard login |
| `RESEND_API_KEY` | no | email alert for every new inquiry |
| `NOTIFY_EMAIL` / `NOTIFY_FROM` | no | alert recipient / verified sender |

If the database is unreachable the forms fall back to opening the visitor's email app and say so; they never show a false success message.

## Deploy

Every push to `main` deploys on Vercel.

## Telling search engines about new pages

After a deploy, run `node scripts/indexnow.mjs` to submit every page to Bing (and other IndexNow engines), or pass paths to submit only those, e.g. `node scripts/indexnow.mjs /insights/new-post/`. The key file in the site root must stay published.
