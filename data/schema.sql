PRAGMA foreign_keys = ON;

-- Users: students and admins
CREATE TABLE users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id    TEXT    NOT NULL UNIQUE,
    full_name     TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    phone         TEXT    NOT NULL
                  CHECK (length(phone) = 11 AND phone NOT GLOB '*[^0-9]*'),
    password_hash TEXT    NOT NULL,
    user_role     TEXT    NOT NULL DEFAULT 'student'
                  CHECK (user_role IN ('student', 'admin')),
    is_banned     INTEGER NOT NULL DEFAULT 0
                  CHECK (is_banned IN (0, 1)),
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Lookup table: fixed list of item categories
CREATE TABLE categories (
    category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name TEXT NOT NULL UNIQUE
);

-- Lookup table: campus locations
CREATE TABLE locations (
    location_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    location_name TEXT NOT NULL UNIQUE,
    building      TEXT
);

-- Posts: found and lost items (type_post tells which)
CREATE TABLE posts (
    post_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL REFERENCES users(user_id),
    category_id    INTEGER NOT NULL REFERENCES categories(category_id),
    location_id    INTEGER NOT NULL REFERENCES locations(location_id),
    type_post      TEXT    NOT NULL CHECK (type_post IN ('found', 'lost')),
    title          TEXT    NOT NULL,
    public_note    TEXT,   -- safe description, visible to everyone
    photo_path     TEXT,   -- clear photo: poster and admins only
    blurred_path   TEXT,   -- blurred photo: visible to everyone
    hidden_details TEXT    NOT NULL CHECK (length(hidden_details) >= 10),
    event_date     TEXT    NOT NULL,   -- YYYY-MM-DD
    status_post    TEXT    NOT NULL DEFAULT 'open'
                   CHECK (status_post IN ('open', 'matched', 'resolved',
                                          'expired', 'removed')),
    created_at     TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Requests: "This is mine" / "I found it" on a post
CREATE TABLE requests (
    request_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id        INTEGER NOT NULL REFERENCES posts(post_id) ON DELETE CASCADE,
    sender_id      INTEGER NOT NULL REFERENCES users(user_id),
    details        TEXT    NOT NULL CHECK (length(details) >= 20),
    photo_path     TEXT,
    status_request TEXT    NOT NULL DEFAULT 'pending'
                   CHECK (status_request IN ('pending', 'approved',
                                             'rejected', 'cancelled')),
    owner_note     TEXT,   -- reason when the poster rejects
    created_at     TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    decided_at     TEXT,
    UNIQUE (post_id, sender_id)
);

-- Handovers: the meeting after an approved request (1 request : 1 handover)
CREATE TABLE handovers (
    handover_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id   INTEGER NOT NULL UNIQUE
                 REFERENCES requests(request_id) ON DELETE CASCADE,
    place        TEXT    NOT NULL,
    meet_time    TEXT    NOT NULL,
    poster_ok    INTEGER NOT NULL DEFAULT 0 CHECK (poster_ok IN (0, 1)),
    sender_ok    INTEGER NOT NULL DEFAULT 0 CHECK (sender_ok IN (0, 1)),
    completed_at TEXT
);


-- Seed: fixed categories
INSERT INTO categories (category_name) VALUES
    ('Wallet'), ('Phone'), ('Keys'), ('ID card'),
    ('Bag'), ('Electronics'), ('Books'), ('Other');

-- Seed: campus locations (with building)
INSERT INTO locations (location_name, building) VALUES
    ('Library',     'Library'),
    ('Cafeteria',   'Cafeteria'),
    ('Building A',  'Building A'),
    ('Building B',  'Building B'),
    ('Lab 3',       'Lab 3'),
    ('Main gate',   'Main gate'),
    ('Mosque',      'Mosque'),
    ('Sports hall', 'Sports hall');
----------------------------------------------------------------------------------------------