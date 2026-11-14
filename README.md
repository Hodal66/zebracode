# ZEBRACODE

Website for **ZEBRACODE**, a Kigali-based technology and digital solutions company.

- **Site:** 35 static pages generated from data + templates (no framework, no client-side dependencies).
- **Inquiries:** every form posts to `/api/inquiries` (Vercel serverless function) and is stored in **Neon Postgres**.
- **Dashboard:** `/admin/` is a private, login-protected inbox for those inquiries (search, status, notes, CSV export).

## Structure

```
src/site.mjs            company facts (email, phone, WhatsApp, address, team, testimonials)
src/data/services.mjs   the 12 services (one page each)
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
```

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
