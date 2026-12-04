# FLY E-Commerce Backend

Django REST API backend for the FLY e-commerce platform. The Kelly Felder micro frontends use it.

## Tech Stack

- Python 3.12 / Django 5
- Django REST Framework
- PostgreSQL 16
- Docker & Docker Compose

## Quick Start (development environment)

1. Create the `.env` file from `.env.example`:

   ```bash
   cp .env.example .env
   ```

   Set `CORS_ALLOWED_ORIGINS` to the frontend origins that call the API (e.g. `http://localhost:5173`) and `FRONTEND_BASE_URL` to the shell's URL. 

2. Start the services and run the migrations:

   ```bash
   chmod +x scripts/*.sh
   ./scripts/fly_start.sh
   ```

Other scripts:

```bash
./scripts/fly_status.sh            # show the services; prints logs of any that aren't running
./scripts/fly_stop.sh              # stop and remove the containers, keep the database
./scripts/fly_stop.sh --volumes    # also delete the database volume
```

### Or manually (development environment)

1. Create the `.env` file from `.env.example`:

   ```bash
   cp .env.example .env
   ```

2. Start the services. The backend runs the migrations when it starts:

   ```bash
   docker compose up -d --build
   ```

3. Seed the sample data:

   ```bash
   docker compose exec backend python manage.py seed_categories
   docker compose exec backend python manage.py seed_products
   ```

- API: http://localhost:8000/api/
- Swagger UI: http://localhost:8000/api/docs/
- OpenAPI schema: http://localhost:8000/api/schema/


## API Endpoints

Endpoints marked **Auth** need the header `Authorization: Token <token>`. The token comes from `GET /api/auth/verify/`.

### Categories

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/categories/` | All main categories |
| GET | `/api/categories/{id}/` | One main category |
| GET | `/api/categories/{id}/subcategories/` | Subcategories of a main category |

### Products

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/products/?category={id}&page=1` | Products of a main category (paginated) |
| GET | `/api/products/?subcategory={id}&page=1` | Products of a subcategory (paginated) |
| GET | `/api/products/search-results/?q=jeans&page=1` | Search all products (paginated) |
| GET | `/api/products/{id}/` | Full product details |
| GET | `/api/products/top-selling/?basedOn=mainProduct&ids={id},{id}&limit=4` | Top sellers per main category |
| GET | `/api/products/top-selling/?basedOn=subProduct&ids={id}&limit=10` | Top sellers per subcategory |
| GET | `/api/products/recommendations/?product_ids={id},{id}&limit=4` | Recommendations based on the given products |

The product lists also take:

- `search`: text to filter by (category and subcategory lists only)
- `priceRange=min|max`, e.g. `2.59|50.37`
- `sortBy`: `price`, `createdDate`, `salesVolume` or `name`
- `sortOrder`: `asc` or `desc`

Each page holds 4 products. The response is `{currentPage, totalPages, totalProducts, products}`.

### Auth

Login works with login links (no passwords). No email is sent yet: the link is returned in the response as `loginUrl`.

| Method | Endpoint | Body | Description |
|--------|----------|------|-------------|
| POST | `/api/auth/signup/` | `email`, `phone_number`, `recovery_phone_number`, `street_name`, `house_number`, `postal_code`, `country`, `returnTo` | Creates an account and returns a login link |
| POST | `/api/auth/login/` | `email`, `returnTo` | Returns a login link for an existing account (404 if there is none) |
| GET | `/api/auth/verify/?token=...` | | Exchanges the login link token for `{token, userId, email}` |

The auth endpoints are rate limited. The limits come from `THROTTLE_AUTH_SIGNUP`, `THROTTLE_AUTH_LOGIN` and `THROTTLE_AUTH_VERIFY` (defaults `5/hour`, `10/hour` and `20/hour`).

### Account (Auth)

| Method | Endpoint | Body | Description |
|--------|----------|------|-------------|
| GET | `/api/users/?userId={id}` | | The user's details |
| GET | `/api/orders/?userId={id}` | | The user's orders |
| POST | `/api/checkout/` | `user_id`, `items: [{product_id, quantity}]` | Places an order |

### Cart (Auth)

| Method | Endpoint | Body | Description |
|--------|----------|------|-------------|
| GET | `/api/cart/` | | The cart items |
| POST | `/api/cart/items/` | `productId`, `quantity` | Adds a product, or adds to its quantity |
| PATCH | `/api/cart/items/{productId}/` | `quantity` | Sets the quantity |
| DELETE | `/api/cart/items/{productId}/` | | Removes the product |
| POST | `/api/cart/merge/` | `items: [{productId, quantity}]` | Adds a guest cart to the account cart at login |

### Favorites (Auth)

| Method | Endpoint | Body | Description |
|--------|----------|------|-------------|
| GET | `/api/favorites/` | | The favorite products |
| POST | `/api/favorites/{productId}/` | | Adds a favorite |
| DELETE | `/api/favorites/{productId}/` | | Removes a favorite |
| POST | `/api/favorites/merge/` | `productIds: [...]` | Adds a guest's favorites to the account at login |

## Note: E2E test stack and production images

**E2E tests.** The frontend e2e tests (`kelly-felder/e2e`) need a fixed, known database. For this there is test data in `data/test/` and a separate compose file, `docker-compose.test.yml`. It runs its own service and its own test database (`fly_shop_test`, API on port 8001) next to the dev stack, and seeds the test categories, test products and the test user.


**Production images.** In production, product images are stored in an Amazon S3 bucket. Each product's `imageUrl` holds the image's URL. The bucket is set with the `AWS_*` variables in `.env`.
