# PCU Smart College Asset Management System

The React and FastAPI stack is the primary application. The original Express/EJS application remains available at the project root:

- `backend/`: FastAPI, Pydantic, and SQLAlchemy; separated into routers, controllers, services, schemas, and models.
- `frontend/`: React and Vite single-page application.
- Both applications use the existing `assets.db` SQLite database by default, so registered assets are reused rather than copied.

For implemented features and the frontend-to-database architecture, see [README2.md](README2.md).

## Run the FastAPI backend

1. Copy `backend/.env.example` to the project root as `.env` (or update the existing root `.env`) and set `ADMIN_ID`, `ADMIN_PASSWORD_HASH`, and a random `SESSION_SECRET` of at least 32 characters. Keep `.env` private and remove any old `ADMIN_PASSWORD` entry.
2. To create a salted scrypt hash without echoing the password, run:

   ```powershell
   cd backend
   ..\.venv\Scripts\python.exe -m app.password_hash
   ```

   Put the printed hash in `ADMIN_PASSWORD_HASH`. The login page has no Remember Me option; the administrator session expires after 30 minutes.
3. From the project root, install the Python dependencies and start the API:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
   ```

   If `.venv` was copied from another folder and startup reports a launcher path error, recreate it in this project folder with `py -m venv --clear .venv`, then repeat the install and start commands above.

4. Open `http://localhost:8000` to be redirected to the API documentation, or go directly to `http://localhost:8000/docs`. The legacy Express root redirects to the React app's public URL, which displays the admin login when signed out.

On first startup, the API performs an additive migration of the existing SQLite database: it retains every asset row and asset code, adds taxonomy foreign keys and management fields/indexes, seeds the six configured departments, and imports legacy category/subcategory names. It links only relationships that can be determined safely; legacy department values that do not match a seeded department are left unchanged and unassigned until reviewed. The migration checks SQLite foreign-key integrity and is safe to rerun. Back up the database before deploying schema changes. To use another database, set `DATABASE_URL`.

## Run the React frontend

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL (normally `http://localhost:5173`) to use the React website. The backend URL (`http://localhost:8000`) redirects to the API documentation; it does not serve the React pages. Vite proxies `/api` requests to the local FastAPI server. For deployment, configure `CORS_ORIGINS`, `PUBLIC_APP_URL`, and `COOKIE_SECURE` for the deployed frontend/API origins and HTTPS.

The React app includes a public asset register and QR-linked details that omit supplier, purchase, responsible-person, and internal description fields. Administrators can manage assets with department/category/subcategory dropdowns, status and location filters, server-side search and pagination, and category/subcategory management. Asset deletion deactivates the record rather than removing history. All administrative routes and APIs require the backend session cookie.
