const Database = require("better-sqlite3");

const db = new Database("assets.db");

db.pragma("journal_mode = WAL");

db.exec(`
    CREATE TABLE IF NOT EXISTS assets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        asset_code TEXT UNIQUE NOT NULL,
        asset_name TEXT NOT NULL,
        category TEXT,
        supplier TEXT,
        purchase_price REAL,
        purchase_date TEXT,
        building TEXT,
        department TEXT,
        room TEXT,
        condition_status TEXT DEFAULT 'Working',
        responsible_person TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
`);

const columns = db.prepare("PRAGMA table_info(assets)").all();
if (!columns.some(column => column.name === "subcategory")) {
    db.exec("ALTER TABLE assets ADD COLUMN subcategory TEXT");
}

module.exports = db;