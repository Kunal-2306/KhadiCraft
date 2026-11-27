# KhadiCraft by Goldy

> Pure. Handwoven. Timeless.

A full-featured e-commerce platform for handwoven Khadi textiles from Rampur Maniharan, Saharanpur, India.

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite 5, Tailwind CSS, Zustand, React Query |
| Backend API | Django 4.2, Django REST Framework, SimpleJWT |
| Database | PostgreSQL (production), SQLite (local dev) |
| Payments | Razorpay |
| AI Chatbot | Anthropic Claude |
| Auth | JWT (SimpleJWT) + Google OAuth |
| File storage | Local disk / AWS S3-compatible |
| Deployment | Vercel (frontend) + Render (backend) |

---

## Features

- Product catalogue with categories, fabric types, variants (size/colour)
- Khadi-to-order custom tailoring workflow
- Appointment booking system
- Wholesale buyer portal
- Role-based access: Customer, Tailor, Staff, Admin
- Full admin dashboard with analytics and reports
- Order tracking with PDF invoices
- OTP email verification
- Google OAuth login
- AI chatbot (Claude-powered)

---

## Project Structure

```
KhadiCraft/
│
├── frontend/                  React 18 / Vite SPA
│   ├── src/
│   │   ├── components/        Shared UI and layout components
│   │   ├── context/           Zustand stores (auth, cart)
│   │   ├── pages/             Route-level page components
│   │   │   ├── auth/          Login, Register, OTP, Reset Password
│   │   │   ├── account/       Customer dashboard, orders, profile
│   │   │   ├── admin/         Admin dashboard and management
│   │   │   └── tailor/        Tailor workspace
│   │   ├── services/          Axios API client (api.js)
│   │   └── styles/            Global CSS
│   ├── .env.example
│   ├── vercel.json            Vercel SPA routing config
│   └── vite.config.js
│
├── django_backend/            Django REST API (ACTIVE BACKEND)
│   ├── apps/
│   │   ├── authentication/    Custom user model, JWT, OTP, Google OAuth
│   │   ├── products/          Products, categories, fabric types, variants
│   │   ├── orders/            Order placement, tracking, invoices
│   │   ├── custom_orders/     Custom tailoring orders
│   │   ├── appointments/      Booking system
│   │   ├── payments/          Razorpay integration
│   │   ├── profiles/          Addresses, measurements, notifications
│   │   ├── wholesale/         Wholesale buyer portal
│   │   ├── inventory/         Stock management
│   │   ├── banners/           Homepage banners
│   │   ├── reviews/           Product reviews
│   │   ├── settings/          Site-wide settings
│   │   ├── chatbot/           Claude AI chatbot
│   │   ├── admin_panel/       Admin API endpoints
│   │   └── tailor/            Tailor API endpoints
│   ├── khadicraft/
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── api_urls.py
│   ├── Dockerfile
│   ├── Procfile               Render/Heroku start command
│   ├── render.yaml            Render.com deploy config
│   ├── requirements.txt
│   └── .env.example
│
├── backend/                   Laravel 11 (INACTIVE — not connected to frontend)
│
├── nginx/                     Nginx reverse proxy config (Docker only)
├── docker-compose.yml         Local Docker development
├── PROJECT_AUDIT.md           Full audit report
├── DEPLOYMENT.md              Step-by-step deployment guide
└── README.md
```

---

## Local Development

### Prerequisites

- Node.js 20+
- Python 3.11+
- Git

### Frontend

```bash
cd frontend
cp .env.example .env
# Set VITE_API_URL=http://localhost:8000/api
npm install
npm run dev
# → http://localhost:3000
```

### Django Backend

```bash
cd django_backend
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate # macOS / Linux
pip install -r requirements.txt
cp .env.example .env
# Edit .env (SQLite works out of the box)
python manage.py migrate
python manage.py create_admin   # admin@khadicraft.com / admin123
python manage.py runserver
# → http://localhost:8000
```

### All Services (Docker)

```bash
cp django_backend/.env.example django_backend/.env
cp frontend/.env.example frontend/.env
# Edit both .env files
docker compose up --build
# → http://localhost
```

---

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for full instructions covering:

- Render backend setup
- Vercel frontend setup
- PostgreSQL database
- Custom domain (DigitalPlat)
- Google OAuth setup
- Razorpay live keys
- S3 media storage

---

## Default Admin Credentials (Local Dev Only)

| Field | Value |
|-------|-------|
| Email | `admin@khadicraft.com` |
| Password | `admin123` |

**Change these immediately in production.**

---

## Environment Variables

See `frontend/.env.example` and `django_backend/.env.example` for all required variables.

---

*KhadiCraft by Goldy — Rampur Maniharan, Saharanpur, India*
