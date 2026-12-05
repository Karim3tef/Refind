from datetime import date, timedelta

from .database import Database


def days_ago(n: int) -> str:
    """Return a date n days before today as YYYY-MM-DD."""
    return (date.today() - timedelta(days=n)).isoformat()


def seed_demo(db: Database) -> None:
    """Fill users, posts, requests and one handover. Run on a fresh database."""
    # Users: 2 students + 1 admin (hashes are fake placeholders for the demo)
    sara = db.create_user("20240001", "Sara Ali", "sara@fci.example.edu.eg",
                          "01012345678", "hash-demo-1")
    omar = db.create_user("20240002", "Omar Hassan", "omar@fci.example.edu.eg",
                          "01012345679", "hash-demo-2")
    db.create_user("99990001", "Admin One", "admin@fci.example.edu.eg",
                   "01012345680", "hash-demo-3", user_role="admin")

    # Posts (category_id / location_id come from the lookup rows in schema.sql)
    lost_wallet = db.create_post(
        sara, 1, 1, "lost", "Brown wallet",
        "Brown leather, Nike logo, student card inside", days_ago(2),
        public_note="Lost near the library")
    found_wallet = db.create_post(
        omar, 1, 1, "found", "Wallet found",
        "Brown, Nike logo, has a student card", days_ago(1),
        public_note="Found on a bench")
    db.create_post(
        omar, 2, 2, "found", "Black phone",
        "Black phone, cracked screen, blue case", days_ago(3),
        public_note="Found in the cafeteria")
    db.create_post(
        sara, 3, 5, "lost", "House keys",
        "Three keys, red keychain, small bell", days_ago(4),
        public_note="Lost near Lab 3")

    # Requests
    approved = db.create_request(
        found_wallet, sara, "Brown leather wallet with a Nike logo and my card")
    db.create_request(
        lost_wallet, omar, "I found a brown wallet with a Nike logo on a bench")

    # One approved request with a completed handover
    db.set_request_status(approved, "approved")
    handover = db.create_handover(approved, "Library desk", days_ago(0) + " 12:00")
    db.confirm_handover(handover, "poster")
    db.confirm_handover(handover, "sender")
    db.update_post(found_wallet, status_post="resolved")

    print("Demo data inserted.")


if __name__ == "__main__":
    db = Database()
    db.init_db()
    seed_demo(db)
