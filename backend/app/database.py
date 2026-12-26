from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import PROJECT_ROOT, get_settings


class Base(DeclarativeBase):
    pass


def _database_url() -> str:
    configured_url = get_settings().database_url
    if configured_url:
        return configured_url
    return f"sqlite:///{(PROJECT_ROOT / 'assets.db').as_posix()}"


DATABASE_URL = _database_url()
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(connection, _record) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def initialize_database() -> None:
    from app.models import Asset, Category, Department, Subcategory

    Base.metadata.create_all(bind=engine)
    if "assets" not in inspect(engine).get_table_names():
        return

    column_definitions = {
        "supplier_contact": "TEXT",
        "subcategory": "TEXT",
        "department_id": "INTEGER REFERENCES departments(id)",
        "category_id": "INTEGER REFERENCES categories(id)",
        "subcategory_id": "INTEGER REFERENCES subcategories(id)",
        "responsible_person_contact": "TEXT",
        "description": "TEXT",
        "image_path": "TEXT",
        "is_active": "INTEGER NOT NULL DEFAULT 1",
        "updated_at": "TEXT",
    }

    department_seeds = (
        ("ENTC", "ENTC"),
        ("Mechanical", "MECH"),
        ("Mechatronics", "MCT"),
        ("CSE", "CSE"),
        ("AIDS", "AIDS"),
        ("AIML", "AIML"),
    )

    with engine.begin() as connection:
        columns = {
            column["name"] for column in inspect(connection).get_columns("assets")
        }
        for column_name, definition in column_definitions.items():
            if column_name not in columns:
                connection.execute(
                    text(f"ALTER TABLE assets ADD COLUMN {column_name} {definition}")
                )

        for department_name, department_code in department_seeds:
            connection.execute(
                text(
                    "INSERT OR IGNORE INTO departments "
                    "(department_name, department_code, is_active) "
                    "VALUES (:name, :code, 1)"
                ),
                {"name": department_name, "code": department_code},
            )

        department_rows = connection.execute(
            text("SELECT id, department_name, department_code FROM departments")
        ).mappings().all()
        department_ids = {}
        for department in department_rows:
            department_ids[department["department_name"].strip().casefold()] = department[
                "id"
            ]
            department_ids[department["department_code"].strip().casefold()] = department[
                "id"
            ]

        asset_rows = connection.execute(
            text(
                "SELECT id, department, category, subcategory, department_id, "
                "category_id, subcategory_id FROM assets"
            )
        ).mappings().all()

        category_rows = connection.execute(
            text("SELECT id, category_name, department_id FROM categories")
        ).mappings().all()
        known_categories = {
            row["category_name"].strip().casefold() for row in category_rows
        }
        for asset in asset_rows:
            category_name = (asset["category"] or "").strip()
            normalized_name = category_name.casefold()
            if category_name and normalized_name not in known_categories:
                connection.execute(
                    text(
                        "INSERT INTO categories (department_id, category_name, is_active) "
                        "VALUES (NULL, :name, 1)"
                    ),
                    {"name": category_name},
                )
                known_categories.add(normalized_name)

            if asset["department_id"] is None:
                normalized_department = (asset["department"] or "").strip().casefold()
                department_id = department_ids.get(normalized_department)
                if department_id is not None:
                    connection.execute(
                        text("UPDATE assets SET department_id = :department_id WHERE id = :id"),
                        {"department_id": department_id, "id": asset["id"]},
                    )

        categories_by_name = {}
        for row in connection.execute(
            text("SELECT id, category_name, department_id FROM categories")
        ).mappings():
            categories_by_name.setdefault(
                row["category_name"].strip().casefold(), []
            ).append(row)

        for asset in asset_rows:
            if asset["category_id"] is not None:
                continue
            category_name = (asset["category"] or "").strip().casefold()
            candidates = categories_by_name.get(category_name, [])
            unassigned = [row for row in candidates if row["department_id"] is None]
            matching_department = [
                row
                for row in candidates
                if asset["department_id"] is not None
                and row["department_id"] == asset["department_id"]
            ]
            selected = (
                matching_department[0]
                if len(matching_department) == 1
                else unassigned[0]
                if len(unassigned) == 1
                else candidates[0]
                if len(candidates) == 1
                else None
            )
            if selected is not None:
                connection.execute(
                    text("UPDATE assets SET category_id = :category_id WHERE id = :id"),
                    {"category_id": selected["id"], "id": asset["id"]},
                )

        subcategory_rows = connection.execute(
            text("SELECT id, category_id, subcategory_name FROM subcategories")
        ).mappings().all()
        known_subcategories = {
            (row["category_id"], row["subcategory_name"].strip().casefold()): row["id"]
            for row in subcategory_rows
        }
        linked_assets = connection.execute(
            text(
                "SELECT id, category_id, subcategory, subcategory_id "
                "FROM assets WHERE category_id IS NOT NULL"
            )
        ).mappings().all()
        for asset in linked_assets:
            if asset["subcategory_id"] is not None:
                continue
            subcategory_name = (asset["subcategory"] or "").strip()
            if not subcategory_name:
                continue
            key = (asset["category_id"], subcategory_name.casefold())
            subcategory_id = known_subcategories.get(key)
            if subcategory_id is None:
                result = connection.execute(
                    text(
                        "INSERT INTO subcategories "
                        "(category_id, subcategory_name, is_active) "
                        "VALUES (:category_id, :name, 1)"
                    ),
                    {"category_id": asset["category_id"], "name": subcategory_name},
                )
                subcategory_id = result.lastrowid
                known_subcategories[key] = subcategory_id
            connection.execute(
                text("UPDATE assets SET subcategory_id = :subcategory_id WHERE id = :id"),
                {"subcategory_id": subcategory_id, "id": asset["id"]},
            )

        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_assets_department_id "
                "ON assets (department_id)"
            )
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_assets_category_id ON assets (category_id)"
            )
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_assets_subcategory_id "
                "ON assets (subcategory_id)"
            )
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_assets_condition_status "
                "ON assets (condition_status)"
            )
        )

        violations = connection.exec_driver_sql("PRAGMA foreign_key_check").all()
        if violations:
            raise RuntimeError(f"Database migration produced foreign-key violations: {violations}")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
