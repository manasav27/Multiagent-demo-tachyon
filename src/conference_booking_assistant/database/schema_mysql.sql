CREATE TABLE IF NOT EXISTS employees (
    employee_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(255) NOT NULL,
    department VARCHAR(255) NOT NULL,
    access_level INT NOT NULL,
    is_active TINYINT NOT NULL DEFAULT 1
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS rooms (
    room_id INT AUTO_INCREMENT PRIMARY KEY,
    room_name VARCHAR(255) NOT NULL UNIQUE,
    location VARCHAR(255) NOT NULL,
    capacity INT NOT NULL,
    min_access_level INT NOT NULL DEFAULT 1,
    amenities TEXT NOT NULL,
    is_active TINYINT NOT NULL DEFAULT 1
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS reservations (
    reservation_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    room_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    start_time VARCHAR(64) NOT NULL,
    end_time VARCHAR(64) NOT NULL,
    duration_minutes INT NOT NULL,
    attendee_count INT NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'CONFIRMED',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
    FOREIGN KEY (room_id) REFERENCES rooms(room_id),
    INDEX idx_reservations_room_times (room_id, start_time, end_time, status)
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS audit_log (
    audit_id INT AUTO_INCREMENT PRIMARY KEY,
    action VARCHAR(64) NOT NULL,
    employee_email VARCHAR(255) NOT NULL,
    room_name VARCHAR(255),
    details JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO employees (email, full_name, department, access_level) VALUES
    ('alice@company.com', 'Alice Sharma', 'Engineering', 2),
    ('bob@company.com', 'Bob Singh', 'Sales', 1),
    ('carol@company.com', 'Carol Rao', 'Executive', 3),
    ('david@company.com', 'David Menon', 'Product', 2),
    ('elaine@company.com', 'Elaine George', 'Design', 1),
    ('farah@company.com', 'Farah Khan', 'Operations', 3),
    ('inactive@company.com', 'Inactive User', 'Former Employee', 1);

UPDATE employees SET is_active = 0 WHERE email = 'inactive@company.com';

INSERT IGNORE INTO rooms
    (room_name, location, capacity, min_access_level, amenities) VALUES
    ('Lotus', 'Bengaluru - Floor 2', 6, 1, 'Display,Whiteboard'),
    ('Orchid', 'Bengaluru - Floor 3', 12, 2, 'Video conferencing,Display,Whiteboard'),
    ('Boardroom', 'Bengaluru - Floor 5', 20, 3, 'Video wall,Video conferencing,Catering'),
    ('Sapphire', 'Bengaluru - Floor 4', 8, 1, 'Display,Speakerphone,Whiteboard'),
    ('Maple', 'Bengaluru - Floor 1', 10, 2, 'Video conferencing,Display'),
    ('Cedar', 'Bengaluru - Floor 6', 16, 3, 'Video wall,Conference phone,Catering');
