import sqlite3
from pathlib import Path

HERE = Path(__file__).parent
DB_FILE = HERE / "refind.db"
SCHEMA_FILE = HERE / "schema.sql"


class Database:
    """The ONLY class that runs SQL in the whole project."""

    def __init__(self, path=DB_FILE):
        self.path = path


    def _connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self):
        """Create all tables by running schema.sql."""
        conn = self._connect()
        try:
            with conn:
                conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
        finally:
            conn.close()

    def query(self, sql, params=()):
        """SELECT: returns a list of dicts."""
        conn = self._connect()
        try:
            return [dict(row) for row in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

    def execute(self, sql, params=()):
        """INSERT / UPDATE / DELETE: returns the new row id."""
        conn = self._connect()
        try:
            with conn:
                return conn.execute(sql, params).lastrowid
        finally:
            conn.close()

    # ---------------- Users ----------------

    def create_user(self, student_id, full_name, email, phone,
                    password_hash, user_role="student"):
        """Insert a new user. Returns the new user_id."""
        sql = ("INSERT INTO users "
               "(student_id, full_name, email, phone, password_hash, user_role) "
               "VALUES (?, ?, ?, ?, ?, ?)")
        return self.execute(sql, (student_id, full_name, email, phone,
                                  password_hash, user_role))

    def get_user(self, user_id):
        """Return one user as a dict, or None."""
        rows = self.query("SELECT * FROM users WHERE user_id = ?", (user_id,))
        return rows[0] if rows else None

    def get_user_by_email(self, email):
        """Return one user as a dict, or None (used for login)."""
        rows = self.query("SELECT * FROM users WHERE email = ?", (email,))
        return rows[0] if rows else None

    # ---------------- Posts ----------------

    def create_post(self, user_id, category_id, location_id, type_post,
                    title, hidden_details, event_date,
                    public_note=None, photo_path=None, blurred_path=None):
        """Insert a new post. Returns the new post_id."""
        sql = ("INSERT INTO posts "
               "(user_id, category_id, location_id, type_post, title, "
               "public_note, photo_path, blurred_path, hidden_details, event_date) "
               "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)")
        return self.execute(sql, (user_id, category_id, location_id, type_post,
                                  title, public_note, photo_path, blurred_path,
                                  hidden_details, event_date))

    def get_post(self, post_id):
        """Return one post as a dict (all columns), or None."""
        rows = self.query("SELECT * FROM posts WHERE post_id = ?", (post_id,))
        return rows[0] if rows else None

    def search_posts(self, type_post, category_id=None, keyword=None):
        """Public browse: open posts only. Never returns hidden_details or photo_path."""
        sql = ("SELECT p.post_id, p.title, p.public_note, p.blurred_path, "
               "p.event_date, p.type_post, "
               "c.category_name, l.location_name "
               "FROM posts p "
               "JOIN categories c ON c.category_id = p.category_id "
               "JOIN locations l ON l.location_id = p.location_id "
               "WHERE p.type_post = ? AND p.status_post = 'open'")
        params = [type_post]

        if category_id is not None:
            sql += " AND p.category_id = ?"
            params.append(category_id)

        if keyword:
            sql += " AND (p.title LIKE ? OR p.public_note LIKE ?)"
            like = "%" + keyword + "%"
            params.extend([like, like])

        sql += " ORDER BY p.created_at DESC, p.post_id DESC"
        return self.query(sql, tuple(params))

    def update_post(self, post_id, **fields):
        """Update allowed columns of a post. Example: update_post(3, status_post='matched')."""
        allowed = {"title", "public_note", "photo_path", "blurred_path",
                   "hidden_details", "event_date", "status_post",
                   "category_id", "location_id"}
        bad = set(fields) - allowed
        if bad:
            raise ValueError("Cannot update columns: " + ", ".join(sorted(bad)))
        if not fields:
            return
        assignments = ", ".join(name + " = ?" for name in fields)
        sql = "UPDATE posts SET " + assignments + " WHERE post_id = ?"
        self.execute(sql, tuple(fields.values()) + (post_id,))

    def delete_post(self, post_id):
        """Delete a post. Its requests and handovers are deleted by CASCADE."""
        self.execute("DELETE FROM posts WHERE post_id = ?", (post_id,))

    def similar_posts(self, post_id):
        """Open posts of the opposite type, same category, within 14 days. Max 5."""
        sql = ("SELECT s.* "
               "FROM posts p "
               "JOIN posts s ON s.type_post != p.type_post "
               "AND s.category_id = p.category_id "
               "AND s.status_post = 'open' "
               "AND ABS(julianday(s.event_date) - julianday(p.event_date)) <= 14 "
               "WHERE p.post_id = ? "
               "ORDER BY s.created_at DESC, s.post_id DESC "
               "LIMIT 5")
        return self.query(sql, (post_id,))

    def count_open_lost_posts(self, user_id):
        """How many open lost posts does this user have? (rule R11)"""
        sql = ("SELECT COUNT(*) AS total FROM posts "
               "WHERE user_id = ? AND type_post = 'lost' AND status_post = 'open'")
        return self.query(sql, (user_id,))[0]["total"]

    def expire_old_posts(self):
        """Mark open posts older than 90 days as expired. Returns how many."""
        sql = ("UPDATE posts SET status_post = 'expired' "
               "WHERE status_post = 'open' "
               "AND julianday('now') - julianday(created_at) > 90")
        conn = self._connect()
        try:
            with conn:
                return conn.execute(sql).rowcount
        finally:
            conn.close()

    # ---------------- Requests ----------------

    def create_request(self, post_id, sender_id, details, photo_path=None):
        """Insert a new request. Returns the new request_id."""
        sql = ("INSERT INTO requests (post_id, sender_id, details, photo_path) "
               "VALUES (?, ?, ?, ?)")
        return self.execute(sql, (post_id, sender_id, details, photo_path))

    def get_requests_for_post(self, post_id):
        """All requests on a post, newest first (for the poster's review page)."""
        sql = ("SELECT r.*, u.full_name AS sender_name "
               "FROM requests r "
               "JOIN users u ON u.user_id = r.sender_id "
               "WHERE r.post_id = ? "
               "ORDER BY r.created_at DESC, r.request_id DESC")
        return self.query(sql, (post_id,))

    def count_requests_last_24h(self, user_id):
        """How many requests did this user send in the last 24 hours? (rule R5)"""
        sql = ("SELECT COUNT(*) AS total FROM requests "
               "WHERE sender_id = ? AND created_at >= datetime('now', '-1 day')")
        return self.query(sql, (user_id,))[0]["total"]

    def find_request(self, post_id, sender_id):
        """Return this user's request on this post as a dict, or None (rule R2)."""
        rows = self.query("SELECT * FROM requests WHERE post_id = ? AND sender_id = ?",
                          (post_id, sender_id))
        return rows[0] if rows else None

    def set_request_status(self, request_id, status_request, owner_note=None):
        """Set a request's status and stamp decided_at (approve / reject / cancel)."""
        sql = ("UPDATE requests SET status_request = ?, owner_note = ?, "
               "decided_at = CURRENT_TIMESTAMP WHERE request_id = ?")
        self.execute(sql, (status_request, owner_note, request_id))

    # ---------------- Handovers ----------------

    def create_handover(self, request_id, place, meet_time):
        """Insert a handover for an approved request. Returns the new handover_id."""
        sql = ("INSERT INTO handovers (request_id, place, meet_time) "
               "VALUES (?, ?, ?)")
        return self.execute(sql, (request_id, place, meet_time))

    def confirm_handover(self, handover_id, who):
        """who = 'poster' or 'sender'. Returns the updated handover dict.
        When both sides confirmed, completed_at is stamped (rule R7)."""
        columns = {"poster": "poster_ok", "sender": "sender_ok"}
        if who not in columns:
            raise ValueError("who must be 'poster' or 'sender'")
        column = columns[who]

        self.execute("UPDATE handovers SET " + column + " = 1 WHERE handover_id = ?",
                     (handover_id,))
        self.execute("UPDATE handovers SET completed_at = CURRENT_TIMESTAMP "
                     "WHERE handover_id = ? AND poster_ok = 1 AND sender_ok = 1 "
                     "AND completed_at IS NULL", (handover_id,))
        rows = self.query("SELECT * FROM handovers WHERE handover_id = ?",
                          (handover_id,))
        return rows[0] if rows else None

    # ---------------- Reports ----------------

    def recovery_rows(self):
        """One row per category: counts and return rate (guideline Section 13)."""
        sql = ("SELECT c.category_name AS category, "
               "COALESCE(SUM(p.type_post = 'found'), 0) AS found_posts, "
               "COALESCE(SUM(p.type_post = 'lost'), 0) AS lost_posts, "
               "COALESCE(SUM(p.status_post = 'resolved'), 0) AS resolved, "
               "ROUND(100.0 * SUM(p.status_post = 'resolved') "
               "/ NULLIF(SUM(p.type_post = 'found'), 0), 1) AS return_rate_pct, "
               "ROUND(AVG(CASE WHEN p.status_post = 'resolved' "
               "THEN julianday(h.completed_at) - julianday(p.created_at) END), 1) "
               "AS avg_days_to_resolve, "
               "COALESCE(SUM(p.status_post = 'open'), 0) AS still_open "
               "FROM categories c "
               "LEFT JOIN posts p ON p.category_id = c.category_id "
               "AND p.status_post != 'removed' "
               "LEFT JOIN requests r ON r.post_id = p.post_id "
               "AND r.status_request = 'approved' "
               "LEFT JOIN handovers h ON h.request_id = r.request_id "
               "GROUP BY c.category_id "
               "ORDER BY c.category_name")
        return self.query(sql)

    def posts_export_rows(self):
        """All posts for the CSV export. hidden_details is NOT included (rule R9)."""
        sql = ("SELECT p.post_id, p.type_post, c.category_name AS category, "
               "l.location_name AS location, p.event_date, p.status_post, "
               "u.student_id AS poster_student_id, "
               "su.student_id AS requester_student_id "
               "FROM posts p "
               "JOIN categories c ON c.category_id = p.category_id "
               "JOIN locations l ON l.location_id = p.location_id "
               "JOIN users u ON u.user_id = p.user_id "
               "LEFT JOIN requests r ON r.post_id = p.post_id "
               "AND r.status_request = 'approved' "
               "LEFT JOIN users su ON su.user_id = r.sender_id "
               "ORDER BY p.post_id")
        return self.query(sql)
    # Database class: all SQL, parameterised queries only — Owner: Database
