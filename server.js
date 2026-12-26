// =============================================
// PCU SMART COLLEGE ASSET MANAGEMENT SYSTEM
// BACKEND SERVER
// =============================================


// =============================================
// IMPORT MODULES
// =============================================

const express = require("express");
const session = require("express-session");
const path = require("path");
const QRCode = require("qrcode");
const fs = require("fs");
const crypto = require("crypto");

require("dotenv").config();

const db = require("./database");

const app = express();
const PORT = process.env.PORT || 3000;


// =============================================
// ENVIRONMENT VARIABLES
// =============================================

const ADMIN_ID = process.env.ADMIN_ID;
const ADMIN_PASSWORD_HASH = process.env.ADMIN_PASSWORD_HASH;
const SESSION_SECRET = process.env.SESSION_SECRET;
const PUBLIC_APP_URL = (
    process.env.PUBLIC_APP_URL || "http://localhost:5173"
).replace(/\/+$/, "");

function parseAdminPasswordHash(encodedHash) {

    if (typeof encodedHash !== "string") {
        throw new Error("ADMIN_PASSWORD_HASH is required.");
    }

    const parts = encodedHash.split("$");

    if (
        parts.length !== 6 ||
        parts[0] !== "scrypt" ||
        parts[1] !== "32768" ||
        parts[2] !== "8" ||
        parts[3] !== "1"
    ) {
        throw new Error("ADMIN_PASSWORD_HASH has an unsupported format.");
    }

    const salt = Buffer.from(parts[4], "base64url");
    const key = Buffer.from(parts[5], "base64url");

    if (salt.length !== 16 || key.length !== 64) {
        throw new Error("ADMIN_PASSWORD_HASH has invalid salt or key data.");
    }

    return { salt, key };
}

const parsedAdminPasswordHash = parseAdminPasswordHash(ADMIN_PASSWORD_HASH);

if (!ADMIN_ID || !SESSION_SECRET || SESSION_SECRET.length < 32) {
    throw new Error("Admin ID and a session secret of at least 32 characters are required.");
}

function verifyAdminPassword(password) {

    return new Promise((resolve, reject) => {

        crypto.scrypt(
            password,
            parsedAdminPasswordHash.salt,
            parsedAdminPasswordHash.key.length,
            {
                N: 32768,
                r: 8,
                p: 1,
                maxmem: 64 * 1024 * 1024
            },
            (error, derivedKey) => {

                if (error) {
                    return reject(error);
                }

                resolve(
                    crypto.timingSafeEqual(
                        derivedKey,
                        parsedAdminPasswordHash.key
                    )
                );

            }
        );

    });
}


// =============================================
// DATABASE MIGRATION
// =============================================

const columns = db.prepare(
    "PRAGMA table_info(assets)"
).all();

const hasSupplierContact = columns.some(
    column => column.name === "supplier_contact"
);

if (!hasSupplierContact) {

    db.exec(`
        ALTER TABLE assets
        ADD COLUMN supplier_contact TEXT
    `);

    console.log("supplier_contact column added successfully!");

} else {

    console.log("supplier_contact column already exists!");

}


// =============================================
// QR CODE DIRECTORY
// =============================================

const qrDirectory = path.join(
    __dirname,
    "public",
    "qrcodes"
);

fs.mkdirSync(qrDirectory, {
    recursive: true
});


// =============================================
// QR CODE GENERATION
// =============================================

async function generateAssetQR(assetId) {

    const assetUrl =
        `${PUBLIC_APP_URL}/assets/${assetId}`;

    const qrPath = path.join(
        qrDirectory,
        `asset-${assetId}.png`
    );

    await QRCode.toFile(qrPath, assetUrl, {
        width: 400,
        margin: 2
    });

    return `/qrcodes/asset-${assetId}.png`;
}


// =============================================
// EXPRESS CONFIGURATION
// =============================================

app.set("view engine", "ejs");

app.set(
    "views",
    path.join(__dirname, "views")
);

app.use(express.urlencoded({
    extended: false
}));

app.use(express.json());

app.use(express.static(
    path.join(__dirname, "public")
));


// =============================================
// SESSION CONFIGURATION
// =============================================

app.use(session({

    secret: SESSION_SECRET,

    resave: false,

    saveUninitialized: false,

    cookie: {
        httpOnly: true,
        sameSite: "lax",
        secure: process.env.NODE_ENV === "production",
        maxAge: 30 * 60 * 1000
    }

}));


// =============================================
// ADMIN AUTHENTICATION MIDDLEWARE
// =============================================

function requireAdmin(req, res, next) {

    if (req.session && req.session.isAdmin) {
        return next();
    }

    return res.redirect("/admin/login");

}


// =============================================
// ADMIN LOGIN PAGE
// =============================================

app.get("/admin/login", (req, res) => {

    if (req.session.isAdmin) {
        return res.redirect("/admin/dashboard");
    }

    res.render("admin-login", {
        error: null
    });

});


// =============================================
// ADMIN LOGIN PROCESS
// =============================================

app.post("/admin/login", async (req, res) => {

    const { adminId, password } = req.body;

    const submittedId =
        typeof adminId === "string" ? Buffer.from(adminId, "utf8") : Buffer.alloc(0);
    const expectedId = Buffer.from(ADMIN_ID, "utf8");
    const validId =
        submittedId.length === expectedId.length &&
        crypto.timingSafeEqual(submittedId, expectedId);
    let validPassword = false;

    if (typeof password === "string" && password.length <= 256) {

        try {

            validPassword = await verifyAdminPassword(password);

        } catch (error) {

            console.error("Password verification error:", error);

            return res.status(500).send(
                "Unable to verify administrator credentials."
            );

        }

    }

    if (!validId || !validPassword) {

        return res.status(401).render("admin-login", {
            error: "Invalid Admin ID or Password."
        });

    }

    req.session.regenerate((error) => {

        if (error) {

            console.error("Session error:", error);

            return res.status(500).send(
                "Unable to create admin session."
            );

        }

        req.session.isAdmin = true;

        req.session.save((error) => {

            if (error) {

                console.error(error);

                return res.status(500).send(
                    "Unable to save admin session."
                );

            }

            res.redirect("/admin/dashboard");

        });

    });

});


// =============================================
// ADMIN DASHBOARD
// =============================================

app.get("/admin/dashboard", requireAdmin, (req, res) => {

    try {

        const totalAssets = db.prepare(`
            SELECT COUNT(*) AS total
            FROM assets
        `).get().total;

        res.render("admin-dashboard", {
            totalAssets
        });

    } catch (error) {

        console.error("Admin dashboard error:", error);

        res.status(500).send(
            "Unable to load admin dashboard."
        );

    }

});


// =============================================
// ADMIN LOGOUT
// =============================================

app.post("/admin/logout", requireAdmin, (req, res) => {

    req.session.destroy((error) => {

        if (error) {

            console.error(error);

            return res.status(500).send(
                "Logout failed."
            );

        }

        res.clearCookie("connect.sid");

        res.redirect("/");

    });

});


// =============================================
// MAIN WEBSITE DASHBOARD
// =============================================

app.get("/", (req, res) => {

    res.redirect(`${PUBLIC_APP_URL}/`);

});


// =============================================
// DISPLAY ALL ASSETS
// =============================================

app.get("/assets", (req, res) => {

    try {

        const assets = db.prepare(`
            SELECT id, asset_code, asset_name, department, room
            FROM assets
            ORDER BY id DESC
        `).all();

        res.render("assets", {
            assets
        });

    } catch (error) {

        console.error("Assets loading error:", error);

        res.status(500).send(
            "Unable to load assets."
        );

    }

});


// =============================================
// ADD ASSET - DISPLAY FORM
// ADMIN ONLY
// =============================================

app.get("/add-asset", requireAdmin, (req, res) => {

    res.render("add-asset");

});


// =============================================
// ADD ASSET - SAVE TO DATABASE
// ADMIN ONLY
// =============================================

app.post("/add-asset", requireAdmin, async (req, res) => {

    const {
        asset_name,
        category,
        supplier,
        supplier_contact,
        purchase_price,
        purchase_date,
        building,
        department,
        room
    } = req.body;

    if (
        typeof asset_name !== "string" ||
        !asset_name.trim()
    ) {

        return res.status(400).send(
            "Asset name is required."
        );

    }

    const price =
        purchase_price === "" || purchase_price == null
            ? null
            : Number(purchase_price);

    if (
        price !== null &&
        (!Number.isFinite(price) || price < 0)
    ) {

        return res.status(400).send(
            "Invalid purchase price."
        );

    }

    try {

        const nextId = db.prepare(`
            SELECT COALESCE(MAX(id), 0) + 1 AS nextId
            FROM assets
        `).get().nextId;

        const assetCode =
            "ASSET-" + String(nextId).padStart(4, "0");

        const result = db.prepare(`
            INSERT INTO assets (
                asset_code,
                asset_name,
                category,
                supplier,
                supplier_contact,
                purchase_price,
                purchase_date,
                building,
                department,
                room
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        `).run(

            assetCode,
            asset_name.trim(),
            category || "",
            supplier || "",
            supplier_contact || "",
            price,
            purchase_date || "",
            building || "",
            department || "",
            room || ""

        );

        const assetId = result.lastInsertRowid;

        try {

            await generateAssetQR(assetId);

        } catch (qrError) {

            console.error(
                "QR generation error:",
                qrError
            );

        }

        res.redirect(`/asset/${assetId}`);

    } catch (error) {

        console.error(
            "Asset registration error:",
            error
        );

        res.status(500).send(
            "Unable to save asset. Check terminal."
        );

    }

});


// =============================================
// EDIT ASSET - DISPLAY FORM
// ADMIN ONLY
// =============================================

app.get("/edit-asset/:id", requireAdmin, (req, res) => {

    const id = Number(req.params.id);

    if (!Number.isInteger(id) || id < 1) {

        return res.status(400).send(
            "Invalid asset ID."
        );

    }

    try {

        const asset = db.prepare(`
            SELECT id
            FROM assets
            WHERE id = ?
        `).get(id);

        if (!asset) {

            return res.status(404).send(
                "Asset not found."
            );

        }

        res.render("edit-asset", {
            asset
        });

    } catch (error) {

        console.error("Edit asset error:", error);

        res.status(500).send(
            "Unable to load asset details."
        );

    }

});


// =============================================
// EDIT ASSET - UPDATE DATABASE
// ADMIN ONLY
// =============================================

app.post("/edit-asset/:id", requireAdmin, (req, res) => {

    const id = Number(req.params.id);

    if (!Number.isInteger(id) || id < 1) {

        return res.status(400).send(
            "Invalid asset ID."
        );

    }

    const {
        asset_name,
        category,
        supplier,
        supplier_contact,
        purchase_price,
        purchase_date,
        building,
        department,
        room
    } = req.body;

    if (
        typeof asset_name !== "string" ||
        !asset_name.trim()
    ) {

        return res.status(400).send(
            "Asset name is required."
        );

    }

    const price =
        purchase_price === "" || purchase_price == null
            ? null
            : Number(purchase_price);

    if (
        price !== null &&
        (!Number.isFinite(price) || price < 0)
    ) {

        return res.status(400).send(
            "Invalid purchase price."
        );

    }

    try {

        const existingAsset = db.prepare(`
            SELECT id
            FROM assets
            WHERE id = ?
        `).get(id);

        if (!existingAsset) {

            return res.status(404).send(
                "Asset not found."
            );

        }

        const result = db.prepare(`
            UPDATE assets
            SET
                asset_name = ?,
                category = ?,
                supplier = ?,
                supplier_contact = ?,
                purchase_price = ?,
                purchase_date = ?,
                building = ?,
                department = ?,
                room = ?
            WHERE id = ?
        `).run(

            asset_name.trim(),
            category || "",
            supplier || "",
            supplier_contact || "",
            price,
            purchase_date || "",
            building || "",
            department || "",
            room || "",
            id

        );

        if (result.changes !== 1) {

            return res.status(500).send(
                "Asset update failed."
            );

        }

        res.redirect(`/asset/${id}`);

    } catch (error) {

        console.error("Asset update error:", error);

        res.status(500).send(
            "Failed to update asset."
        );

    }

});


// =============================================
// DELETE ASSET
// ADMIN ONLY
// =============================================

app.post(
    "/admin/delete-asset/:id",
    requireAdmin,
    (req, res) => {

        const id = Number(req.params.id);

        if (!Number.isInteger(id) || id < 1) {

            return res.status(400).send(
                "Invalid asset ID."
            );

        }

        try {

            const asset = db.prepare(`
                SELECT id
                FROM assets
                WHERE id = ?
            `).get(id);

            if (!asset) {

                return res.status(404).send(
                    "Asset not found."
                );

            }

            db.prepare(`
                DELETE FROM assets
                WHERE id = ?
            `).run(id);

            const qrPath = path.join(
                qrDirectory,
                `asset-${id}.png`
            );

            if (fs.existsSync(qrPath)) {
                fs.unlinkSync(qrPath);
            }

            res.redirect("/admin/dashboard");

        } catch (error) {

            console.error("Delete asset error:", error);

            res.status(500).send(
                "Unable to delete asset."
            );

        }

    }
);


// =============================================
// DISPLAY INDIVIDUAL ASSET DETAILS
// PUBLIC ACCESS
// =============================================

app.get("/asset/:id", (req, res) => {

    const id = Number(req.params.id);

    if (!Number.isInteger(id) || id < 1) {

        return res.status(400).send(
            "Invalid asset ID."
        );

    }

    try {

        const asset = db.prepare(`
            SELECT *
            FROM assets
            WHERE id = ?
        `).get(id);

        if (!asset) {

            return res.status(404).send(
                "Asset not found."
            );

        }

        return res.redirect(`${PUBLIC_APP_URL}/assets/${id}`);

    } catch (error) {

        console.error("Asset details error:", error);

        res.status(500).send(
            "Unable to display asset details."
        );

    }

});


// =============================================
// GENERATE ASSET QR IMAGE
// =============================================

app.get("/asset/:id/qr", async (req, res) => {

    const id = Number(req.params.id);

    if (!Number.isInteger(id) || id < 1) {

        return res.status(400).send(
            "Invalid asset ID."
        );

    }

    try {

        const asset = db.prepare(`
            SELECT id
            FROM assets
            WHERE id = ?
        `).get(id);

        if (!asset) {

            return res.status(404).send(
                "Asset not found."
            );

        }

        const assetUrl = `${PUBLIC_APP_URL}/assets/${id}`;
        const qrImage = await QRCode.toBuffer(assetUrl, {
            width: 400,
            margin: 2
        });

        res.type("png").send(qrImage);

    } catch (error) {

        console.error("QR generation error:", error);

        res.status(500).send(
            "Unable to generate asset QR code."
        );

    }

});


// =============================================
// 404 PAGE
// =============================================

app.use((req, res) => {

    res.status(404).send(
        "404 - Page not found."
    );

});


// =============================================
// START SERVER
// =============================================

app.listen(PORT, () => {

    console.log("------------------------------------");
    console.log("PCU SMART COLLEGE ASSET MANAGEMENT");
    console.log("------------------------------------");
    console.log(`Server running at http://localhost:${PORT}`);
    console.log("Admin Login: http://localhost:" + PORT + "/admin/login");
    console.log("------------------------------------");

});