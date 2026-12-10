# Big Brew Inventory and Sales Management System — Database Design

## 1. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    USERS {
        INTEGER user_id PK
        TEXT username UK
        TEXT full_name
        TEXT password_hash
        TEXT role
        INTEGER is_active
        TEXT created_at
    }

    SUPPLIERS {
        INTEGER supplier_id PK
        TEXT name UK
        TEXT business_contact
        TEXT notes
        INTEGER is_active
        TEXT created_at
    }

    PRODUCTS {
        INTEGER product_id PK
        TEXT product_code UK
        TEXT name
        TEXT category
        TEXT item_type
        TEXT cup_size
        TEXT unit
        DECIMAL unit_price
        INTEGER quantity_in_stock
        INTEGER reorder_level
        INTEGER is_active
        TEXT created_at
    }

    PRODUCT_INGREDIENTS {
        INTEGER recipe_id PK
        INTEGER beverage_product_id FK
        INTEGER ingredient_product_id FK
        INTEGER quantity_per_sale
    }

    SALES {
        INTEGER sale_id PK
        INTEGER user_id FK
        TEXT sale_datetime
        DECIMAL total_amount
        TEXT status
    }

    SALE_ITEMS {
        INTEGER sale_item_id PK
        INTEGER sale_id FK
        INTEGER product_id FK
        INTEGER quantity
        DECIMAL unit_price_at_sale
        TEXT cup_size_at_sale
        DECIMAL line_subtotal
    }

    RESTOCKS {
        INTEGER restock_id PK
        INTEGER product_id FK
        INTEGER supplier_id FK
        INTEGER user_id FK
        TEXT received_at
        INTEGER quantity_received
        TEXT notes
    }

    USERS ||--o{ SALES : "records"
    USERS ||--o{ RESTOCKS : "logs"
    SUPPLIERS ||--o{ RESTOCKS : "supplies"
    PRODUCTS ||--o{ RESTOCKS : "replenishes"
    SALES ||--|{ SALE_ITEMS : "contains"
    PRODUCTS ||--o{ SALE_ITEMS : "sold_as"
    PRODUCTS ||--o{ PRODUCT_INGREDIENTS : "beverage_recipe"
    PRODUCTS ||--o{ PRODUCT_INGREDIENTS : "ingredient_consumed"
```

### Additional Entity & Client-Specific Extensions
In addition to the six minimum entities from Appendix A (`users`, `suppliers`, `products`, `sales`, `sale_items`, `restocks`), the schema includes:
- **`product_ingredients`**: Links a beverage product (`beverage_product_id`) to its required cup and ingredient products (`ingredient_product_id`) with `quantity_per_sale` per drink size (`Medio`, `Grande`, `Hot`). This supports Big Brew's confirmed client requirement to **track ingredients and cups sold by size** and complements **low-stock alerts for coffee beans** (`products.category = 'Coffee Beans'`).
- **Domain attributes on `products` and `sale_items`**: `category`, `item_type` (`BEVERAGE` vs `INGREDIENT`), `cup_size` (`Medio`, `Grande`, `Hot`, `N/A`), `unit`, and `cup_size_at_sale` preserve historical size reporting even if a product record is later updated.

---

## 2. Data Dictionary

### 2.1 `users`
Stores authenticated staff accounts and role permissions (`admin` and `cashier`).

| Field | Data Type | Key | Nullability | Default / Constraints | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `user_id` | `INTEGER` | PK | `NOT NULL` | `PRIMARY KEY AUTOINCREMENT` | Unique internal identifier for each user account |
| `username` | `TEXT` | UK | `NOT NULL` | `UNIQUE`, `CHECK (length(trim(username)) >= 3 AND length(username) <= 80)` | Unique login username |
| `full_name` | `TEXT` | — | `NOT NULL` | `CHECK (length(trim(full_name)) > 0 AND length(full_name) <= 120)` | Staff display name shown in sales and restock logs |
| `password_hash` | `TEXT` | — | `NOT NULL` | `CHECK (length(password_hash) > 0 AND length(password_hash) <= 255)` | Salted Werkzeug password hash (never plaintext) |
| `role` | `TEXT` | — | `NOT NULL` | `CHECK (role IN ('admin', 'cashier'))` | Role controlling route and action authorization |
| `is_active` | `INTEGER` | — | `NOT NULL` | `DEFAULT 1`, `CHECK (typeof(is_active) = 'integer' AND is_active IN (0, 1))` | Account active flag (`1` active, `0` deactivated) |
| `created_at` | `TEXT` | — | `NOT NULL` | `DEFAULT (datetime('now', 'localtime'))` | Timestamp when the user account was created |

### 2.2 `suppliers`
Stores beverage, cup, and coffee bean supplier records.

| Field | Data Type | Key | Nullability | Default / Constraints | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `supplier_id` | `INTEGER` | PK | `NOT NULL` | `PRIMARY KEY AUTOINCREMENT` | Unique internal identifier for each supplier |
| `name` | `TEXT` | UK | `NOT NULL` | `UNIQUE`, `CHECK (length(trim(name)) > 0 AND length(name) <= 120)` | Unique supplier business name |
| `business_contact` | `TEXT` | — | `NOT NULL` | `CHECK (length(trim(business_contact)) > 0 AND length(business_contact) <= 150)` | Supplier contact person, phone, or business email |
| `notes` | `TEXT` | — | `NOT NULL` | `DEFAULT ''` | Optional supply notes (e.g., delivery schedule or items supplied) |
| `is_active` | `INTEGER` | — | `NOT NULL` | `DEFAULT 1`, `CHECK (typeof(is_active) = 'integer' AND is_active IN (0, 1))` | Logical archive flag (`1` active, `0` archived) |
| `created_at` | `TEXT` | — | `NOT NULL` | `DEFAULT (datetime('now', 'localtime'))` | Timestamp when the supplier record was created |

### 2.3 `products`
Stores sellable beverages and tracked stock items (coffee beans, tea bases, syrups, and cups by size).

| Field | Data Type | Key | Nullability | Default / Constraints | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `product_id` | `INTEGER` | PK | `NOT NULL` | `PRIMARY KEY AUTOINCREMENT` | Unique internal identifier for each product |
| `product_code` | `TEXT` | UK | `NOT NULL` | `UNIQUE`, `CHECK (length(trim(product_code)) > 0 AND length(product_code) <= 40)` | Unique SKU / product code (e.g., `BB-IC-01M`) |
| `name` | `TEXT` | — | `NOT NULL` | `CHECK (length(trim(name)) > 0 AND length(name) <= 120)` | Product display name |
| `category` | `TEXT` | — | `NOT NULL` | `DEFAULT 'Specialty'`, `CHECK (category IN ('Iced Coffee', 'Milk Tea', 'Fruit Tea', 'Praf', 'Chocolate Drinks', 'Specialty', 'Coffee Beans', 'Tea & Powders', 'Cups & Packaging', 'Syrups & Dairy'))` | Menu or inventory category (used for Coffee Beans low-stock alerts and filtering) |
| `item_type` | `TEXT` | — | `NOT NULL` | `DEFAULT 'BEVERAGE'`, `CHECK (item_type IN ('BEVERAGE', 'INGREDIENT'))` | Distinguishes counter beverages from raw ingredients/cups |
| `cup_size` | `TEXT` | — | `NOT NULL` | `DEFAULT 'N/A'`, `CHECK (cup_size IN ('Medio', 'Grande', 'Hot', 'N/A'))` | Beverage or cup size (`Medio` 16oz, `Grande` 22oz, `Hot` 12oz, or `N/A`) |
| `unit` | `TEXT` | — | `NOT NULL` | `DEFAULT 'cup'`, `CHECK (length(trim(unit)) > 0 AND length(unit) <= 30)` | Measurement unit (`cup`, `shot`, `piece`, `serving`, `pump`) |
| `unit_price` | `DECIMAL(10,2)` | — | `NOT NULL` | `CHECK (typeof(unit_price) IN ('integer', 'real') AND unit_price >= 0)` | Current selling or unit reference price |
| `quantity_in_stock` | `INTEGER` | — | `NOT NULL` | `DEFAULT 0`, `CHECK (typeof(quantity_in_stock) = 'integer' AND quantity_in_stock >= 0)` | Current available on-hand quantity (non-negative whole number) |
| `reorder_level` | `INTEGER` | — | `NOT NULL` | `DEFAULT 0`, `CHECK (typeof(reorder_level) = 'integer' AND reorder_level >= 0)` | Threshold at or below which low-stock alerts trigger |
| `is_active` | `INTEGER` | — | `NOT NULL` | `DEFAULT 1`, `CHECK (typeof(is_active) = 'integer' AND is_active IN (0, 1))` | Logical archive flag (`1` active, `0` archived) |
| `created_at` | `TEXT` | — | `NOT NULL` | `DEFAULT (datetime('now', 'localtime'))` | Timestamp when the product was added |

### 2.4 `product_ingredients`
Maps beverage products to the cups, coffee beans, tea bases, and syrups consumed per cup size sold.

| Field | Data Type | Key | Nullability | Default / Constraints | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `recipe_id` | `INTEGER` | PK | `NOT NULL` | `PRIMARY KEY AUTOINCREMENT` | Unique identifier for each recipe ingredient mapping |
| `beverage_product_id` | `INTEGER` | FK, UK | `NOT NULL` | `FOREIGN KEY -> products(product_id) ON DELETE RESTRICT`, `UNIQUE (beverage_product_id, ingredient_product_id)`, `CHECK (beverage_product_id != ingredient_product_id)` | Beverage product being sold |
| `ingredient_product_id` | `INTEGER` | FK, UK | `NOT NULL` | `FOREIGN KEY -> products(product_id) ON DELETE RESTRICT` | Cup or ingredient item consumed when one beverage unit is sold |
| `quantity_per_sale` | `INTEGER` | — | `NOT NULL` | `CHECK (typeof(quantity_per_sale) = 'integer' AND quantity_per_sale > 0)` | Whole-number units of the ingredient/cup used per beverage sold |

### 2.5 `sales`
Stores sales transaction headers.

| Field | Data Type | Key | Nullability | Default / Constraints | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `sale_id` | `INTEGER` | PK | `NOT NULL` | `PRIMARY KEY AUTOINCREMENT` | Unique transaction ID |
| `user_id` | `INTEGER` | FK | `NOT NULL` | `FOREIGN KEY -> users(user_id) ON DELETE RESTRICT` | Staff member who recorded the sale |
| `sale_datetime` | `TEXT` | — | `NOT NULL` | `DEFAULT (datetime('now', 'localtime'))`, `CHECK (length(trim(sale_datetime)) > 0)` | Date and time when the sale occurred |
| `total_amount` | `DECIMAL(12,2)` | — | `NOT NULL` | `CHECK (typeof(total_amount) IN ('integer', 'real') AND total_amount >= 0)` | Total transaction amount equal to the sum of `sale_items.line_subtotal` |
| `status` | `TEXT` | — | `NOT NULL` | `DEFAULT 'COMPLETED'`, `CHECK (status IN ('COMPLETED', 'VOID'))` | Transaction completion status |

### 2.6 `sale_items`
Stores individual line items belonging to each sale, preserving unit price and cup size at the time of sale.

| Field | Data Type | Key | Nullability | Default / Constraints | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `sale_item_id` | `INTEGER` | PK | `NOT NULL` | `PRIMARY KEY AUTOINCREMENT` | Unique identifier for each sale line item |
| `sale_id` | `INTEGER` | FK | `NOT NULL` | `FOREIGN KEY -> sales(sale_id) ON DELETE CASCADE` | Parent sale transaction ID |
| `product_id` | `INTEGER` | FK | `NOT NULL` | `FOREIGN KEY -> products(product_id) ON DELETE RESTRICT` | Sold product reference |
| `quantity` | `INTEGER` | — | `NOT NULL` | `CHECK (typeof(quantity) = 'integer' AND quantity > 0)` | Whole-number quantity sold (must be > 0) |
| `unit_price_at_sale` | `DECIMAL(10,2)` | — | `NOT NULL` | `CHECK (typeof(unit_price_at_sale) IN ('integer', 'real') AND unit_price_at_sale >= 0)` | Snapshot of product `unit_price` when sold so history stays immutable |
| `cup_size_at_sale` | `TEXT` | — | `NOT NULL` | `DEFAULT 'N/A'`, `CHECK (cup_size_at_sale IN ('Medio', 'Grande', 'Hot', 'N/A'))` | Snapshot of beverage cup size at sale for size-based reporting |
| `line_subtotal` | `DECIMAL(12,2)` | — | `NOT NULL` | `CHECK (typeof(line_subtotal) IN ('integer', 'real') AND line_subtotal >= 0)` | Calculated `quantity * unit_price_at_sale` |

### 2.7 `restocks`
Stores historical stock replenishment events paired atomically with `products.quantity_in_stock` updates.

| Field | Data Type | Key | Nullability | Default / Constraints | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `restock_id` | `INTEGER` | PK | `NOT NULL` | `PRIMARY KEY AUTOINCREMENT` | Unique identifier for each restock record |
| `product_id` | `INTEGER` | FK | `NOT NULL` | `FOREIGN KEY -> products(product_id) ON DELETE RESTRICT` | Product whose stock was replenished |
| `supplier_id` | `INTEGER` | FK | `NOT NULL` | `FOREIGN KEY -> suppliers(supplier_id) ON DELETE RESTRICT` | Supplier who delivered the restock |
| `user_id` | `INTEGER` | FK | `NOT NULL` | `FOREIGN KEY -> users(user_id) ON DELETE RESTRICT` | Admin user who recorded the restock |
| `received_at` | `TEXT` | — | `NOT NULL` | `DEFAULT (datetime('now', 'localtime'))`, `CHECK (length(trim(received_at)) > 0)` | Date and time when the restock was received |
| `quantity_received` | `INTEGER` | — | `NOT NULL` | `CHECK (typeof(quantity_received) = 'integer' AND quantity_received > 0)` | Positive whole-number quantity added to stock |
| `notes` | `TEXT` | — | `NOT NULL` | `DEFAULT ''` | Optional delivery or batch remarks |
