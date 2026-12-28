-- CREATE DATABASE novamart_oltp;

-- USE novamart_oltp;

-- SHOW DATABASES;


USE novamart_oltp;

-- 1. Categories
CREATE TABLE Categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE,
    description VARCHAR(255)
);

-- 2. Stores
CREATE TABLE Stores (
    store_id INT AUTO_INCREMENT PRIMARY KEY,
    store_name VARCHAR(100) NOT NULL,
    region VARCHAR(50) NOT NULL,
    city VARCHAR(100) NOT NULL,
    store_type ENUM('Flagship', 'Express', 'Online') NOT NULL,
    manager_name VARCHAR(100)
);

-- 3. Products
CREATE TABLE Products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(150) NOT NULL,
    category_id INT NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    stock_quantity INT DEFAULT 0,
    CONSTRAINT chk_product_price
        CHECK (unit_price > 0),
    CONSTRAINT chk_product_stock
        CHECK (stock_quantity >= 0),
    CONSTRAINT fk_product_category
        FOREIGN KEY (category_id)
        REFERENCES Categories(category_id)
);

-- 4. Customers
CREATE TABLE Customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) UNIQUE,
    city VARCHAR(100),
    loyalty_tier ENUM('Standard', 'Silver', 'Gold')
        DEFAULT 'Standard',
    signup_date DATE NOT NULL
);

-- 5. Orders
CREATE TABLE Orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    store_id INT NOT NULL,
    order_date DATETIME NOT NULL,
    order_status ENUM(
        'Pending', 'Completed', 'Cancelled', 'Returned'
    ) DEFAULT 'Completed',

    CONSTRAINT fk_order_customer
        FOREIGN KEY (customer_id)
        REFERENCES Customers(customer_id),

    CONSTRAINT fk_order_store
        FOREIGN KEY (store_id)
        REFERENCES Stores(store_id)
);

-- 6. Order_Items
CREATE TABLE Order_Items (
    order_item_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    discount_amount DECIMAL(10,2) DEFAULT 0.00,

    CONSTRAINT chk_item_quantity
        CHECK (quantity > 0),

    CONSTRAINT chk_item_price
        CHECK (unit_price > 0),

    CONSTRAINT chk_item_discount
        CHECK (discount_amount >= 0),

    CONSTRAINT fk_item_order
        FOREIGN KEY (order_id)
        REFERENCES Orders(order_id),

    CONSTRAINT fk_item_product
        FOREIGN KEY (product_id)
        REFERENCES Products(product_id)
);

-- Verify tables
SHOW TABLES;



-- Allow duplicate customer emails for ETL testing
ALTER TABLE Customers
DROP INDEX email;

-- Allow negative discounts for ETL testing
ALTER TABLE Order_Items
DROP CHECK chk_item_discount;


USE novamart_oltp;

SELECT 'Categories' AS table_name, COUNT(*) AS total
FROM Categories
UNION ALL
SELECT 'Stores', COUNT(*) FROM Stores
UNION ALL
SELECT 'Products', COUNT(*) FROM Products
UNION ALL
SELECT 'Customers', COUNT(*) FROM Customers
UNION ALL
SELECT 'Orders', COUNT(*) FROM Orders
UNION ALL
SELECT 'Order_Items', COUNT(*) FROM Order_Items;


-- Missing emails
SELECT COUNT(*)
FROM Customers
WHERE email IS NULL;

-- Duplicate customers
SELECT full_name, email, COUNT(*)
FROM Customers
GROUP BY full_name, email
HAVING COUNT(*) > 1;

-- Negative discounts
SELECT COUNT(*)
FROM Order_Items
WHERE discount_amount < 0;


SELECT *
FROM Customers
WHERE full_name <> TRIM(full_name)
   OR full_name <> CONCAT(
       UPPER(LEFT(TRIM(full_name), 1)),
       SUBSTRING(TRIM(full_name), 2)
   );