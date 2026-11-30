# Deploying Smart Expense Tracker

```
iPhone ──► <app>.vercel.app ──(/api/* forwarded)──► <api>.onrender.com ──► Supabase Postgres
            React files                              FastAPI (Docker)        database
```

The browser only ever talks to Vercel. Vercel forwards `/api/...` to Render, so the
login cookie is filed under the Vercel site and iPhone Safari sends it (no
third-party cookie). Secrets live in each service's dashboard, never in git.

---

## Step 7.1 — Database (Supabase) and API (Render)

### A. Supabase: the database

1. Sign up at supabase.com → **New project**.
   - Name: `smart-expense-tracker`
   - Database password: press **Generate**, save it in your password manager.
   - Region: **Central EU (Frankfurt, eu-central-1)**, the same city as the Render
     API, so every database query is a short hop.
2. When it's ready: **Connect** (top bar) → **Connection string** → pick
   **Session pooler** (not "Direct": that one is IPv6-only and Render can't reach it).
3. Copy the URI. It looks like
   `postgresql://postgres.<id>:[YOUR-DATABASE-PASSWORD]@aws-0-eu-central-1.pooler.supabase.com:5432/postgres`
4. Make two changes to it (in your password manager, not in a file in this repo):
   - put your database password in place of `[YOUR-DATABASE-PASSWORD]` (no brackets;
     if the password has `@ : / # ?` in it, reset it to letters and numbers only)
   - change the start `postgresql://` to `postgresql+psycopg://` (tells SQLAlchemy
     which driver to use, the same as your local `.env`)

You don't create any tables: the API runs `alembic upgrade head` every time it starts.

### B. Render: the API

1. Sign up at render.com with your GitHub account → **New** → **Web Service** →
   pick the `SmartExpenseTracker` repo.
2. Settings:
   - Name: `smart-expense-api`. If the name is taken, Render adds a few letters: the
     real address is printed in the deploy log ("Available at your primary URL").
     This app's is `https://smart-expense-api-0uvy.onrender.com`.
   - Region: **Frankfurt (EU Central)**
   - Branch: `main`
   - Root Directory: `backend`
   - Language: **Docker**
   - Compute: **Free ($0 / month)** (the form starts on a paid plan: change it)
3. **Environment Variables**: type each one by hand. Don't use "Add from .env": it
   would copy your laptop's settings (localhost database, laptop JWT key).

   | Key | Value |
   |---|---|
   | `DATABASE_URL` | the Supabase URL from A.4 |
   | `OPENAI_API_KEY` | your OpenAI key |
   | `JWT_SECRET_KEY` | leave empty and click **Generate** (a new key, not your laptop's) |
   | `COOKIE_SECURE` | `true` |
   | `COOKIE_PATH` | `/api/auth` |

   `CORS_ORIGINS` comes in step 7.2, once the Vercel address exists.
4. **Advanced**: Health Check Path `/health` (not the `/healthz` example);
   Dockerfile Path `./Dockerfile`; leave Docker Command empty. Pre-Deploy Command is
   a paid feature, which is why the Dockerfile runs the migrations itself.
5. **Create Web Service**. Watch the log: the Docker build, then
   `alembic.runtime.migration ... Running upgrade` lines, then `Application startup complete`.

### C. Check it

- `https://smart-expense-api-0uvy.onrender.com/health` → `{"status":"ok"}`
- `https://smart-expense-api-0uvy.onrender.com/docs` → the API docs page
- Supabase → **Table Editor** → the tables (`expenses`, `users`, ...) now exist.

Free-plan note: the API sleeps after 15 minutes without requests; the next request
wakes it in ~30–50 s.

---

## Step 7.2 — Frontend (Vercel) and the `/api` proxy

`frontend/vercel.json` holds two rules (Vercel serves real files first: the JS bundle,
icons and manifest; the rules only apply to addresses that aren't files):

1. `/api/:path*` → `https://smart-expense-api-0uvy.onrender.com/:path*`: the proxy.
   `/api/auth/refresh` reaches Render as `/auth/refresh`, and the reply (with the
   login cookie) comes back through Vercel, so the browser files the cookie under
   the Vercel site.
2. Everything else → `/index.html`: React Router invents addresses like `/insights`;
   without this, reloading one would be a Vercel 404.

If the Render address ever changes, update rule 1 and redeploy.

No CORS setting is needed: the page only ever calls its own site, so the browser
never runs a CORS check. `CORS_ORIGINS` on Render stays at its default
(localhost only), so other websites can't call the API from a browser.

### On Vercel

1. Import the `SmartExpenseTracker` repo as a new project.
2. Root Directory: `frontend` (Vite is detected: `npm run build`, output `dist`).
3. Environment variable: `VITE_API_URL` = `/api`. It's read at **build** time, so a
   change only takes effect after a redeploy.
4. Deploy, then open the `.vercel.app` address.

### Check it

- `https://<app>.vercel.app/api/health` → `{"status":"ok"}` (the proxy works)
- `https://<app>.vercel.app/insights`, then reload → the app, not a 404
- On the iPhone: log in, leave it for 20+ minutes, come back: still logged in
  (the refresh cookie works through the proxy). Needs an account first: step 7.3.

---

## Later steps

- **7.3** Your account in production (an invite code for the new database)
- **7.4** Rate limits, the OpenAI spending cap, usage logging
