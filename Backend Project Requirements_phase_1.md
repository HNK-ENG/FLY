# Backend Project Requirements

## 1. Technology Stack

The backend application should be developed using:

- **Backend:** Python Django
- **Database:** PostgreSQL
- **Containerization:** Docker and Docker Compose
- **API:** Django REST Framework (DRF)

---

# 2. Database Structure

## 2.1 Main Product Category

The `MainProductCategory` table stores the main product categories.

| Field | Description |
|---|---|
| `id` | Unique identifier |
| `name` | Name of the main category |

The initial main product categories are:

| ID | Name |
|---:|---|
| 1 | Damen |
| 2 | Herren |
| 3 | Kinder |
| 4 | Home |
| 5 | Beauty |

---

## 2.2 Sub Product Category

The `SubProductCategory` table stores the subcategories belonging to a main product category.

| Field | Description |
|---|---|
| `id` | Unique identifier |
| `name` | Name of the subcategory |
| `mainCategoryId` | ID of the corresponding main product category |

For example, the following subcategories belong to **Damen (main category ID = 1)**:

| ID | Name |
|---:|---|
| 1 | Frocks |
| 2 | Tops & T-Shirts |
| 3 | Underwear |
| 4 | Shorts |
| 5 | Jeans |
| 6 | Denim |
| 7 | Blouses |
| 8 | Hoodies & Sweatshirts |

The application should also contain suitable subcategories for:

- Damen
- Herren
- Kinder
- Beauty
- Home

---

# 3. Product Table

The `Product` table stores the details of individual products.

| Field | Description |
|---|---|
| `id` | Unique product identifier |
| `name` | Product name |
| `description` | Product description |
| `price` | Product price |
| `subCategoryId` | ID of the corresponding subcategory |
| `imageUrl` | URL/reference to the product image |
| `stockCount` | Available stock quantity |
| `salesVolume` | the total amount sold so far |
| `isDeleted` | Indicates whether the product is soft-deleted |
| `createdDate` | Product creation date |
| `updatedDate` | Last modification date |

Each product should belong to exactly one subcategory.

---

# 4. Order and Sales Data

Since the application needs to identify **best-selling products**, the backend must also store information about purchases.

At minimum, the following tables should be introduced:

### Order

| Field | Description |
|---|---|
| `id` | Unique order identifier |
| `userId` | ID of the customer (For now we don't implement customer tables. Therefore skip this attribute for now) |
| `createdDate` | Order creation date |
| `status` | Order status |

### OrderItem

| Field | Description |
|---|---|
| `id` | Unique order-item identifier |
| `orderId` | ID of the corresponding order |
| `productId` | ID of the purchased product |
| `quantity` | Number of units purchased |
| `price` | Product price at the time of purchase |

The `OrderItem` table should be used to calculate the number of units sold for each product.

This is necessary for requirements such as **top-selling products** and **most-selling products within a specific category**.

---

# 5. API Requirements

## 5.1 Fetch Subcategories of a Main Category

When the user selects a main category such as **Damen** from the navigation bar, all subcategories belonging to that main category should be displayed.

For example:

```text
GET /api/categories/1/subcategories/
```

The API should return all subcategories belonging to the specified main category.

Example response:

```json
[
  {
    "id": 1,
    "name": "Frocks"
  },
  {
    "id": 2,
    "name": "Tops & T-Shirts"
  },
  {
    "id": 3,
    "name": "Underwear"
  }
]
```

---

## 5.2 Fetch Products 

### GET `/api/products`

Returns products filtered by category or subcategory, with optional price filtering and sorting. **Either `category` or `subcategory` must be provided.** Pagination is mandatory, with **40 products per page**.

**Query parameters:**

* `category` — Category ID. Either `category` or `subcategory` is required.
* `subcategory` — Subcategory ID. Either `category` or `subcategory` is required.
* `priceRange` — Optional price range in `min|max` format (e.g., `2.59%7C50.37`).
* `sortBy` — Optional sorting field: `price`, `createdDate`, `salesVolume`, or `name`.
* `sortOrder` — Optional sort direction: `asc` or `desc`. When `sortBy=salesVolume` (popularity), `sortOrder` is always `desc`.
* `page` — **Required** page number, starting from `1`.

**Example:**

```text
GET /api/products?subcategory=1&priceRange=2.59%7C50.37&sortBy=price&sortOrder=desc&page=1
```

Filtering is applied before sorting and pagination.


The API should return **40 products per page**.

For example:

```text
GET /api/products/?subcategory=1&page=1
GET /api/products/?subcategory=1&page=2
```

The first request returns products **1–40**, while the second request returns products **41–80**.

The API response should also provide pagination information, such as the current page, total number of pages, total number of products, and links or references to the next and previous pages.

The response should contain a list of product objects.

Each product object should contain:

```json
{
  "id": 1,
  "name": "Floral Summer Frock",
  "imageUrl": "...",
  "price": 39.99
}
```

---

## 5.3 Product Search API

### GET `/api/products/search/`

Searches products based on the `q` parameter. The search is performed against **product name, product description, subcategory name, and main category name**. Pagination is mandatory, with **40 products per page**.

**Query parameters:**

* `q` — **Required** search query.
* `priceRange` — Optional price range in `min|max` format (e.g., `2.59%7C50.37`).
* `sortBy` — Optional sorting field: `price`, `createdDate`, `salesVolume`, or `name`.
* `sortOrder` — Optional sort direction: `asc` or `desc`. When `sortBy=salesVolume`, `sortOrder` is always `desc`.
* `page` — **Required** page number, starting from `1`.

**Examples:**

```text
GET /api/products/search/?q=frock&page=1
GET /api/products/search/?q=frock&page=2
GET /api/products/search/?q=frock&priceRange=2.59%7C50.37&sortBy=price&sortOrder=desc&page=1
```

Filtering is applied before sorting and pagination. If `priceRange`, `sortBy`, or `sortOrder` is not provided, the API uses the default filtering and sorting behavior(latest product comes first).

The API should return **40 products per page**.

For example:

```text
GET /api/products/search/?q=frock&page=1
GET /api/products/search/?q=frock&page=2
```

The first request returns products **1–40**, while the second request returns products **41–80**.

The API response should also provide pagination information, such as:

* Current page
* Total number of pages
* Total number of matching products
* Next page
* Previous page


The response should contain a list of product objects.

Each product object should contain:

```json
{
  "id": 1,
  "name": "Floral Summer Frock",
  "imageUrl": "...",
  "price": 39.99
}
```

---

## 5.4 Fetch Full Product Details

The application should provide an API to retrieve the complete details of a specific product.

For example:

```text
GET /api/products/{product_id}/
```

The response should contain all relevant product attributes, including:

- ID
- Name
- Description
- Price
- Subcategory
- Main category
- Image URL(s)
- Stock count
- Creation date
- Updated date
- Any other relevant product attributes

Example:

```json
{
  "id": 1,
  "name": "Floral Summer Frock",
  "description": "A lightweight summer dress...",
  "price": 39.99,
  "subcategory": {
    "id": 1,
    "name": "Frocks"
  },
  "mainCategory": {
    "id": 1,
    "name": "Damen"
  },
  "imageUrl": "...",
  "stockCount": 25
}
```

---


## 5.5 Fetch Top-Selling Products

### GET `/api/products/top-selling`

Returns top-selling products based on the specified product type. Products are ordered by **sales volume in descending order** (highest sales first).

**Query parameters:**

* `basedOn` — **Required**. Determines the product type: `mainProduct` or `subProduct`.
* `ids` — **Required**. Comma-separated list of main product IDs or sub-product IDs, depending on `basedOn`.
* `limit` — Optional maximum number of products to return. If not provided, all matching products are returned.

When `basedOn=mainProduct`, products are selected based on the provided main product IDs. When `basedOn=subProduct`, the same logic is applied using the provided sub-product IDs.

**Examples:**

```text
GET /api/products/top-selling?basedOn=mainProduct&ids=1,2,3&limit=2
GET /api/products/top-selling?basedOn=subProduct&ids=10,20,30
```

The response contains product objects ordered by sales volume in descending order:

```json
{
  "products": [
    {
      "id": 1,
      "name": "Summer Frock",
      "price": 49.99,
      "imageUrl": "..."
    }
  ]
}
```
---

## 5.6 Personalized / Category-Based Best-Selling Products

The application should support retrieving best-selling products based on the products purchased by a customer.

For example, if a customer purchases:

- A Damen frock
- A pair of Damen jeans

the API should be able to return the best-selling products from the corresponding categories/subcategories.

For example:

```text
GET /api/products/recommendations/
```
Or may be the API defined in point 1 could make versetile to use for recommendations as well.

For a guest user, the recommendation can be based on the products purchased during the current session/order or on general best-selling products if no purchase history is available.

Later once we define customer/user tables, the recommendation logic should identify the relevant subcategories based on the customer's purchased products and return the top-selling products from those subcategories. But you can skip this logic for now

---

# 6. Sample Data

The project should include sample data for development and testing.

There should be **50 products for each subcategory**.

The initial dataset should include suitable subcategories for all major categories.

### Damen

Possible subcategories:

- Frocks
- Tops & T-Shirts
- Jeans
- Denim
- Shorts
- Trousers
- Skirts
- Blouses
- Hoodies & Sweatshirts
- Jackets
- Dresses
- Underwear
- Sportswear
- Accessories

### Herren

Possible subcategories:

- T-Shirts
- Shirts
- Jeans
- Trousers
- Shorts
- Hoodies & Sweatshirts
- Jackets
- Suits
- Underwear
- Sportswear
- Polos
- Accessories

### Kinder

Possible subcategories:

- Girls' Dresses
- Girls' Tops
- Boys' T-Shirts
- Boys' Shirts
- Jeans
- Trousers
- Shorts
- Hoodies & Sweatshirts
- Jackets
- Sleepwear
- Sportswear

### Beauty

Possible subcategories:

- Skincare
- Makeup
- Haircare
- Fragrance
- Body Care
- Lip Care
- Accessories

### Home

Possible subcategories:

- Home Decor
- Kitchen
- Bedding
- Bathroom
- Storage
- Lighting
- Furniture
- Textiles

The sample products should be based on realistic e-commerce clothing and lifestyle products. Product names, descriptions, prices, stock quantities, and categories should be generated as sample data for development purposes.

---

# 7. Product Image Storage

Product images should **not be stored directly inside the PostgreSQL database**.

Instead, the database should store the URL or path of the image.

For example:

```text
imageUrl = https://example-storage.com/products/dress-001.jpg
```
Find a open source solution to store images.
And create shell scripts or anything we need for store data in that storage solution.

# 8. Docker Deployment

The complete application should be containerized using Docker.

At minimum, the Docker environment should contain:

### Backend Container
- Python
- Django
- Django REST Framework
- Required dependencies

### Database Container
- PostgreSQL

Docker Compose should be used to manage both services.

The project should contain:

```text
backend/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── manage.py
└── ...
```

The PostgreSQL database should use a Docker volume so that database data is not lost when the container is restarted.


# 9. Initial Project Scope

The above requirements represent the current scope of the backend project.

The backend should provide a clean REST API that can later be consumed by the e-commerce frontend. Provide a swagger document as well.

The implementation should follow Django and REST API best practices, including:

- Proper database relationships
- API pagination
- Input validation
- Error handling
- Appropriate HTTP status codes
- Database indexing where appropriate
- Environment-based configuration
- Soft deletion for products
- Docker-based development environment
- Sample data(At least 50 images should be thre for each sub product) for testing
- Clear separation between models, serializers, views, and business logic

The architecture should also be designed so that additional functionality such as user authentication, shopping carts, checkout, payments, order tracking, and personalized recommendations can be added later without requiring major changes to the existing system.