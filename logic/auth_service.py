# AuthService: register(), login(), get_current_user() — Owner: Backend 1

from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

from data import database
from logic.exceptions import ValidationError
from logic.models import User

MIN_PASSWORD_LENGTH = 8


class AuthService:
    """Creates accounts and checks who is logging in."""

    def __init__(self, db: Any = None) -> None:
        # Tests pass their own database, the app uses the real one
        if db is None:
            db = database.Database()
        self.db = db

    def register(
        self, full_name: str, email: str, student_id: str, phone: str, password: str
    ) -> User:
        """Create a student account and return it."""
        user = User(
            full_name=full_name.strip(),
            # Lower case, so Sara@... and sara@... can't be two accounts
            email=email.strip().lower(),
            student_id=student_id.strip(),
            # The phone column allows NULL but not an empty text
            phone=phone.strip() or None,
        )
        user.validate()
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError("Password must be at least 8 characters")

        # R10 is also enforced by UNIQUE, but we check first for a clear message
        if self._student_id_exists(user.student_id):
            raise ValidationError("Student ID already registered")
        if self.db.get_user_by_email(user.email) is not None:
            raise ValidationError("Email already registered")

        user.id = self.db.create_user(
            user.full_name,
            user.email,
            user.student_id,
            user.phone,
            generate_password_hash(password),
        )
        return user

    def login(self, email: str, password: str) -> User:
        """Return the user if the email and password are right."""
        row = self.db.get_user_by_email(email.strip().lower())
        # Same message for both cases, so it doesn't show which emails are registered
        if row is None or not check_password_hash(row["password_hash"], password):
            raise ValidationError("Wrong email or password")
        if row["is_banned"]:
            raise ValidationError("This account is banned")
        return self._build_user(row)

    def get_current_user(self, user_id: int) -> User | None:
        """Return the logged-in user, or None if deleted or banned."""
        row = self.db.get_user(user_id)
        if row is None or row["is_banned"]:
            return None
        return self._build_user(row)

    def _student_id_exists(self, student_id: str) -> bool:
        for row in self.db.list_users():
            if row["student_id"] == student_id:
                return True
        return False

    def _build_user(self, row: dict) -> User:
        return User(
            full_name=row["full_name"],
            email=row["email"],
            student_id=row["student_id"],
            phone=row["phone"],
            role=row["role"],
            user_id=row["id"],
        )
