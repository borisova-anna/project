CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(12) PRIMARY KEY,
    signup_date DATE NOT NULL,
    age TINYINT UNSIGNED,
    gender VARCHAR(20) NOT NULL,
    city VARCHAR(80),
    region VARCHAR(80) NOT NULL,
    acquisition_channel VARCHAR(40) NOT NULL,
    loyalty_level VARCHAR(20) NOT NULL,
    ab_group CHAR(1) NOT NULL CHECK (ab_group IN ('A','B'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS products (
    product_id VARCHAR(12) PRIMARY KEY,
    product_name VARCHAR(150) NOT NULL,
    category VARCHAR(60) NOT NULL,
    brand VARCHAR(60) NOT NULL,
    unit_cost DECIMAL(12,2) NOT NULL CHECK (unit_cost > 0),
    list_price DECIMAL(12,2) NOT NULL CHECK (list_price > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS orders (
    order_id VARCHAR(12) PRIMARY KEY,
    customer_id VARCHAR(12) NOT NULL,
    order_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('delivered','returned','cancelled')),
    payment_method VARCHAR(30),
    shipping_type VARCHAR(30) NOT NULL,
    promo_code VARCHAR(40) NOT NULL,
    discount_percent TINYINT UNSIGNED NOT NULL CHECK (discount_percent <= 100),
    gross_amount DECIMAL(12,2) NOT NULL,
    order_amount DECIMAL(12,2) NOT NULL,
    delivery_days SMALLINT UNSIGNED,
    customer_rating DECIMAL(3,1),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS order_items (
    item_id VARCHAR(12) PRIMARY KEY,
    order_id VARCHAR(12) NOT NULL,
    product_id VARCHAR(12) NOT NULL,
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(12,2) NOT NULL CHECK (unit_price > 0),
    line_amount DECIMAL(12,2) NOT NULL, CHECK (line_amount = quantity * unit_price),
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS sessions (
    session_id VARCHAR(12) PRIMARY KEY,
    customer_id VARCHAR(12) NOT NULL,
    session_start DATETIME NOT NULL,
    channel VARCHAR(40),
    device VARCHAR(20),
    ab_group CHAR(1) NOT NULL CHECK (ab_group IN ('A','B')),
    converted TINYINT NOT NULL CHECK (converted IN (0,1)),
    order_id VARCHAR(12) UNIQUE,
    CHECK ((converted = 0 AND order_id IS NULL) OR (converted = 1 AND order_id IS NOT NULL)),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
