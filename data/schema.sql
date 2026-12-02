 PRAGMA foreign_keys = ON;--this row can be ignor  foreign_keys

CREATE TABLE users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id    TEXT    NOT NULL UNIQUE,
    full_name     TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    user_role          TEXT    NOT NULL DEFAULT 'student'
                  CHECK (user_role IN ('student', 'admin')),
    is_banned     INTEGER NOT NULL DEFAULT 0
                  CHECK (is_banned IN (0, 1)),
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);-- create table users and constrans
-------------------------------------------------------------------------
CREATE TABLE user_phones (
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    -- on delet cascade this meaning (if the PK is erased, the number are erased automatic)
    phone   TEXT    NOT NULL
            CHECK (length(phone) = 11 AND phone NOT GLOB '*[^0-9]*'),
            --  GLOB '*[^0-9]*' this meaning (it is forbeden to enter any char instead of number )
    PRIMARY KEY (user_id, phone)-- composite primary key
);-- create table phone because users have mulipule phone
----------------------------------------------------------------------------
CREATE TABLE categories (
    category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name TEXT NOT NULL UNIQUE
);-- this table can  be hold wasted categories
----------------------------------------------------------------------------
CREATE TABLE locations (
    location_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    location_name     TEXT NOT NULL UNIQUE,
    building          TEXT
); -- this table can be hold location 
--------------------------------------------------------------------------------------------------------
CREATE TABLE posts (
    post_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL REFERENCES users(user_id),
    category_id    INTEGER NOT NULL REFERENCES categories(category_id),
    location_id    INTEGER NOT NULL REFERENCES locations(location_id),
    type_post      TEXT    NOT NULL CHECK (type_post IN ('found', 'lost')),
    title          TEXT    NOT NULL,
    public_note    TEXT,-- description of things for all people
    photo_path     TEXT,-- declare photo beween owner and admin
    blurred_path   TEXT, -- declare photo can be appears for all people 
    hidden_details TEXT    NOT NULL CHECK (length(hidden_details) >= 10),
    event_date     TEXT    NOT NULL,
    status_post     TEXT    NOT NULL DEFAULT 'open'
                   CHECK (status_post IN ('open','matched','resolved','expired','removed')),
    created_at     TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
----------------------------------------------------------------------------------------------------------
CREATE TABLE requests (
   request_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id    INTEGER NOT NULL REFERENCES posts(post_id) ON DELETE CASCADE,--fk from posts
    sender_id  INTEGER NOT NULL REFERENCES users(user_id),--fk from users
    details    TEXT    NOT NULL CHECK (length(details) >= 20),
    photo_path TEXT,
    status_request     TEXT    NOT NULL DEFAULT 'pending'
               CHECK ( status_request IN ('pending','approved','rejected','cancelled')),
    owner_note TEXT,--cause of reject
    created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    decided_at TEXT,
    UNIQUE (post_id, sender_id)
);
------------------------------------------------------------------------------------------
CREATE TABLE handovers (
    handover_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id   INTEGER NOT NULL UNIQUE
                 REFERENCES requests(request_id) ON DELETE CASCADE,
    place        TEXT    NOT NULL,
    meet_time    TEXT    NOT NULL,
    poster_ok    INTEGER NOT NULL DEFAULT 0 CHECK (poster_ok IN (0, 1)),
    sender_ok    INTEGER NOT NULL DEFAULT 0 CHECK (sender_ok IN (0, 1)),
    completed_at TEXT
);
---------------------------------------------------------------------------------------------