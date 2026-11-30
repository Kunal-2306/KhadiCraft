# KhadiCraft — Deployment Guide

## Architecture
postgresql://khadicraft_db_user:1wTjDzQFbaj9fnwoYI574Y0tUDmb0Mxe@dpg-dc6rb8ff3r2c73cq59c0-a/khadicraft_db
```
Browser
  │
  ├── frontend (Vercel / Antideploy)
  │     React 18 + Vite SPA
  │     Build: npm run build  →  dist/
  │
  └── backend (Render)
        Django 4.2 REST API
        Start: gunicorn khadicraft.wsgi:application
        DB: PostgreSQL (Render managed)
```

---

## Part 1 — Deploy the Django Backend to Render

### Step 1: Create a Render account
Go to https://render.com and sign up (free tier is enough to start).

### Step 2: Create a PostgreSQL database

1. In the Render dashboard, click **New → PostgreSQL**.
2. Name it `khadicraft-db`, choose the free plan.
3. After it creates, copy the **Internal Database URL** (starts with `postgres://`).

### Step 3: Create a Web Service

1. Click **New → Web Service**.
2. Connect your GitHub repository.
3. Set the **Root Directory** to `django_backend`.
4. Configure:

   | Field | Value |
   |-------|-------|
   | Runtime | Python 3 |
   | Build Command | `pip install -r requirements.txt && python manage.py collectstatic --no-input` |
   | Start Command | `gunicorn khadicraft.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120` |
   | Instance Type | Free |

### Step 4: Set Environment Variables on Render

In **Environment → Environment Variables**, add:

| Key | Value |
|-----|-------|
| `DEBUG` | `False` |
| `SECRET_KEY` | Generate a random 50-character string (use https://djecrety.ir) |
| `DATABASE_URL` | Paste the Internal Database URL from Step 2 |
| `ALLOWED_HOSTS` | `.onrender.com,your-custom-domain.com` |
| `CORS_ALLOWED_ORIGINS` | `https://your-frontend.vercel.app,https://your-custom-domain.com` |
| `EMAIL_BACKEND` | `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST_USER` | your Gmail address |
| `EMAIL_HOST_PASSWORD` | your Gmail App Password (not your login password) |
| `DEFAULT_FROM_EMAIL` | `KhadiCraft <your@gmail.com>` |
| `RAZORPAY_KEY` | your Razorpay live key |
| `RAZORPAY_SECRET` | your Razorpay secret |
| `ANTHROPIC_API_KEY` | your Anthropic key |

> **Gmail App Password:** Go to myaccount.google.com → Security → 2-Step Verification → App passwords.

### Step 5: First deploy

Render will automatically run migrations via the `render.yaml` file (or the start command). After deploy, your backend URL will be `https://khadicraft-backend.onrender.com`.

### Step 6: Create the first admin user

In the Render dashboard → your web service → **Shell**:

```bash
python manage.py create_admin
```

(This runs the custom management command in `apps/authentication/management/commands/create_admin.py`.)

Or use the Django admin at `https://your-backend.onrender.com/admin`.

---

## Part 2 — Deploy the Frontend to Vercel

### Option A: Vercel (recommended)

1. Go to https://vercel.com and sign in with GitHub.
2. Click **Add New → Project** and import your repository.
3. Set the **Root Directory** to `frontend`.
4. Vercel auto-detects Vite. Confirm:
   - Build Command: `npm run build`
   - Output Directory: `dist`
5. Add **Environment Variables**:

   | Key | Value |
   |-----|-------|
   | `VITE_API_URL` | `https://khadicraft-backend.onrender.com/api` |
   | `VITE_GOOGLE_CLIENT_ID` | your Google OAuth Client ID |

6. Click **Deploy**.

The `frontend/vercel.json` already handles React Router SPA routing (all paths serve `index.html`).

### Option B: Antideploy

1. Create an account at https://antideploy.com.
2. Connect your repository and set Root Directory to `frontend`.
3. Build Command: `npm run build`
4. Output Directory: `dist`
5. Set the same environment variables as Vercel above.

---

## Part 3 — Connect Your Custom Domain (DigitalPlat)

### Frontend domain (e.g. www.khadicraft.in)

1. In Vercel/Antideploy, go to your project → **Domains** → Add `www.khadicraft.in`.
2. Vercel will show you a CNAME record to add.
3. Log in to DigitalPlat DNS, add:
   ```
   Type:  CNAME
   Name:  www
   Value: cname.vercel-dns.com   (or what Vercel shows you)
   TTL:   Auto
   ```
4. For the apex domain (`khadicraft.in`), add an A record:
   ```
   Type:  A
   Name:  @
   Value: 76.76.21.21   (Vercel's IP — verify in Vercel docs)
   ```

### Backend domain (e.g. api.khadicraft.in)

1. In Render → your web service → **Custom Domains** → Add `api.khadicraft.in`.
2. Render shows a CNAME target.
3. In DigitalPlat DNS, add:
   ```
   Type:  CNAME
   Name:  api
   Value: <what Render shows>
   ```
4. Update your frontend `VITE_API_URL` to `https://api.khadicraft.in/api`.

### HTTPS

Both Vercel and Render provision free Let's Encrypt SSL certificates automatically once DNS propagates (usually within 10 minutes to 1 hour).

---

## Part 4 — Update CORS After Deployment

Once your frontend domain is confirmed, update the backend env var:

```
CORS_ALLOWED_ORIGINS=https://www.khadicraft.in,https://khadicraft.in
```

Also update Django `ALLOWED_HOSTS`:
```
ALLOWED_HOSTS=api.khadicraft.in,.onrender.com
```

Redeploy the backend after changing environment variables.

---

## Part 5 — Media File Storage (Production)

The default configuration stores uploaded files (product images, banners) on the local disk. On Render's free plan, the filesystem is **ephemeral** — files are lost on each redeploy.

For persistent media storage, use an S3-compatible bucket:

1. Create a bucket on AWS S3, Cloudflare R2, or Backblaze B2.
2. Add these environment variables to Render:

   ```
   AWS_ACCESS_KEY_ID=your-key
   AWS_SECRET_ACCESS_KEY=your-secret
   AWS_ENDPOINT_URL_S3=https://s3.amazonaws.com   (or your provider's endpoint)
   AWS_REGION=ap-southeast-1
   BUCKET_NAME=your-bucket-name
   ```

The `settings.py` auto-detects these and switches to S3 storage when they are set.

---

## Part 6 — Google OAuth Setup

1. Go to https://console.cloud.google.com → APIs & Services → Credentials.
2. Open your OAuth 2.0 Client ID.
3. Under **Authorized JavaScript origins**, add:
   - `http://localhost:3000` (local dev)
   - `https://www.khadicraft.in` (production)
4. Under **Authorized redirect URIs**, add the same origins.
5. Save and copy the Client ID to `VITE_GOOGLE_CLIENT_ID`.

---

## Part 7 — Production Verification Checklist

After deployment, verify:

- [ ] `https://www.khadicraft.in` loads the homepage
- [ ] `https://api.khadicraft.in/api/products` returns JSON
- [ ] User can register (OTP email arrives)
- [ ] User can log in and log out
- [ ] Product listing and product detail pages work
- [ ] Add to cart works
- [ ] Checkout and Razorpay payment flow works
- [ ] Admin login at `/admin` works
- [ ] Admin can create products, categories, banners
- [ ] No `localhost` URLs appear in browser network requests
- [ ] HTTPS padlock shows on all pages

---

## Local Development

### Frontend

```bash
cd frontend
cp .env.example .env
# Edit .env: set VITE_API_URL=http://localhost:8000/api
npm install
npm run dev
# Runs on http://localhost:3000
```

### Django Backend

```bash
cd django_backend
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS/Linux
pip install -r requirements.txt
cp .env.example .env
# Edit .env as needed (SQLite works for local dev)
python manage.py migrate
python manage.py create_admin  # creates admin@khadicraft.com / admin123
python manage.py runserver     # Runs on http://localhost:8000
```

### Docker (all services together)

```bash
# Copy and configure both env files first
cp django_backend/.env.example django_backend/.env
cp frontend/.env.example frontend/.env

docker compose up --build
# App runs on http://localhost:80
```
