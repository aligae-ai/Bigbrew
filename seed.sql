-- Big Brew Inventory and Sales Management System
-- Fictional Demonstration Seed Data (Phase 1)
-- Demo accounts (fictional):
--   admin    / AdminBrew!2026
--   cashier1 / CashierBrew!2026

PRAGMA foreign_keys = ON;

INSERT OR IGNORE INTO users (user_id, username, full_name, password_hash, role, is_active, created_at) VALUES
(1, 'admin', 'Alex Reyes (Store Admin)', 'pbkdf2:sha256:600000$q8KgmVXLF96gWpCt$febccf6e483fb1a7967044be7417c7e2f1712af98f534340b51fd59af31c23a2', 'admin', 1, '2026-11-01 08:00:00'),
(2, 'cashier1', 'Jamie Santos (Counter Cashier)', 'pbkdf2:sha256:600000$lk0fXOqL5bW7G061$46b00e4e1c6725014ff823db8eaa798fb55d26afabf359e37f9e321e0a6c359e', 'cashier', 1, '2026-11-01 08:05:00');

INSERT OR IGNORE INTO suppliers (supplier_id, name, business_contact, notes, is_active, created_at) VALUES
(1, 'Cordillera Roast Supply Co.', 'orders@cordilleraroast.example | (02) 8555-0101', 'Primary Arabica and house espresso coffee bean supplier', 1, '2026-11-01 08:10:00'),
(2, 'Formosa Tea & Tapioca Trading', 'sales@formosatea.example | (02) 8555-0142', 'Assam black tea, fruit tea concentrates, and milk tea powders', 1, '2026-11-01 08:12:00'),
(3, 'Metro Cup & Packaging Depot', 'support@metrocupdepot.example | (02) 8555-0188', '16oz Medio, 22oz Grande, and 12oz Hot cups, lids, and straws', 1, '2026-11-01 08:15:00'),
(4, 'Manila Dairy & Syrups Inc.', 'supply@maniladairy.example | (02) 8555-0199', 'Flavored syrups, condensed milk, and chocolate bases', 1, '2026-11-01 08:20:00');

INSERT OR IGNORE INTO products (product_id, product_code, name, category, item_type, cup_size, unit, unit_price, quantity_in_stock, reorder_level, is_active, created_at) VALUES
-- Beverages: Iced Coffee
(1,  'BB-IC-01M', 'Iced Spanish Latte (Medio)',       'Iced Coffee',      'BEVERAGE',   'Medio',  'cup',     39.00, 45, 15, 1, '2026-11-01 09:00:00'),
(2,  'BB-IC-01G', 'Iced Spanish Latte (Grande)',      'Iced Coffee',      'BEVERAGE',   'Grande', 'cup',     49.00, 38, 15, 1, '2026-11-01 09:00:00'),
(3,  'BB-IC-02M', 'Iced Caramel Macchiato (Medio)',   'Iced Coffee',      'BEVERAGE',   'Medio',  'cup',     39.00, 12, 15, 1, '2026-11-01 09:00:00'),
(4,  'BB-IC-02G', 'Iced Caramel Macchiato (Grande)',  'Iced Coffee',      'BEVERAGE',   'Grande', 'cup',     49.00, 30, 12, 1, '2026-11-01 09:00:00'),
-- Beverages: Milk Tea
(5,  'BB-MT-01M', 'Okinawa Milk Tea (Medio)',         'Milk Tea',         'BEVERAGE',   'Medio',  'cup',     29.00, 60, 20, 1, '2026-11-01 09:05:00'),
(6,  'BB-MT-01G', 'Okinawa Milk Tea (Grande)',        'Milk Tea',         'BEVERAGE',   'Grande', 'cup',     39.00, 52, 20, 1, '2026-11-01 09:05:00'),
(7,  'BB-MT-02M', 'Wintermelon Milk Tea (Medio)',     'Milk Tea',         'BEVERAGE',   'Medio',  'cup',     29.00, 40, 15, 1, '2026-11-01 09:05:00'),
-- Beverages: Fruit Tea
(8,  'BB-FT-01M', 'Strawberry Fruit Tea (Medio)',     'Fruit Tea',        'BEVERAGE',   'Medio',  'cup',     29.00, 28, 10, 1, '2026-11-01 09:10:00'),
(9,  'BB-FT-01G', 'Lychee Fruit Tea (Grande)',        'Fruit Tea',        'BEVERAGE',   'Grande', 'cup',     39.00, 25, 10, 1, '2026-11-01 09:10:00'),
-- Beverages: Chocolate Drinks
(10, 'BB-CH-01M', 'Dark Choco Overload (Medio)',      'Chocolate Drinks', 'BEVERAGE',   'Medio',  'cup',     39.00, 35, 12, 1, '2026-11-01 09:15:00'),
(11, 'BB-CH-01G', 'Belgian Chocolate (Grande)',       'Chocolate Drinks', 'BEVERAGE',   'Grande', 'cup',     49.00,  9, 10, 1, '2026-11-01 09:15:00'),
-- Beverages: Specialty
(12, 'BB-SP-01H', 'Hot Matcha Espresso (Hot)',        'Specialty',        'BEVERAGE',   'Hot',    'cup',     45.00, 20,  8, 1, '2026-11-01 09:20:00'),
(13, 'BB-SP-02G', 'Cream Cheese Oreo Craze (Grande)', 'Specialty',        'BEVERAGE',   'Grande', 'cup',     49.00, 22, 10, 1, '2026-11-01 09:20:00'),
-- Ingredients, Coffee Beans & Cups (tracked by size & low-stock alerts)
(14, 'ING-BEAN-01', 'House Espresso Beans (Shot)',        'Coffee Beans',     'INGREDIENT', 'N/A',    'shot',    12.00,  18, 25, 1, '2026-11-01 09:25:00'),
(15, 'ING-BEAN-02', 'Dark Roast Arabica Beans (Shot)',    'Coffee Beans',     'INGREDIENT', 'N/A',    'shot',    15.00,  10, 20, 1, '2026-11-01 09:25:00'),
(16, 'ING-CUP-16',  'Medio Cup 16oz w/ Lid & Straw',      'Cups & Packaging', 'INGREDIENT', 'Medio',  'piece',    4.50, 240, 60, 1, '2026-11-01 09:30:00'),
(17, 'ING-CUP-22',  'Grande Cup 22oz w/ Lid & Straw',     'Cups & Packaging', 'INGREDIENT', 'Grande', 'piece',    5.50, 180, 50, 1, '2026-11-01 09:30:00'),
(18, 'ING-CUP-12',  'Hot Paper Cup 12oz w/ Lid',          'Cups & Packaging', 'INGREDIENT', 'Hot',    'piece',    4.00,  95, 30, 1, '2026-11-01 09:30:00'),
(19, 'ING-TEA-01',  'Assam Black Tea Base (Serving)',     'Tea & Powders',    'INGREDIENT', 'N/A',    'serving',  6.00, 160, 40, 1, '2026-11-01 09:35:00'),
(20, 'ING-SYR-01',  'Condensed & Caramel Syrup (Pump)',   'Syrups & Dairy',   'INGREDIENT', 'N/A',    'pump',     5.00, 150, 35, 1, '2026-11-01 09:35:00');

-- Recipe / Cup & Ingredient Usage per Beverage Size
INSERT OR IGNORE INTO product_ingredients (beverage_product_id, ingredient_product_id, quantity_per_sale) VALUES
-- Iced Spanish Latte (Medio): 1 Medio Cup, 1 Espresso Shot, 1 Syrup Pump
(1, 16, 1), (1, 14, 1), (1, 20, 1),
-- Iced Spanish Latte (Grande): 1 Grande Cup, 2 Espresso Shots, 2 Syrup Pumps
(2, 17, 1), (2, 14, 2), (2, 20, 2),
-- Iced Caramel Macchiato (Medio): 1 Medio Cup, 1 Arabica Shot, 1 Syrup Pump
(3, 16, 1), (3, 15, 1), (3, 20, 1),
-- Iced Caramel Macchiato (Grande): 1 Grande Cup, 2 Arabica Shots, 2 Syrup Pumps
(4, 17, 1), (4, 15, 2), (4, 20, 2),
-- Okinawa Milk Tea (Medio): 1 Medio Cup, 1 Tea Base, 1 Syrup Pump
(5, 16, 1), (5, 19, 1), (5, 20, 1),
-- Okinawa Milk Tea (Grande): 1 Grande Cup, 2 Tea Base, 2 Syrup Pumps
(6, 17, 1), (6, 19, 2), (6, 20, 2),
-- Wintermelon Milk Tea (Medio): 1 Medio Cup, 1 Tea Base
(7, 16, 1), (7, 19, 1),
-- Strawberry Fruit Tea (Medio): 1 Medio Cup, 1 Tea Base
(8, 16, 1), (8, 19, 1),
-- Lychee Fruit Tea (Grande): 1 Grande Cup, 2 Tea Base
(9, 17, 1), (9, 19, 2),
-- Dark Choco Overload (Medio): 1 Medio Cup, 1 Syrup Pump
(10, 16, 1), (10, 20, 1),
-- Belgian Chocolate (Grande): 1 Grande Cup, 2 Syrup Pumps
(11, 17, 1), (11, 20, 2),
-- Hot Matcha Espresso (Hot): 1 Hot Cup, 1 Espresso Shot
(12, 18, 1), (12, 14, 1),
-- Cream Cheese Oreo Craze (Grande): 1 Grande Cup, 2 Syrup Pumps
(13, 17, 1), (13, 20, 2);

-- Fictional Restock History
INSERT OR IGNORE INTO restocks (restock_id, product_id, supplier_id, user_id, received_at, quantity_received, notes) VALUES
(1, 14, 1, 1, '2026-11-25 08:30:00', 40, 'Weekly espresso bean delivery'),
(2, 15, 1, 1, '2026-11-25 08:35:00', 30, 'Dark roast Arabica batch'),
(3, 16, 3, 1, '2026-11-26 10:00:00', 300, 'Medio 16oz cups replenishment'),
(4, 17, 3, 1, '2026-11-26 10:05:00', 250, 'Grande 22oz cups replenishment'),
(5, 19, 2, 1, '2026-11-27 09:15:00', 200, 'Assam black tea leaves restock'),
(6, 20, 4, 1, '2026-11-28 11:00:00', 180, 'Caramel and condensed milk syrups');

-- Fictional Historical Sales (Nov 28 - Dec 02, 2026)
INSERT OR IGNORE INTO sales (sale_id, user_id, sale_datetime, total_amount, status) VALUES
(1, 2, '2026-11-28 10:15:00', 117.00, 'COMPLETED'),
(2, 2, '2026-11-29 14:20:00', 146.00, 'COMPLETED'),
(3, 2, '2026-11-30 16:45:00', 166.00, 'COMPLETED'),
(4, 2, '2026-12-01 11:10:00', 195.00, 'COMPLETED'),
(5, 1, '2026-12-01 15:30:00', 127.00, 'COMPLETED'),
(6, 2, '2026-12-02 09:40:00', 174.00, 'COMPLETED');

INSERT OR IGNORE INTO sale_items (sale_item_id, sale_id, product_id, quantity, unit_price_at_sale, cup_size_at_sale, line_subtotal) VALUES
-- Sale 1: 2x BB-IC-01M (78.00) + 1x BB-IC-02M (39.00) = 117.00
(1, 1, 1, 2, 39.00, 'Medio',  78.00),
(2, 1, 3, 1, 39.00, 'Medio',  39.00),
-- Sale 2: 2x BB-MT-01M (58.00) + 1x BB-MT-01G (39.00) + 1x BB-IC-01G (49.00) = 146.00
(3, 2, 5, 2, 29.00, 'Medio',  58.00),
(4, 2, 6, 1, 39.00, 'Grande', 39.00),
(5, 2, 2, 1, 49.00, 'Grande', 49.00),
-- Sale 3: 1x BB-IC-01G (49.00) + 2x BB-MT-01G (78.00) + 1x BB-FT-01G (39.00) = 166.00
(6, 3, 2, 1, 49.00, 'Grande', 49.00),
(7, 3, 6, 2, 39.00, 'Grande', 78.00),
(8, 3, 9, 1, 39.00, 'Grande', 39.00),
-- Sale 4: 3x BB-IC-01M (117.00) + 2x BB-CH-01M (78.00) = 195.00
(9,  4, 1,  3, 39.00, 'Medio', 117.00),
(10, 4, 10, 2, 39.00, 'Medio',  78.00),
-- Sale 5: 2x BB-CH-01M (78.00) + 1x BB-SP-02G (49.00) = 127.00
(11, 5, 10, 2, 39.00, 'Medio',  78.00),
(12, 5, 13, 1, 49.00, 'Grande', 49.00),
-- Sale 6: 3x BB-MT-01M (87.00) + 3x BB-FT-01M (87.00) = 174.00
(13, 6, 5, 3, 29.00, 'Medio', 87.00),
(14, 6, 8, 3, 29.00, 'Medio', 87.00);
