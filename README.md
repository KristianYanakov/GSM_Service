# GSM Service — Online Store & Phone Repair Platform

A full-stack e-commerce and service platform for a real-world GSM shop selling smartphones and accessories alongside in-store phone repair services. Built with a **Django REST Framework + PostgreSQL** backend and a **Next.js (App Router) + TypeScript** frontend, designed around guest cash/card-on-delivery checkout via Econt, strong server-side data integrity, and defense-in-depth security.

> **Status:** Beta — core storefront, repair catalog, guest checkout, order tracking, admin workflows, security hardening, and automated backend tests are implemented. Pre-production deployment & Econt API integration are next.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.13, Django 6.1, Django REST Framework 3.18 |
| **Database** | PostgreSQL |
| **Backend Security & Validation** | `django-axes`, `django-cors-headers`, `django-environ`, `phonenumbers`, Pillow |
| **Frontend** | Next.js 16 (App Router), React 19, TypeScript |
| **Styling & UI** | Tailwind CSS v4, shadcn/ui (`@base-ui/react`), Lucide Icons, Sonner |
| **Maps** | Leaflet + React Leaflet (OpenStreetMap) |
| **Package Manager** | `npm` |
| **Shipping / Payment** | Econt cash/card-on-delivery flow |

---

## Features

### Online Store
- Server-side paginated and sortable product catalog (`?category=`, `?type=phone|accessory`, `?ordering=price|-price|-created_at`, `?page=`)
- Product detail pages with multi-image galleries, stock indicators, specs, and related items
- Persistent guest cart (`localStorage`) with **live backend revalidation** (`?ids=`) on `/cart` and `/checkout` to catch price changes, stock drops, or deactivated items before ordering
- Frictionless guest checkout (no account required) with Bulgarian/international phone validation (`phonenumbers` → E.164 normalization)
- Non-guessable UUIDv4 order confirmation & status tracking page (`/order/<uuid>`)

### Repair Services
- Active repair services grouped by category with starting prices, turnaround times, 4-step workflow, and FAQ

### Shop Location & Gallery
- Interactive Leaflet/OpenStreetMap store map, working hours, directions link, shop overview, and photo lightbox gallery — all managed from Django Admin

### Admin (Django Admin)
- Full CMS for products, categories, inline product galleries (with single-primary-image enforcement), services, shop locations, gallery images, and singleton `ShopInfo`
- Order management with search by UUID/tracking/customer, inline `OrderItem` editing with read-only snapshotted prices, and enforced status transitions

---

## Architecture & Security Highlights

- **Fail-closed defaults:** `wsgi.py` and `asgi.py` default to `config.settings.prod` (`DEBUG = False` hard-locked). DRF defaults to `IsAdminUser`, with public endpoints explicitly opting into `AllowAny`.
- **Proxy-aware rate limiting:** Checkout (`POST /api/orders/`) and order lookup (`GET /api/orders/<uuid>/`) are throttled with DRF's `NUM_PROXIES` configured via `DRF_NUM_PROXIES` so spoofed `X-Forwarded-For` headers cannot bypass rate limits.
- **Inventory & order integrity:**
  - Transactional checkout (`apps/orders/services.py`) uses `transaction.atomic()` + `select_for_update()` to prevent overselling under concurrent requests.
  - Server-side caps on quantity per item, distinct items per order, duplicate product rejection, and a `cancel_stale_orders` management command to auto-cancel unconfirmed `pending` orders and restore stock.
  - `OrderItem.price_at_purchase` is snapshotted at purchase time and `Order.total_price` is computed server-side.
  - Explicit `Order.ALLOWED_TRANSITIONS` state machine and `OrderItem.clean()` stock checks prevent invalid status rollbacks or negative stock in Admin.
- **Privacy & PII minimization:** Public `GET /api/orders/<uuid>/` returns only masked customer info (`Ivan P.`, `•••••••567`, generic delivery summary) and omits email, home street address, and notes. Analytics redacts `/order/<uuid>` paths, and `Referrer-Policy: strict-origin-when-cross-origin` prevents UUID leakage to external links.
- **Admin & frontend hardening:** Configurable `DJANGO_ADMIN_URL`, `django-axes` brute-force login lockout (proxy-aware), 5 MB image upload validator, and Next.js security headers (`Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Permissions-Policy`, HSTS in production).
- **Performance:** N+1-free product listing queries (verified with `assertNumQueries(3)`), deterministic `Meta.ordering` across all models, and Next.js `revalidate` caching on read-only endpoints while keeping orders and cart revalidation strictly `no-store`.

---

## Project Structure

```text
GSM_Service/
├── backend/
│   ├── config/
│   │   ├── settings/
│   │   │   ├── base.py          # Shared settings (DRF, CORS, Axes, DB, i18n)
│   │   │   ├── dev.py           # Local development overrides
│   │   │   └── prod.py          # Hardened production settings (HTTPS, HSTS, SMTP, logging)
│   │   ├── urls.py
│   │   ├── wsgi.py              # Defaults to config.settings.prod
│   │   └── asgi.py              # Defaults to config.settings.prod
│   ├── apps/
│   │   ├── catalog/             # Categories, Products, ProductImages, pagination/sorting API
│   │   ├── orders/              # Orders, OrderItems, services.py, management commands, tests
│   │   ├── services/            # Repair categories & services
│   │   ├── shop_info/           # Locations, GalleryImages, singleton ShopInfo
│   │   └── core/                # Shared TimeStampedModel & image validators
│   ├── requirements/
│   │   └── base.txt
│   ├── manage.py
│   └── .env.example
│
└── frontend/
    ├── app/                     # Next.js App Router pages (home, store, services, location, cart, checkout, order)
    ├── components/              # Feature components, cart provider, SafeAnalytics, shadcn/ui primitives
    ├── lib/
    │   ├── api/                 # Typed fetch client + per-app API modules
    │   ├── products.ts          # Product/category types & API adapters
    │   ├── services.ts          # Service types, adapters & FAQs
    │   └── site.ts              # Site metadata & formatting helpers
    ├── next.config.mjs          # Security headers (CSP, HSTS, etc.) & image config
    ├── package.json
    └── .env.local.sample
```

---

## Local Development Setup

### Prerequisites
- Python 3.11+ (3.13 recommended)
- PostgreSQL 15+
- Node.js 20+ and `npm`

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements/base.txt
cp .env.example .env
```

Fill in `backend/.env` (generate a secret key with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`):

| Variable | Description |
|---|---|
| `DJANGO_SECRET_KEY` | Secret key for cryptographic signing |
| `DJANGO_DEBUG` | Used only by `dev.py` (`prod.py` always forces `False`) |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated allowed hosts (e.g. `localhost,127.0.0.1`) |
| `DJANGO_ADMIN_URL` | Admin URL path (`admin/` in dev; randomize in prod) |
| `DRF_NUM_PROXIES` | Trusted reverse proxies (`0` locally, `1` behind nginx) |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL connection settings |
| `CORS_ALLOWED_ORIGINS` | Allowed frontend origins (e.g. `http://localhost:3000`) |
| `CSRF_TRUSTED_ORIGINS` | Trusted HTTPS origins for Admin in production |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | SMTP settings (used in `prod.py`) |

Run migrations, create a superuser, and start the dev server:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

- API root: `http://127.0.0.1:8000/api/`
- Admin panel: `http://127.0.0.1:8000/admin/`

### 2. Frontend Setup

```bash
cd frontend
npm install
cp .env.local.sample .env.local
```

Configure `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000/api
NEXT_PUBLIC_BACKEND_ORIGIN=http://127.0.0.1:8000
```

Start the Next.js dev server:

```bash
npm run dev
```

Visit `http://localhost:3000`.

---

## Testing & Useful Commands

```bash
# Run the full backend test suite (throttling, validation, stock/state machine, pagination, N+1)
cd backend
python manage.py test

# Audit production settings with Django's built-in deployment checker
python manage.py check --deploy --settings=config.settings.prod

# Preview or cancel unconfirmed pending orders older than 48 hours (restores stock)
python manage.py cancel_stale_orders --hours 48 --dry-run
python manage.py cancel_stale_orders --hours 48

# Unlock accounts locked by django-axes during testing
python manage.py axes_reset

# Type-check & build the frontend
cd frontend
npm run build
```

---

## API Overview

All endpoints are prefixed with `/api/`.

### Catalog
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/catalog/categories/` | List all product categories (unpaginated) |
| `GET` | `/catalog/products/` | Paginated (`PAGE_SIZE=12`) active products. Supports `?category=`, `?type=phone\|accessory`, `?ordering=price\|-price\|-created_at`, `?page=`, and `?ids=1,2,3` (unpaginated cart revalidation, max 50) |
| `GET` | `/catalog/products/<slug>/` | Single product detail with full image gallery |

### Orders
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/orders/` | Create a guest order (throttled, honeypot-protected, transactional stock deduction) |
| `GET` | `/orders/<order_number>/` | Retrieve order status and masked summary by UUIDv4 (throttled) |

> There is intentionally **no** public endpoint to list orders. Order management happens strictly via Django Admin.

### Services
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/services/categories/` | List all service categories (unpaginated) |
| `GET` | `/services/` | List all active repair services (unpaginated) |

### Shop Info
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/shop-info/locations/` | List shop location(s) with coordinates and hours |
| `GET` | `/shop-info/gallery/` | Ordered shop photo gallery |
| `GET` | `/shop-info/info/` | Singleton shop overview & social links (`404` if unconfigured) |

---

## Roadmap

- [x] Backend API (catalog, orders, services, shop info, Django Admin)
- [x] Next.js 16 storefront (home, store, product detail, cart, guest checkout, order tracking, services, location/map/gallery)
- [x] Security hardening (proxy-aware throttling, `django-axes`, CSP/security headers, PII masking, input validation, `prod.py`)
- [x] Core logic & performance fixes (server-side pagination/sorting, live cart revalidation, order state machine, N+1 fix, backend test suite)
- [ ] Econt API integration (office picker & automated tracking sync)
- [ ] Pre-production deployment (Cloudflare Turnstile, Admin 2FA, Redis cache, HTTPS/nginx, S3/R2 media, GDPR Privacy Policy)
- [ ] Optional: online prepayment option, CI/CD pipeline

---

## License

_Copyright Kristian Yanakov_
