# KhadiCraft — Project Audit Report

## 1. Existing Architecture (Pre-Audit)

```
KhadiCraft/
├── backend/           Laravel 11 / PHP 8.2 (Sanctum auth, full API)
├── django_backend/    Django 4.2 / Python 3.x (JWT auth, full API)
├── frontend/          React 18 / Vite (Axios, Zustand, Tailwind)
├── nginx/             Nginx reverse proxy config
└── docker-compose.yml
```

## 2. Active Backend Identified: **Django**

### Evidence

| Signal | Finding |
|--------|---------|
| `frontend/.env` | `VITE_API_URL=http://localhost:8000/api` — Django runs on 8000 |
| `api.js` response interceptor | Explicitly maps the Django `{ success, … }` envelope |
| Django `khadicraft/api_urls.py` | Exactly matches every endpoint in `api.js` |
| Laravel `.env` | `DB_CONNECTION=sqlite`, no Razorpay/Anthropic keys — clearly not production-ready |
| Laravel `Dockerfile` | Uses `php artisan serve` on port 10000 — development mode only |
| `docker-compose.yml` | Wired nginx to Laravel PHP-FPM (port 9000) — **contradicted** the actual runtime |

### Conclusion

Django is the production backend. Laravel is a parallel implementation that was never connected to the frontend. The Docker Compose file had a wiring error that pointed Nginx at the Laravel PHP-FPM container instead of Django.

## 3. Problems Found & Fixed

### Critical

| # | Problem | File | Fix Applied |
|---|---------|------|-------------|
| 1 | `docker-compose.yml` proxied to Laravel (port 9000) instead of Django (port 8000) | `docker-compose.yml` | Rewrote compose to use `django_backend` as the backend service |
| 2 | `nginx/nginx.conf` routed `/api` to PHP-FPM — wrong for Django | `nginx/nginx.conf` | Rewritten to `proxy_pass http://django` (Gunicorn HTTP) |
| 3 | `frontend/docker/nginx.conf` used `;` instead of `#` for comments — nginx would refuse to start | `frontend/docker/nginx.conf` | Fixed all comment characters |
| 4 | `django_backend/.env` not in `.gitignore` — would be committed to Git | `.gitignore` | Added `django_backend/.env` and related patterns |
| 5 | `django_backend/` had no `Dockerfile` — Docker Compose could not build it | `django_backend/Dockerfile` | Created |

### High

| # | Problem | File | Fix Applied |
|---|---------|------|-------------|
| 6 | `authStore.js` and `cartStore.js` were in the same file; every component imported `useCartStore` from `authStore.js` — build would break when stores were split | `src/context/authStore.js` | Split into two files; updated all 5 import sites |
| 7 | `adminAPI.updateProduct` and `updateBanner` used `?_method=PUT` — a Laravel convention, Django ignores it | `src/services/api.js` | Changed to `api.put(...)` with `multipart/form-data` |
| 8 | `adminAPI` had three duplicate keys: `updateCategory`, `deleteCategory`, `toggleCategory` — JavaScript silently uses only the last | `src/services/api.js` | Removed the duplicates |
| 9 | `adminAPI.updateSettings` called `PUT /admin/settings` but Django URL is `PUT /admin/settings/update` | `src/services/api.js` | Fixed URL |
| 10 | Build bundle was 1,141 kB (1 chunk) — slow first load | `vite.config.js` | Added `manualChunks` splitting; bundle now 506 kB + separately cached vendor chunks |

### Medium

| # | Problem | File | Fix Applied |
|---|---------|------|-------------|
| 11 | `vite.config.js` proxied `/storage` to Django — Django has no `/storage` route (Laravel convention) | `vite.config.js` | Replaced with `/media` proxy (Django media URL) |
| 12 | `frontend/Dockerfile` ARG was `VITE_API_BASE_URL` but `api.js` reads `VITE_API_URL` | `frontend/Dockerfile` | Fixed ARG/ENV names; added `VITE_GOOGLE_CLIENT_ID` ARG |
| 13 | `settings.py` did not add Render's `RENDER_EXTERNAL_HOSTNAME` to `ALLOWED_HOSTS` — would cause 400 Bad Request on Render | `settings.py` | Added auto-detection |
| 14 | No `CSRF_TRUSTED_ORIGINS` — Django would reject non-GET requests from Vercel/Render proxies | `settings.py` | Added, populated from `CORS_ALLOWED_ORIGINS` |
| 15 | No deployment config for Django on Render | — | Created `django_backend/render.yaml` |
| 16 | No React SPA routing config for Vercel | — | Created `frontend/vercel.json` |

### Low / Documentation

| # | Problem | Fix Applied |
|---|---------|-------------|
| 17 | No `.env.example` files anywhere | Created `frontend/.env.example` and `django_backend/.env.example` |
| 18 | Real Google Client ID in `frontend/.env` | Noted in audit; masked in `.env.example` |
| 19 | `venv/` directory and `khadicraft_db.sqlite3` not in `.gitignore` | Added |
| 20 | Build sourcemaps were enabled in production (3.9 MB .map files in dist/) | Disabled in `vite.config.js` |

## 4. What Was NOT Changed

- All Django business logic, models, views, serializers, URLs — **untouched**
- All React pages, components, styles — **untouched** (except import path fixes)
- All Laravel code — **untouched** (preserved; see Section 5)
- Database files and migrations — **untouched**
- Existing `.env` files — **untouched** (only `.env.example` files were added)

## 5. Laravel Backend Status

Laravel has a complete, parallel implementation of the same API. It was never connected to the React frontend (the frontend always pointed to Django's port 8000). Laravel is not needed for production.

**Recommendation:** Keep the `backend/` directory in the repository for now. If you confirm you have no need for it, it is safe to delete the entire `backend/` folder in a future cleanup commit.

Do not delete it until you have verified Django handles all your production traffic correctly.
