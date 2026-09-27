# Jalaram Computers

A professional e-commerce + IT-services platform for Jalaram Computers, built on
**Django 5.2 + PostgreSQL**. No Node.js, no build step — clean Django templates,
one stylesheet, and small vanilla ES modules.

## Features

- **Storefront** — home (animated hero carousel + stacked sections), shop with
  live filters/sort/search, product detail, cart, checkout (GST + delivery),
  order confirmation, account (session auth + order history).
- **Services** — services overview, online service booking, contact form.
- **Admin** — full branded Django admin at `/admin`: products, promo codes,
  orders (status workflow + printable GST invoices), repairs, bookings,
  customers, queries, store settings, hero slides, newsletter, and a GST
  billing tool.
- **Production-ready** — WhiteNoise static serving, security headers, error
  pages, server-authoritative order IDs.

## Quick start (local)

```powershell
pip install -r requirements.txt
copy .env.example .env          # then edit DB credentials if needed
python manage.py migrate
python manage.py ensure_admin   # creates jcowner / admin123 (local default)
python manage.py runserver
```

Open http://localhost:8000 · Admin → http://localhost:8000/admin

> No products are pre-seeded. Add your catalogue through the admin — products
> appear on the storefront immediately.

**No PostgreSQL handy?** Run against SQLite for a quick spin:

```powershell
$env:USE_SQLITE="true"; python manage.py migrate; python manage.py ensure_admin; python manage.py runserver
```

## Configuration (`.env`)

| Variable | Purpose |
| --- | --- |
| `DEBUG` | `true` for dev, `false` in production |
| `DJANGO_SECRET_KEY` | **set a long random value in production** |
| `ALLOWED_HOSTS` | comma-separated hostnames |
| `POSTGRES_*` / `DATABASE_URL` | database connection |
| `ADMIN_EMAIL` | email treated as staff for the storefront API |
| `SMTP_*`, `MAIL_FROM` | newsletter email (optional) |
| `CSRF_TRUSTED_ORIGINS` | comma-separated https origins (production) |

## Vercel + Supabase deploy

The app runs on Vercel as a Python (WSGI) serverless function — see
`vercel.json` and `api/index.py`. `/assets/*` is served directly as static
files by Vercel's CDN (see `vercel.json` routes), bypassing Django/WhiteNoise
entirely for those requests. Supabase provides the Postgres database.

**Important serverless constraints:**
- The filesystem is read-only at request time, so `CLOUDINARY_URL` is
  **required** — there's no local-disk fallback for uploads like on a VM.
- There's no long-running process to run `migrate`/`ensure_admin` on deploy
  (unlike Railway's start script). Run those manually against the Supabase
  database instead (see step 5).
- Use Supabase's **pooled** connection string (port 6543), not the direct one
  — each function invocation opens a fresh DB connection, and Postgres has a
  low direct-connection limit.

### Steps

1. **Create a Supabase project** at [supabase.com](https://supabase.com) → note the database password you set.
2. **Get the connection string** — Project Settings → Database → Connection string → **Transaction** pooler mode, port `6543`. It looks like:
   ```
   postgresql://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:6543/postgres?pgbouncer=true
   ```
3. **New project** on [Vercel](https://vercel.com) → **Import** this repo → framework preset **Other** (Vercel will use `vercel.json`).
4. **Set environment variables** — Project → Settings → Environment Variables. See [`.env.vercel.example`](.env.vercel.example) for the full list; required ones:

   | Variable | Value |
   | --- | --- |
   | `DATABASE_URL` | the Supabase pooled connection string from step 2 |
   | `DEBUG` | `false` |
   | `DJANGO_SECRET_KEY` | long random string (50+ chars) |
   | `CLOUDINARY_URL` | from your Cloudinary dashboard — required, see above |

   Vercel auto-sets `VERCEL_URL`, which `config/settings.py` adds to `ALLOWED_HOSTS`/`CSRF_TRUSTED_ORIGINS` automatically.

5. **Run migrations + create admin** — from your machine, pointed at Supabase:
   ```bash
   pip install -r requirements.txt
   $env:DATABASE_URL="<the Supabase pooled connection string>"   # PowerShell; use export on bash
   python manage.py migrate
   python manage.py ensure_admin --username jcowner --password 'your-password'
   ```
   Re-run `migrate` this way after any deploy that adds new migrations.
6. **Deploy** — push to `main` (or click Deploy in the Vercel dashboard).

Open the generated `*.vercel.app` URL, or your custom domain once attached. Admin → `/admin`.

## Google Sign-In (customer accounts)

Customers can sign up or sign in with Google on `/account`. Admin login at `/admin/` stays username/password only.

1. Open [Google Cloud Console](https://console.cloud.google.com/) → create or select a project.
2. **APIs & Services → OAuth consent screen** — choose **External**, fill app name (e.g. Jalaram Computers), support email, and add your domain under authorized domains if prompted. Add scopes: `email`, `profile`, `openid` (defaults for Sign in with Google).
3. **APIs & Services → Credentials → Create credentials → OAuth client ID** — type **Web application**.
4. **Authorized JavaScript origins** (add every URL users visit):
   - `http://localhost:8000` (local dev)
   - `https://www.jalaramcomputers.com`
   - `https://jalaramcomputers.com`
   - Your Vercel URL, e.g. `https://your-app.vercel.app`
5. **Authorized redirect URIs** (required for mobile sign-in):
   - `http://localhost:8000/account/google/callback/`
   - `https://www.jalaramcomputers.com/account/google/callback/`
   - `https://jalaramcomputers.com/account/google/callback/`
6. Copy the **Client ID** and **Client secret** from the same OAuth client page.
7. Set environment variables:
   - `GOOGLE_OAUTH_CLIENT_ID` — ends in `.apps.googleusercontent.com`
   - `GOOGLE_OAUTH_CLIENT_SECRET` — from Google Cloud Credentials (required for sign-in)
   - Local: add both to `.env`
   - Vercel: add both under Settings → Environment Variables and redeploy
8. **Publish the app** (Audience → Publish app) so any Google user can sign in.

If either Google variable is missing, email/password auth still works; the Google button is hidden.

**How sign-in works:** clicking **Continue with Google** sends the user to Google in the **same tab** (no popup). After they approve, they return to your site and are logged in.

**Live checklist:** JavaScript origins + redirect URIs must include every domain customers use (`www` and apex). Redirect URI: `/account/google/callback/`

## Production deploy (generic)

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py ensure_admin --username jcowner --password '<strong>'
gunicorn config.wsgi:application
```

Set `DEBUG=false`, a real `DJANGO_SECRET_KEY`, and `ALLOWED_HOSTS`. With
`DEBUG=false` the app enables HTTPS redirect, secure cookies and HSTS, and
WhiteNoise serves the compressed static files. Verify with
`python manage.py check --deploy`.

## Project layout

```
config/        Django project (settings, urls, wsgi/asgi)
shop/          app — models, page views, JSON API (api_views), admin
templates/     base + partials + pages + admin
public/assets/ app.css, ES modules (api/cart/shop/product/checkout/…), images
```

## Stack

- Django 5.2 · PostgreSQL · WhiteNoise · Gunicorn
- Vanilla ES-module JavaScript (no framework, no bundler)
- One design-system stylesheet (`public/assets/css/app.css`)
