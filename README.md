# Rivyou Product Search Platform

A Django REST API that provides JWT-authenticated, relevance-ranked product search. Built for the Rivyou Backend Engineer assignment.

## Quick Start

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py load_products --clear
python manage.py runserver
```

API docs: http://127.0.0.1:8000/api/docs/

## Design Flowchart

```mermaid
flowchart TD
    subgraph Client
        A[Client Request]
    end

    subgraph Auth["Authentication Layer"]
        B{Protected endpoint?}
        C[JWT Middleware]
        D[Validate Bearer Token]
        E[401 Unauthorized]
    end

    subgraph AuthEndpoints["Auth Endpoints"]
        F[POST /api/auth/register]
        G[POST /api/auth/login]
        H[POST /api/auth/logout]
    end

    subgraph ProductAPI["Product API"]
        I[GET /api/products/search]
        J[GET /api/products/:id]
        K[GET /api/products/category/:category]
        L[POST /api/products - Admin]
    end

    subgraph SearchEngine["Search Ranking Engine"]
        M[Normalize query]
        N{Tier 1: Category match?}
        O[Score 0.85-1.0]
        P{Tier 2: Tag match?}
        Q[Score 0.40-0.69]
        R{Tier 3: Name/Desc match?}
        S[Score 0.10-0.50]
        T[Sort by tier asc, score desc]
        U[Apply limit & category_filter]
    end

    subgraph Database
        V[(SQLite / PostgreSQL)]
        W[products table]
    end

    A --> B
    B -->|No - register/login| F
    B -->|No - register/login| G
    B -->|Yes| C
    C --> D
    D -->|Invalid| E
    D -->|Valid| I
    D -->|Valid| J
    D -->|Valid| K
    D -->|Valid| L

    F --> V
    G --> V
    H --> D

    I --> M
    M --> N
    N -->|Yes| O
    N -->|No| P
    P -->|Yes| Q
    P -->|No| R
    R -->|Yes| S
    R -->|No| X[Exclude product]
    O --> T
    Q --> T
    S --> T
    T --> U
    U --> A

    J --> W
    K --> W
    L --> W
    W --> V
```

### Search Ranking Flow (Detail)

```mermaid
flowchart LR
    Q[Query: smartphone] --> T1{Category contains smartphone?}
    T1 -->|Smartphones| R1[Tier 1 - Category match<br/>Score: 0.85-1.0]
    T1 -->|Chargers / Back Covers| T2{Tag contains smartphone?}
    T2 -->|Yes| R2[Tier 2 - Tag match<br/>Score: 0.40-0.69]
    T2 -->|No| T3{Name or description match?}
    T3 -->|Yes| R3[Tier 3 - Text match<br/>Score: 0.10-0.50]
    T3 -->|No| SKIP[Not included]

    R1 --> SORT[Sort: Tier 1 first, then score DESC]
    R2 --> SORT
    R3 --> SORT
```

## Project Structure

```
assignment/
├── rivyou/                 # Django project settings & root URLs
├── users/                  # JWT authentication (register, login, logout)
├── products/
│   ├── models.py           # Product model
│   ├── views.py            # API views
│   ├── serializers.py      # Request/response serializers
│   ├── services/
│   │   └── search.py       # Three-tier relevance ranking algorithm
│   └── management/commands/
│       └── load_products.py  # CSV data loader
├── products_data.csv       # 1,000 product records
├── requirements.txt
└── README.md
```

## API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/auth/register` | No | Register user, returns JWT |
| POST | `/api/auth/login` | No | Login, returns JWT |
| POST | `/api/auth/logout` | Yes | Blacklist refresh token |
| GET | `/api/products/search?q=` | Yes | Relevance-ranked search |
| GET | `/api/products/:id` | Yes | Single product |
| GET | `/api/products/category/:category` | Yes | Products by category |
| POST | `/api/products` | Admin | Create product |

## Code Documentation

### Authentication (`users/`)

**RegisterView** — Creates a Django user with hashed password (`create_user`). Validates email format and minimum 8-character password. Returns user id, username, and a 7-day JWT access token.

**LoginView** — Authenticates via `django.contrib.auth.authenticate`. Returns 401 on invalid credentials.

**LogoutView** — Blacklists the refresh token using `rest_framework_simplejwt.token_blacklist`. Clients should send the refresh token in the request body on logout.

### Product Model (`products/models.py`)

| Field | Type | Notes |
|-------|------|-------|
| `product_name` | CharField | Indexed |
| `product_description` | TextField | Used in Tier 3 matching |
| `category` | CharField | Smartphones, Chargers, Back Covers — indexed |
| `tags` | TextField | Comma-separated, parsed via `tag_list()` |

### Search Ranking (`products/services/search.py`)

The core assignment logic lives here, separated from views for testability.

**`rank_product(query, product)`** — Scores one product:

1. **Tier 1 (0.85–1.0):** Query partially matches category (e.g. `"smartphone"` ↔ `"Smartphones"`). Bonus for matching tags.
2. **Tier 2 (0.40–0.69):** Tag match when category does not match (e.g. charger tagged `smartphone`).
3. **Tier 3 (0.10–0.50):** Query found in product name or description.

**`search_products(queryset, query, limit, category_filter)`** — Ranks all matching products, sorts by `(tier ASC, score DESC)`, applies limit.

Matching is **case-insensitive** and supports **partial matches** (e.g. `"phone"` matches `"smartphone"`).

### Data Loading

```bash
python manage.py load_products --clear
python manage.py load_products --file /path/to/products_data.csv
```

Uses `update_or_create` on product `id` so re-runs are idempotent.

## Example Usage

```bash
# Register
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"demo","email":"demo@rivyou.com","password":"demo12345"}'

# Search (replace TOKEN)
curl "http://127.0.0.1:8000/api/products/search?q=smartphone&limit=5" \
  -H "Authorization: Bearer TOKEN"
```

## Running Tests

```bash
python manage.py test products
```

## PostgreSQL (Optional)

Set in `.env`:

```
DATABASE_URL=postgres://user:password@localhost:5432/rivyou
```

Then run migrations and load products as above.

## Admin Product Creation

Create a superuser and use an admin JWT:

```bash
python manage.py createsuperuser
```

POST to `/api/products` with admin credentials.
