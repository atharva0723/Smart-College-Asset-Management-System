# PCU Smart College Asset Management: Features and Architecture

This document describes the FastAPI and React implementation in `backend/` and `frontend/`. It documents the current behavior, not planned or implied features.

## What the application provides

The app gives an organization a shared register of its physical assets, with public read-only browsing and an administrator workflow for maintaining records.

### Public capabilities

- Browse the active asset register and filter by category/subcategory; search the loaded public list by asset name, asset code, category, or subcategory.
- Open an asset record to see its asset code, category and subcategory, building, department, room, and condition.
- Open or scan an asset's QR code to navigate to its public detail page.
- Use the public asset list, details, and QR APIs without signing in. Public responses do not include supplier, purchase, responsible-person, contact, or internal description fields.

### Administrator capabilities

- Sign in with the administrator ID and scrypt password hash configured in the backend environment.
- Create and edit assets using department/category/subcategory records and a server-validated hierarchy; manage supplier, purchase, location, responsible-person, condition, and description fields.
- Search and filter the full asset inventory by text, department, category, building, room, condition, and active state, with server-side pagination.
- Add, rename, assign, deactivate, and reactivate categories and subcategories from Category Management. Linked taxonomy is deactivated rather than hard-deleted.
- Deactivate an asset from the dashboard; deactivated rows are retained and can be included in the admin inventory.
- View total asset and category counts from the admin dashboard.
- Sign out. The backend session expires after 30 minutes.

Asset codes are generated in the form `ASSET-0001`. Supported conditions are Working, Under Maintenance, Damaged, Missing, and Retired.

### Current scope boundaries

This version provides a single configured administrator identity; it does not have user accounts or role management. It does not currently provide asset assignment/check-out, maintenance workflows, audit history, reporting/export, image upload, or multi-step approval. The department seed set is provided, but institution-specific category lists must be entered through Category Management. These are not implied by the existing CRUD and register screens.

## Request flow: React to FastAPI to the database

The frontend is a separate application. In development, Vite serves it at `http://localhost:5173` and proxies `/api` requests to FastAPI at `http://localhost:8000`.

```text
Browser page/component (frontend/src/App.jsx)
    |
    | calls api.* (frontend/src/api.js; sends JSON and session cookies)
    v
FastAPI router (backend/app/routers/)
    | matches URL/method, parses request, validates Pydantic input,
    | provides a database Session, and applies admin dependency if required
    v
Controller (backend/app/controllers/)
    | coordinates the request and response-level operation
    v
Service (backend/app/services/)
    | performs asset and taxonomy use cases, queries, updates, commits, and QR generation
    v
SQLAlchemy Session -> Asset/Department/Category/Subcategory ORM models
                   -> assets, departments, categories, subcategories tables
    |
    v
Controller result -> router response_model (Pydantic) -> JSON/image response
    |
    v
React updates the page
```

### Example: public list assets

1. The assets page in `frontend/src/App.jsx` calls `api.assets()` from `frontend/src/api.js`.
2. The helper sends `GET /api/assets` with cookies included.
3. `backend/app/routers/assets.py` obtains a `Session` through `get_db` and declares `AssetPublicRead` as the response model.
4. The router calls `asset_controller.list_assets`; search of sensitive administrator fields is not available on the public endpoint.
5. The controller delegates to `asset_service.list_assets`.
6. The service runs a SQLAlchemy `select(Asset)` ordered by descending ID and filters inactive assets. SQLAlchemy maps the returned table rows to `Asset` model instances.
7. FastAPI serializes the result through `AssetPublicRead`; the React page renders only approved public fields.

### Example: create an asset

1. An administrator submits the asset form. React calls `api.createAsset()` with JSON.
2. The `POST /api/assets` router validates the request as `AssetCreate`, checks `require_admin`, and relies on the service to verify that the selected department, category, and subcategory are active and correctly related.
3. The controller calls `asset_service.create_asset`.
4. The service constructs an `Asset`, adds it to the SQLAlchemy session, flushes to obtain its database ID, assigns the asset code, commits, and refreshes the model.
5. The router serializes the result as `AssetRead` with HTTP status `201`; the frontend opens the created asset's detail page.

### Example: administrator sign-in

The React login calls `POST /api/auth/login`. The authentication router accepts a `LoginRequest`; the auth controller checks the administrator ID and verifies the password against a salted scrypt hash configured in the backend environment. It clears prior session data before setting `is_admin` in the signed, HTTP-only session cookie. The cookie expires after 30 minutes; logout clears it. Dashboard, admin inventory, taxonomy, and asset create/update/deactivate routes require `require_admin`. Public asset list/detail/QR routes do not; those routes use a separate response schema that excludes private asset details.

## Why keep a service layer separate from controllers?

A small project could put database queries and business rules directly in a controller. Keeping them separate is useful as the application grows:

- **Controllers coordinate HTTP behavior.** They decide what operation a request needs and return the appropriate result. They should not need to know how asset codes are generated or which database statements implement the operation.
- **Services own application operations.** Asset creation, update, deactivation, retrieval, QR generation, taxonomy changes, and their database transaction steps live in the service modules.
- **Logic can be reused.** A future route, scheduled task, or import workflow can call the same service instead of copying controller logic.
- **Testing is more focused.** Service behavior can be tested independently from HTTP routing, while router tests can focus on validation, status codes, and access control.
- **Changes stay localized.** A change to persistence or a business rule can usually be made in a service without mixing it with URL handling and response formatting.

The controller/service split is intentionally lightweight here. For example, asset list/create/update/delete controllers delegate to the asset service. The dashboard count is simple and currently queried in `asset_controller.dashboard_summary` itself. Services are an organizational boundary, not a requirement that every one-line query must be moved out of a controller.

## How service operations map to database objects

These are related, but distinct, layers:

| Layer | Current code | Purpose |
| --- | --- | --- |
| HTTP input/output shape | `backend/app/schemas/asset.py`, `backend/app/schemas/taxonomy.py` | Pydantic validates asset and taxonomy inputs and defines separate public and administrator asset responses. |
| ORM/database mapping | `backend/app/models/` | SQLAlchemy maps assets, departments, categories, and subcategories; assets retain legacy text values and now also have nullable taxonomy foreign keys. |
| Database connection/session | `backend/app/database.py` | Configures the SQLAlchemy engine and `SessionLocal`, safely adds management fields and foreign keys, seeds six departments, imports existing category/subcategory values, links only unambiguous rows, and checks SQLite foreign-key integrity. |
| Use-case/database operations | `backend/app/services/` | Builds SQLAlchemy queries for assets and taxonomy, validates relationships, commits changes, and performs server-side filtering and pagination. |

For example, `select(Asset)` in `list_assets` means “select rows represented by the `Asset` mapping.” `db.get(Asset, asset_id)` retrieves an `Asset` by its primary key. Asset deletion is a soft deactivation (`is_active = false`), preserving the mapped row and its identifiers. The service does not construct SQL by concatenating user-provided values.

When FastAPI returns an ORM `Asset`, `AssetRead` is the response schema. Its `from_attributes` setting lets Pydantic read fields from ORM attributes and produce the JSON response. Keeping schemas separate from ORM models avoids making the database class itself the public API contract.

The default SQLite URL points to the existing project-root `assets.db`, so the React/FastAPI app reads the same asset records as the original app. `DATABASE_URL` can override that location. Database initialization is additive and idempotent: it keeps existing asset rows/codes and legacy taxonomy text, creates the relational department/category/subcategory structure, seeds ENTC, Mechanical, Mechatronics, CSE, AIDS, and AIML, and imports legacy category names. Existing department strings that cannot be safely matched are not rewritten. Category lists are managed by an administrator because the institution-specific lists were not supplied.

The original Express/EJS application remains available at the project root and continues to use the same SQLite file. Its database setup adds a missing nullable `subcategory` column without changing existing records. Its public `/asset/:id` route redirects to the React detail page instead of rendering private supplier/purchase fields. Its asset-detail page and QR images point to the React URL using `PUBLIC_APP_URL` (default: `http://localhost:5173`). Set the same `PUBLIC_APP_URL` for both applications when deploying them; previously generated static QR image files are left untouched. The legacy edit form retains an asset's current category even if it is outside the older form's category list.

## Endpoint reference

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/health` | Public | Health check |
| `GET` | `/api/dashboard` | Admin | Registered asset count and category-wise counts |
| `GET` | `/api/admin/assets` | Admin | Filtered and paginated administrator inventory |
| `GET` | `/api/admin/assets/{asset_id}` | Admin | Read full asset information for editing |
| `GET` | `/api/departments` | Admin | List active departments |
| `POST`, `PUT`, `DELETE` | `/api/departments[/{department_id}]` | Admin | Create, update, or deactivate departments |
| `GET` | `/api/categories` | Admin | List categories and subcategories |
| `POST`, `PUT`, `DELETE` | `/api/categories[/{category_id}]` | Admin | Create, update, or deactivate categories |
| `GET` | `/api/subcategories?category_id=...` | Admin | List subcategories for a category |
| `POST`, `PUT`, `DELETE` | `/api/subcategories[/{subcategory_id}]` | Admin | Create, update, or deactivate subcategories |
| `GET` | `/api/assets` | Public | List active assets with public fields only |
| `GET` | `/api/assets/{asset_id}` | Public | Read one active asset with public fields only |
| `GET` | `/api/assets/{asset_id}/qr` | Public | Generate a PNG QR code linking to the frontend detail page |
| `POST` | `/api/auth/login` | Public | Validate administrator credentials and start session |
| `GET` | `/api/auth/session` | Public | Report whether this browser has an admin session |
| `POST` | `/api/auth/logout` | Public | Clear the session |
| `POST` | `/api/assets` | Admin | Create an asset after validating taxonomy relationships |
| `PUT` | `/api/assets/{asset_id}` | Admin | Replace editable asset fields |
| `DELETE` | `/api/assets/{asset_id}` | Admin | Deactivate an asset without deleting its record |

Interactive API documentation is available at `http://localhost:8000/docs`. The backend root (`http://localhost:8000/`) redirects to that documentation; the React website is at the Vite frontend URL.

## Project layout

```text
backend/app/
  main.py                 FastAPI setup, middleware, startup, router registration
  routers/                HTTP paths, dependencies, input/output schemas
  controllers/            Request-level coordination
  services/               Asset and taxonomy use cases and persistence operations
  schemas/                Pydantic request/response definitions
  models/                 SQLAlchemy database mappings
  database.py             Engine, session factory, and DB initialization
  config.py               Environment-based settings

frontend/src/
  App.jsx                 Screens, navigation, and page workflows
  api.js                  HTTP requests to the backend API
  styles.css              React app presentation
```
