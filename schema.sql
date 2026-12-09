-- Wiremit transfers service: database schema (PostgreSQL)

CREATE TABLE customers (
    id          SERIAL PRIMARY KEY,
    full_name   VARCHAR(100) NOT NULL,
    email       VARCHAR(255) NOT NULL UNIQUE,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE recipients (
    id           SERIAL PRIMARY KEY,
    customer_id  INTEGER NOT NULL REFERENCES customers(id),
    full_name    VARCHAR(100) NOT NULL,
    phone        VARCHAR(30),
    created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE transfers (
    id            SERIAL PRIMARY KEY,
    customer_id   INTEGER NOT NULL REFERENCES customers(id),
    recipient_id  INTEGER NOT NULL REFERENCES recipients(id),
    amount        NUMERIC(10,2) NOT NULL CHECK (amount BETWEEN 10 AND 1000),
    fee           NUMERIC(10,2) NOT NULL CHECK (fee >= 2),
    total         NUMERIC(10,2) NOT NULL,
    status        VARCHAR(10) NOT NULL DEFAULT 'PENDING'
                  CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (total = amount + fee)
);

CREATE INDEX idx_transfers_customer ON transfers(customer_id);
CREATE INDEX idx_transfers_status ON transfers(status);

-- Sample data

INSERT INTO customers (full_name, email) VALUES
    ('Rose Mugwira',    'rose@example.com'),
    ('Pretty Chuma', 'pretty@example.com'),
    ('Farai Shiri',    'farai@example.com'),
    ('Kunashe Gotami',    'kunashe@example.com');   -- never sends a transfer

INSERT INTO recipients (customer_id, full_name, phone) VALUES
    (1, 'Thelma Gotami',      '+263771000001'),
    (1, 'Blessing Moyo', '+263771000002'),
    (2, 'Tapiwa Sibanda','+263771000003'),
    (3, 'Batsi Ncube',   '+263771000004'),
    (4, 'Juliet Dube',    '+263771000005');

-- Fees: 3% of amount, minimum 2.00. total = amount + fee.
INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    (1, 1,  50.00,  2.00,  52.00, 'PAID',      CURRENT_TIMESTAMP - INTERVAL '20 days'),
    (1, 1, 200.00,  6.00, 206.00, 'PAID',      CURRENT_TIMESTAMP - INTERVAL '5 days'),
    (1, 2, 100.00,  3.00, 103.00, 'PENDING',   CURRENT_TIMESTAMP - INTERVAL '3 hours'),
    (1, 2,  10.00,  2.00,  12.00, 'PENDING',   CURRENT_TIMESTAMP - INTERVAL '10 minutes'),
    (1, 1, 500.00, 15.00, 515.00, 'CANCELLED', CURRENT_TIMESTAMP - INTERVAL '2 days'),
    (2, 3, 300.00,  9.00, 309.00, 'PAID',      CURRENT_TIMESTAMP - INTERVAL '1 day'),
    (2, 3,  80.00,  2.40,  82.40, 'FAILED',    CURRENT_TIMESTAMP - INTERVAL '6 hours'),
    (2, 3, 1000.00, 30.00, 1030.00, 'PENDING', CURRENT_TIMESTAMP - INTERVAL '2 hours'),
    (3, 4,  25.00,  2.00,  27.00, 'PAID',      CURRENT_TIMESTAMP - INTERVAL '40 days'),
    (3, 4, 150.00,  4.50, 154.50, 'PAID',      CURRENT_TIMESTAMP - INTERVAL '1 hour');