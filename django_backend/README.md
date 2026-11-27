# KhadiCraft Django Backend

Full REST API backend for KhadiCraft by Goldy — a handwoven khadi fabric and custom tailoring e-commerce platform.

Migrated from Laravel 11 + Sanctum → **Django 4.2 + DRF + SimpleJWT**.

---

## Stack

| Concern | Laravel (original) | Django (this project) |
|---------|-------------------|----------------------|
| Framework | Laravel 11 | Django 4.2 |
| Auth | Laravel Sanctum (opaque tokens) | SimpleJWT (access + refresh tokens) |
| ORM | Eloquent | Django ORM |
| API | Laravel Resource Controllers | Django REST Framework |
| Payments | Razorpay | Razorpay (same) |
| AI Chatbot | Anthropic Claude | Anthropic Claude (same) |
| PDF | DomPDF | ReportLab |
| DB | MySQL (default) | SQLite (dev) / PostgreSQL (prod) |

---

## Quick Start

```bash
cd django_backend

# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
copy .env.example .env
# Edit .env with your credentials

# 4. Run migrations
python manage.py migrate

# 5. Seed initial settings
python manage.py seed_settings

# 6. Create admin user
python manage.py create_admin --email admin@khadicraft.com --password Admin@123

# 7. Start development server
python manage.py runserver
```

API available at: `http://127.0.0.1:8000/api/`

Django Admin at: `http://127.0.0.1:8000/admin/`

---

## Authentication

Uses **JWT tokens** (not Sanctum opaque tokens).

```
POST /api/auth/register   → { tokens: { access, refresh }, user }
POST /api/auth/login      → { tokens: { access, refresh }, user }
POST /api/auth/logout     → { success: true }  (blacklists refresh token)
GET  /api/auth/me         → { user }
```

Include the access token in requests:
```
Authorization: Bearer <access_token>
```

Refresh tokens via:
```
POST /api/auth/token/refresh   body: { refresh: "..." }
```

---

## Project Structure

```
django_backend/
├── khadicraft/          # Project config (settings, urls, wsgi)
├── apps/
│   ├── authentication/  # Custom User model, JWT auth, OTP
│   ├── products/        # Products, Categories, FabricTypes, Variants
│   ├── orders/          # Standard orders, order items
│   ├── custom_orders/   # Custom tailoring orders, stages
│   ├── appointments/    # Booking system with time slots
│   ├── profiles/        # Addresses, MeasurementProfiles, Notifications
│   ├── payments/        # Razorpay integration
│   ├── wholesale/       # Wholesale buyers & quotes
│   ├── reviews/         # Product reviews (approval flow)
│   ├── inventory/       # InventoryLog model
│   ├── banners/         # Marketing banners
│   ├── settings/        # Key-value site settings
│   ├── chatbot/         # AI chatbot (KB + Claude fallback)
│   ├── tailor/          # Tailor-specific endpoints
│   └── admin_panel/     # All admin API endpoints
├── media/               # Uploaded files
├── requirements.txt
└── manage.py
```

---

## Key API Endpoints

### Public
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/products` | List products (filterable, paginated) |
| GET | `/api/products/<slug>` | Product detail |
| GET | `/api/categories` | All categories |
| GET | `/api/fabric-types` | Fabric types |
| GET | `/api/banners` | Active banners grouped by position |
| GET | `/api/reviews/<product_id>` | Approved product reviews |
| GET | `/api/settings/public` | Public site settings |
| POST | `/api/chatbot` | Chat with the AI assistant |
| POST | `/api/wholesale/apply` | Wholesale application |

### Customer (requires auth)
| Method | URL | Description |
|--------|-----|-------------|
| GET/POST | `/api/orders` | List / place orders |
| POST | `/api/orders/<id>/cancel` | Cancel order |
| GET | `/api/orders/<id>/invoice` | PDF invoice |
| GET/POST | `/api/custom-orders` | List / place custom orders |
| GET/POST | `/api/appointments` | List / book appointments |
| GET | `/api/appointments/slots?date=YYYY-MM-DD` | Available slots |
| GET/PUT | `/api/profile` | View / update profile |
| POST | `/api/payments/create-order` | Initiate Razorpay payment |
| POST | `/api/payments/verify` | Verify payment signature |

### Admin (`role: admin` or `staff`)
All prefixed with `/api/admin/`

Dashboard, Products CRUD, Categories, Orders management, Custom Orders management, Appointments, Users, Inventory, Wholesale, Reviews, Banners, Settings, Reports, Export CSV.

### Tailor (`role: tailor`)
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/tailor/dashboard` | Workload stats |
| GET | `/api/tailor/assigned-orders` | Assigned custom orders |
| PUT | `/api/tailor/orders/<id>/stage` | Advance order stage |

---

## User Roles

| Role | Access |
|------|--------|
| `customer` | Customer-facing endpoints |
| `tailor` | `/api/tailor/*` endpoints |
| `staff` | `/api/admin/*` endpoints (read + update) |
| `admin` | All `/api/admin/*` + role changes + settings |

---

## Environment Variables

See `.env.example` for the full list. Key ones:

```env
SECRET_KEY=...
DEBUG=True
DB_ENGINE=django.db.backends.sqlite3
RAZORPAY_KEY=rzp_test_xxx
RAZORPAY_SECRET=xxx
ANTHROPIC_API_KEY=sk-ant-xxx
EMAIL_HOST_USER=your@gmail.com
EMAIL_HOST_PASSWORD=app-password
```
