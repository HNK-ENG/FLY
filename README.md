# FLY E-Commerce Backend

Django REST API backend for the FLY e-commerce platform (Phase 1).

## Tech Stack

- Python / Django 5
- Django REST Framework
- PostgreSQL
- MinIO (open-source S3-compatible image storage)
- Docker & Docker Compose
- Swagger via drf-spectacular

## Quick Start

```bash
cd backend
chmod +x scripts/*.sh
./scripts/start.sh
```

Or manually:

```bash
cd backend
docker compose up -d --build
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py seed_data
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/products/top-selling/?basedOn=mainProduct&ids=1,2,3&limit=4` | Top-selling products per main category ID |
| GET | `/api/products/top-selling/?basedOn=subProduct&ids=1,5&limit=10` | Top-selling products per subcategory ID |
| GET | `/api/products/top-selling/?basedOn=mainProduct&ids=1` | All top-selling products for main category 1 (no limit) |
| GET | `/api/categories/{id}/subcategories/` | Subcategories for a main category |
| GET | `/api/products/?subcategory=1` | Products by subcategory (paginated) |
| GET | `/api/products/search/?q=frock` | Search products (paginated) |
| GET | `/api/products/{id}/` | Full product details |
| GET | `/api/products/recommendations/?product_ids=1,2&limit=4` | Recommendations based on session products |

## Documentation

- OpenAPI schema: http://localhost:8000/api/schema/
- Swagger UI: http://localhost:8000/api/docs/

## Image Storage

Product images are stored in **MinIO** (not in PostgreSQL). URLs are saved in the `imageUrl` field.

- MinIO API: http://localhost:9000
- MinIO Console: http://localhost:9001
- Default credentials: `minioadmin` / `minioadmin123`

Setup MinIO bucket manually:

```bash
./scripts/setup_minio.sh
./scripts/upload_images.sh
```

## Sample Data

The seed command creates:

- 5 main categories (Damen, Herren, Kinder, Home, Beauty)
- Subcategories for each main category
- 50 products per subcategory with images
- Sample orders for top-selling calculations

```bash
docker compose exec backend python manage.py seed_data
docker compose exec backend python manage.py seed_data --skip-images  # faster, no MinIO upload
```

## Development

```bash
cd backend
cp .env.example .env
docker compose up
```

Environment variables are loaded from `.env`. See `.env.example` for available options.

`CORS_ALLOWED_ORIGINS` (comma-separated full origins) lists the browser
frontends allowed to call the API cross-origin. It defaults to empty (no
cross-origin access), so set it for local frontend dev, e.g.
`CORS_ALLOWED_ORIGINS=http://localhost:5173,http://localhost:4101`, and to the
real frontend origin(s) in production.

`FRONTEND_BASE_URL` is the frontend's base URL (default
`http://localhost:5173`). The login and signup APIs use it to build the login
link: `{FRONTEND_BASE_URL}/30724/login/verify?token=...&returnTo=...`.

## test