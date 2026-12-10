-- Big Brew Inventory and Sales Management System
-- SQLite Database Schema (Phase 1)
-- Aligns with Appendix A and Section 6/7 Data Integrity Requirements



CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE
        CHECK (length(trim(username)) >= 3 AND length(username) <= 80),
    full_name TEXT NOT NULL
        CHECK (length(trim(full_name)) > 0 AND length(full_name) <= 120),
    password_hash TEXT NOT NULL
        CHECK (length(password_hash) > 0 AND length(password_hash) <= 255),
    role TEXT NOT NULL
        CHECK (role IN ('admin', 'cashier')),
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (typeof(is_active) = 'integer' AND is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        CHECK (length(trim(created_at)) > 0)
);

CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
        CHECK (length(trim(name)) > 0 AND length(name) <= 120),
    business_contact TEXT NOT NULL
        CHECK (length(trim(business_contact)) > 0 AND length(business_contact) <= 150),
    notes TEXT NOT NULL DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (typeof(is_active) = 'integer' AND is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        CHECK (length(trim(created_at)) > 0)
);

CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_code TEXT NOT NULL UNIQUE
        CHECK (length(trim(product_code)) > 0 AND length(product_code) <= 40),
    name TEXT NOT NULL
        CHECK (length(trim(name)) > 0 AND length(name) <= 120),
    category TEXT NOT NULL DEFAULT 'Specialty'
        CHECK (category IN (
            'Iced Coffee',
            'Milk Tea',
            'Fruit Tea',
            'Praf',
            'Chocolate Drinks',
            'Specialty',
            'Coffee Beans',
            'Tea & Powders',
            'Cups & Packaging',
            'Syrups & Dairy'
        )),
    item_type TEXT NOT NULL DEFAULT 'BEVERAGE'
        CHECK (item_type IN ('BEVERAGE', 'INGREDIENT')),
    cup_size TEXT NOT NULL DEFAULT 'N/A'
        CHECK (cup_size IN ('Medio', 'Grande', 'Hot', 'N/A')),
    unit TEXT NOT NULL DEFAULT 'cup'
        CHECK (length(trim(unit)) > 0 AND length(unit) <= 30),
    unit_price DECIMAL(10,2) NOT NULL
        CHECK (typeof(unit_price) IN ('integer', 'real') AND unit_price >= 0),
    quantity_in_stock INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(quantity_in_stock) = 'integer' AND quantity_in_stock >= 0),
    reorder_level INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(reorder_level) = 'integer' AND reorder_level >= 0),
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (typeof(is_active) = 'integer' AND is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        CHECK (length(trim(created_at)) > 0)
);

CREATE TABLE IF NOT EXISTS product_ingredients (
    recipe_id INTEGER PRIMARY KEY AUTOINCREMENT,
    beverage_product_id INTEGER NOT NULL,
    ingredient_product_id INTEGER NOT NULL,
    quantity_per_sale INTEGER NOT NULL
        CHECK (typeof(quantity_per_sale) = 'integer' AND quantity_per_sale > 0),
    UNIQUE (beverage_product_id, ingredient_product_id),
    CHECK (beverage_product_id != ingredient_product_id),
    FOREIGN KEY (beverage_product_id) REFERENCES products(product_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (ingredient_product_id) REFERENCES products(product_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

CREATE TABLE IF NOT EXISTS sales (
    sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    sale_datetime TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        CHECK (length(trim(sale_datetime)) > 0),
    total_amount DECIMAL(12,2) NOT NULL
        CHECK (typeof(total_amount) IN ('integer', 'real') AND total_amount >= 0),
    status TEXT NOT NULL DEFAULT 'COMPLETED'
        CHECK (status IN ('COMPLETED', 'VOID')),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

CREATE TABLE IF NOT EXISTS sale_items (
    sale_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL
        CHECK (typeof(quantity) = 'integer' AND quantity > 0),
    unit_price_at_sale DECIMAL(10,2) NOT NULL
        CHECK (typeof(unit_price_at_sale) IN ('integer', 'real') AND unit_price_at_sale >= 0),
    cup_size_at_sale TEXT NOT NULL DEFAULT 'N/A'
        CHECK (cup_size_at_sale IN ('Medio', 'Grande', 'Hot', 'N/A')),
    line_subtotal DECIMAL(12,2) NOT NULL
        CHECK (typeof(line_subtotal) IN ('integer', 'real') AND line_subtotal >= 0),
    FOREIGN KEY (sale_id) REFERENCES sales(sale_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

CREATE TABLE IF NOT EXISTS restocks (
    restock_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    supplier_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    received_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        CHECK (length(trim(received_at)) > 0),
    quantity_received INTEGER NOT NULL
        CHECK (typeof(quantity_received) = 'integer' AND quantity_received > 0),
    notes TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (product_id) REFERENCES products(product_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- Indexes for frequent queries and reports
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);
CREATE INDEX IF NOT EXISTS idx_products_item_type ON products(item_type);
CREATE INDEX IF NOT EXISTS idx_products_active ON products(is_active);
CREATE INDEX IF NOT EXISTS idx_sales_datetime ON sales(sale_datetime);
CREATE INDEX IF NOT EXISTS idx_sales_user_id ON sales(user_id);
CREATE INDEX IF NOT EXISTS idx_sale_items_sale_id ON sale_items(sale_id);
CREATE INDEX IF NOT EXISTS idx_sale_items_product_id ON sale_items(product_id);
CREATE INDEX IF NOT EXISTS idx_restocks_product_id ON restocks(product_id);
CREATE INDEX IF NOT EXISTS idx_restocks_supplier_id ON restocks(supplier_id);
CREATE INDEX IF NOT EXISTS idx_restocks_received_at ON restocks(received_at);
