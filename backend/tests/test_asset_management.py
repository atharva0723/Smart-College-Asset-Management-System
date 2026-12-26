import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import database
from app.controllers import auth_controller
from app.database import Base, get_db
from app.main import app
from app.password_hash import hash_password


class AssetManagementApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.password = "a-secure-test-password"
        cls.settings = SimpleNamespace(
            admin_id="pcu-admin",
            admin_password_hash=hash_password(cls.password),
        )

    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _record) -> None:
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(bind=self.engine)
        self.session_factory = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )

        def override_get_db():
            db = self.session_factory()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.settings_patch = patch.object(
            auth_controller, "get_settings", return_value=self.settings
        )
        self.settings_patch.start()
        self.initialize_patch = patch("app.main.initialize_database")
        self.initialize_patch.start()
        self.client = TestClient(app)
        self.client.__enter__()

    def tearDown(self) -> None:
        self.client.__exit__(None, None, None)
        app.dependency_overrides.clear()
        self.initialize_patch.stop()
        self.settings_patch.stop()
        self.engine.dispose()

    def login(self) -> None:
        response = self.client.post(
            "/api/auth/login",
            json={"admin_id": "pcu-admin", "password": self.password},
        )
        self.assertEqual(response.status_code, 200)

    def create_taxonomy(self) -> tuple[int, int, int]:
        department_response = self.client.post(
            "/api/departments",
            json={"department_name": "Computer Science", "department_code": "CS"},
        )
        self.assertEqual(department_response.status_code, 201)
        department_id = department_response.json()["id"]
        category_response = self.client.post(
            "/api/categories",
            json={"department_id": department_id, "category_name": "Computers"},
        )
        self.assertEqual(category_response.status_code, 201)
        category_id = category_response.json()["id"]
        subcategory_response = self.client.post(
            "/api/subcategories",
            json={"category_id": category_id, "subcategory_name": "Laptops"},
        )
        self.assertEqual(subcategory_response.status_code, 201)
        return department_id, category_id, subcategory_response.json()["id"]

    def create_asset(self, department_id: int, category_id: int, subcategory_id: int):
        return self.client.post(
            "/api/assets",
            json={
                "asset_name": "Inventory laptop",
                "department_id": department_id,
                "category_id": category_id,
                "subcategory_id": subcategory_id,
                "supplier": "Private supplier",
                "purchase_price": 50000,
                "purchase_date": "2025-01-15",
                "building": "Main block",
                "room": "204",
                "responsible_person": "Private staff",
                "responsible_person_contact": "private-contact",
                "condition_status": "Working",
                "description": "Internal notes",
            },
        )

    def test_admin_taxonomy_asset_crud_and_public_privacy(self) -> None:
        self.assertEqual(self.client.get("/api/admin/assets").status_code, 401)
        self.assertEqual(self.client.get("/api/categories").status_code, 401)
        self.login()
        department_id, category_id, subcategory_id = self.create_taxonomy()

        duplicate = self.client.post(
            "/api/categories",
            json={"department_id": department_id, "category_name": "Computers"},
        )
        self.assertEqual(duplicate.status_code, 409)

        created = self.create_asset(department_id, category_id, subcategory_id)
        self.assertEqual(created.status_code, 201, created.text)
        asset = created.json()
        self.assertEqual(asset["department"], "Computer Science")
        self.assertEqual(asset["condition_status"], "Working")

        filtered = self.client.get(
            "/api/admin/assets",
            params={
                "department_id": department_id,
                "category_id": category_id,
                "search": "Inventory laptop",
                "page": 1,
                "page_size": 1,
            },
        )
        self.assertEqual(filtered.status_code, 200, filtered.text)
        self.assertEqual(filtered.json()["total"], 1)
        self.assertEqual(filtered.json()["items"][0]["id"], asset["id"])
        self.assertIn("supplier", filtered.json()["items"][0])

        category_update = self.client.put(
            f"/api/categories/{category_id}",
            json={
                "department_id": department_id,
                "category_name": "Computing Equipment",
                "is_active": True,
            },
        )
        self.assertEqual(category_update.status_code, 200, category_update.text)
        subcategory_update = self.client.put(
            f"/api/subcategories/{subcategory_id}",
            json={"subcategory_name": "Portable computers", "is_active": True},
        )
        self.assertEqual(subcategory_update.status_code, 200, subcategory_update.text)

        self.client.post("/api/auth/logout")
        private_fields = {
            "supplier",
            "supplier_contact",
            "purchase_price",
            "purchase_date",
            "responsible_person",
            "responsible_person_contact",
            "description",
        }
        public_list = self.client.get("/api/assets")
        self.assertEqual(public_list.status_code, 200)
        self.assertEqual(len(public_list.json()), 1)
        self.assertTrue(
            all(
                not private_fields.intersection(item)
                for item in public_list.json()
            )
        )
        public_detail = self.client.get(f"/api/assets/{asset['id']}")
        self.assertEqual(public_detail.status_code, 200)
        self.assertEqual(public_detail.json()["asset_name"], "Inventory laptop")
        self.assertEqual(public_detail.json()["category"], "Computing Equipment")
        self.assertEqual(public_detail.json()["subcategory"], "Portable computers")
        for private_field in private_fields:
            self.assertNotIn(private_field, public_detail.json())

        public_qr = self.client.get(f"/api/assets/{asset['id']}/qr")
        self.assertEqual(public_qr.status_code, 200)
        self.assertEqual(public_qr.headers["content-type"], "image/png")
        self.assertTrue(public_qr.content.startswith(b"\x89PNG"))

        self.login()
        deleted = self.client.delete(f"/api/assets/{asset['id']}")
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get(f"/api/assets/{asset['id']}").status_code, 404)
        self.assertEqual(
            self.client.get("/api/admin/assets").json()["total"],
            0,
        )
        self.assertEqual(
            self.client.get(
                "/api/admin/assets", params={"include_inactive": "true"}
            ).json()["total"],
            1,
        )

    def test_asset_rejects_taxonomy_from_different_parent(self) -> None:
        self.login()
        department_id, category_id, subcategory_id = self.create_taxonomy()
        other_department = self.client.post(
            "/api/departments",
            json={"department_name": "Mechanical", "department_code": "ME"},
        ).json()

        invalid = self.create_asset(
            other_department["id"], category_id, subcategory_id
        )
        self.assertEqual(invalid.status_code, 422)


class ExistingDatabaseMigrationTests(unittest.TestCase):
    def test_migration_preserves_legacy_assets_and_is_idempotent(self) -> None:
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        with engine.begin() as connection:
            connection.exec_driver_sql(
                """
                CREATE TABLE assets (
                    id INTEGER PRIMARY KEY,
                    asset_code TEXT NOT NULL UNIQUE,
                    asset_name TEXT NOT NULL,
                    department TEXT,
                    category TEXT,
                    subcategory TEXT,
                    supplier TEXT,
                    supplier_contact TEXT,
                    purchase_price NUMERIC,
                    purchase_date TEXT,
                    building TEXT,
                    room TEXT,
                    condition_status TEXT,
                    responsible_person TEXT,
                    created_at TEXT
                )
                """
            )
            connection.exec_driver_sql(
                """
                INSERT INTO assets
                    (id, asset_code, asset_name, department, category, subcategory,
                     condition_status)
                VALUES
                    (1, 'OLD-001', 'Legacy computer', 'CSE', 'Hardware', 'Laptop', 'Working'),
                    (2, 'OLD-002', 'Legacy board', 'E&TC', 'Boards', '', 'Working')
                """
            )

        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _record) -> None:
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        try:
            with patch.object(database, "engine", engine):
                database.initialize_database()
                database.initialize_database()
            with engine.connect() as connection:
                assets = connection.exec_driver_sql(
                    """
                    SELECT id, asset_code, asset_name, department, category, subcategory
                    FROM assets ORDER BY id
                    """
                ).all()
                self.assertEqual(
                    assets,
                    [
                        (1, "OLD-001", "Legacy computer", "CSE", "Hardware", "Laptop"),
                        (2, "OLD-002", "Legacy board", "E&TC", "Boards", ""),
                    ],
                )
                self.assertEqual(
                    connection.exec_driver_sql("SELECT COUNT(*) FROM departments").scalar_one(),
                    6,
                )
                self.assertEqual(
                    connection.exec_driver_sql("PRAGMA foreign_key_check").all(), []
                )
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
