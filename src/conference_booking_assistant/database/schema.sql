PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS employees (
    employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    full_name TEXT NOT NULL,
    department TEXT NOT NULL,
    access_level INTEGER NOT NULL CHECK (access_level BETWEEN 1 AND 3),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS rooms (
    room_id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    location TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    min_access_level INTEGER NOT NULL DEFAULT 1 CHECK (min_access_level BETWEEN 1 AND 3),
    amenities TEXT NOT NULL DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS reservations (
    reservation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL,
    room_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    attendee_count INTEGER NOT NULL CHECK (attendee_count > 0),
    status TEXT NOT NULL DEFAULT 'CONFIRMED' CHECK (status IN ('CONFIRMED', 'CANCELLED')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
    FOREIGN KEY (room_id) REFERENCES rooms(room_id),
    CHECK (end_time > start_time)
);

CREATE INDEX IF NOT EXISTS idx_reservations_room_times
ON reservations(room_id, start_time, end_time, status);

CREATE TABLE IF NOT EXISTS audit_log (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    employee_email TEXT NOT NULL,
    room_name TEXT,
    details TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT OR IGNORE INTO employees (email, full_name, department, access_level) VALUES
    ('alice@company.com', 'Alice Sharma', 'Engineering', 2),
    ('bob@company.com', 'Bob Singh', 'Sales', 1),
    ('carol@company.com', 'Carol Rao', 'Executive', 3),
    ('david@company.com', 'David Menon', 'Product', 2),
    ('elaine@company.com', 'Elaine George', 'Design', 1),
    ('farah@company.com', 'Farah Khan', 'Operations', 3),
    ('inactive@company.com', 'Inactive User', 'Former Employee', 1);

UPDATE employees SET is_active = 0 WHERE email = 'inactive@company.com';

INSERT OR IGNORE INTO rooms
    (room_name, location, capacity, min_access_level, amenities) VALUES
    ('Lotus', 'Bengaluru - Floor 2', 6, 1, 'Display,Whiteboard'),
    ('Orchid', 'Bengaluru - Floor 3', 12, 2, 'Video conferencing,Display,Whiteboard'),
    ('Boardroom', 'Bengaluru - Floor 5', 20, 3, 'Video wall,Video conferencing,Catering'),
    ('Sapphire', 'Bengaluru - Floor 4', 8, 1, 'Display,Speakerphone,Whiteboard'),
    ('Maple', 'Bengaluru - Floor 1', 10, 2, 'Video conferencing,Display'),
    ('Cedar', 'Bengaluru - Floor 6', 16, 3, 'Video wall,Conference phone,Catering');
