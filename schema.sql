-- ============================================================
-- SALES INTELLIGENCE HUB - Full MySQL Schema
-- Run this file in MySQL Workbench or CLI:
--   mysql -u root -p < schema.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS sales_management_system;
USE sales_management_system;

-- ─────────────────────────────────────────────
-- 1. BRANCHES TABLE
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS branches (
    branch_id         INT PRIMARY KEY AUTO_INCREMENT,
    branch_name       VARCHAR(100) NOT NULL,
    branch_admin_name VARCHAR(100) NOT NULL
);

-- ─────────────────────────────────────────────
-- 2. USERS TABLE
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    user_id   INT PRIMARY KEY AUTO_INCREMENT,
    username  VARCHAR(100) NOT NULL,
    password  VARCHAR(255) NOT NULL,
    branch_id INT,
    role      ENUM('Super Admin', 'Admin') NOT NULL,
    email     VARCHAR(255) UNIQUE NOT NULL,
    FOREIGN KEY (branch_id) REFERENCES branches(branch_id)
);

-- ─────────────────────────────────────────────
-- 3. CUSTOMER_SALES TABLE
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS customer_sales (
    sale_id          INT PRIMARY KEY AUTO_INCREMENT,
    branch_id        INT NOT NULL,
    date             DATE NOT NULL,
    name             VARCHAR(100) NOT NULL,
    mobile_number    VARCHAR(15) NOT NULL UNIQUE,
    product_name     VARCHAR(30) NOT NULL,
    gross_sales      DECIMAL(12,2) NOT NULL,
    received_amount  DECIMAL(12,2) DEFAULT 0.00,
    pending_amount   DECIMAL(12,2) GENERATED ALWAYS AS (gross_sales - received_amount) STORED,
    status           ENUM('Open','Close') DEFAULT 'Open',
    FOREIGN KEY (branch_id) REFERENCES branches(branch_id)
);

-- ─────────────────────────────────────────────
-- 4. PAYMENT_SPLITS TABLE
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS payment_splits (
    payment_id     INT PRIMARY KEY AUTO_INCREMENT,
    sale_id        INT NOT NULL,
    payment_date   DATE NOT NULL,
    amount_paid    DECIMAL(12,2) NOT NULL,
    payment_method VARCHAR(50) NOT NULL,
    FOREIGN KEY (sale_id) REFERENCES customer_sales(sale_id)
);

-- ─────────────────────────────────────────────
-- 5. TRIGGER: After each payment, update received_amount
-- ─────────────────────────────────────────────
DELIMITER $$

DROP TRIGGER IF EXISTS after_payment_insert$$
CREATE TRIGGER after_payment_insert
AFTER INSERT ON payment_splits
FOR EACH ROW
BEGIN
    UPDATE customer_sales
    SET received_amount = (
        SELECT COALESCE(SUM(amount_paid), 0)
        FROM payment_splits
        WHERE sale_id = NEW.sale_id
    )
    WHERE sale_id = NEW.sale_id;

    -- Auto-close sale if fully paid
    UPDATE customer_sales
    SET status = CASE WHEN pending_amount <= 0 THEN 'Close' ELSE 'Open' END
    WHERE sale_id = NEW.sale_id;
END$$

DELIMITER ;

-- ─────────────────────────────────────────────
-- 6. SAMPLE DATA
-- ─────────────────────────────────────────────

-- Branches
INSERT INTO branches (branch_name, branch_admin_name) VALUES
('Chennai',   'Rajesh Kumar'),
('Delhi',     'Priya Sharma'),
('Bangalore', 'Arun Nair'),
('Mumbai',    'Sneha Patil'),
('Hyderabad', 'Kiran Reddy');

-- Users  (passwords stored as plain text for demo; use hashing in production)
INSERT INTO users (username, password, branch_id, role, email) VALUES
('superadmin',    'admin@123',    NULL, 'Super Admin', 'superadmin@saleshub.com'),
('chennai_admin', 'chennai@123', 1,    'Admin',       'chennai@saleshub.com'),
('delhi_admin',   'delhi@123',   2,    'Admin',       'delhi@salesHub.com'),
('blr_admin',     'blr@123',     3,    'Admin',       'bangalore@salesHub.com'),
('mumbai_admin',  'mumbai@123',  4,    'Admin',       'mumbai@salesHub.com'),
('hyd_admin',     'hyd@123',     5,    'Admin',       'hyderabad@salesHub.com');

-- Customer Sales
INSERT INTO customer_sales (branch_id, date, name, mobile_number, product_name, gross_sales) VALUES
(1, '2024-01-05', 'Aakash S',     '9876543201', 'DS',  45000.00),
(1, '2024-01-12', 'Bharathi R',   '9876543202', 'DA',  55000.00),
(1, '2024-02-03', 'Chitra M',     '9876543203', 'FSD', 60000.00),
(2, '2024-01-08', 'Deepak T',     '9876543204', 'BA',  50000.00),
(2, '2024-01-20', 'Eswari K',     '9876543205', 'DS',  45000.00),
(2, '2024-02-15', 'Farhan A',     '9876543206', 'DA',  55000.00),
(3, '2024-01-10', 'Geetha P',     '9876543207', 'FSD', 62000.00),
(3, '2024-02-01', 'Hari V',       '9876543208', 'DS',  45000.00),
(3, '2024-02-20', 'Indira N',     '9876543209', 'BA',  50000.00),
(4, '2024-01-15', 'Jayakumar B',  '9876543210', 'DA',  55000.00),
(4, '2024-02-10', 'Kavitha L',    '9876543211', 'FSD', 60000.00),
(5, '2024-01-18', 'Lokesh G',     '9876543212', 'DS',  45000.00),
(5, '2024-02-05', 'Meena D',      '9876543213', 'BA',  50000.00),
(1, '2024-03-01', 'Naveen S',     '9876543214', 'FSD', 65000.00),
(2, '2024-03-05', 'Oviya R',      '9876543215', 'DS',  45000.00);

-- Payment Splits (trigger will auto-update received_amount)
INSERT INTO payment_splits (sale_id, payment_date, amount_paid, payment_method) VALUES
-- Sale 1: Full payment
(1,  '2024-01-05', 20000.00, 'Cash'),
(1,  '2024-01-20', 25000.00, 'UPI'),
-- Sale 2: Partial
(2,  '2024-01-12', 30000.00, 'Card'),
-- Sale 3: Partial
(3,  '2024-02-03', 20000.00, 'UPI'),
(3,  '2024-02-20', 20000.00, 'Cash'),
-- Sale 4: Full payment
(4,  '2024-01-08', 50000.00, 'UPI'),
-- Sale 5: Partial
(5,  '2024-01-20', 20000.00, 'Card'),
-- Sale 6: Partial
(6,  '2024-02-15', 25000.00, 'Cash'),
(6,  '2024-03-01', 20000.00, 'UPI'),
-- Sale 7: Full
(7,  '2024-01-10', 62000.00, 'Card'),
-- Sale 8: No payment yet (pending)
-- Sale 9: Partial
(9,  '2024-02-20', 15000.00, 'UPI'),
-- Sale 10: Partial
(10, '2024-01-15', 30000.00, 'Cash'),
-- Sale 11: Full
(11, '2024-02-10', 60000.00, 'Card'),
-- Sale 12: Partial
(12, '2024-01-18', 25000.00, 'UPI'),
-- Sale 13: Partial
(13, '2024-02-05', 20000.00, 'Cash'),
-- Sale 14: Partial
(14, '2024-03-01', 35000.00, 'Card'),
-- Sale 15: No payment
(15, '2024-03-05', 10000.00, 'Cash');

-- ─────────────────────────────────────────────
-- 7. VERIFY
-- ─────────────────────────────────────────────
SELECT 
    cs.sale_id, cs.name, b.branch_name,
    cs.gross_sales, cs.received_amount, cs.pending_amount, cs.status
FROM customer_sales cs
JOIN branches b ON cs.branch_id = b.branch_id;
