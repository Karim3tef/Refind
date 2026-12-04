# 8 console test cases T1–T8 (Section 14) — Owners: Backend 1 (T6–T8), Backend 2 (T1–T5)
#
# Run with:  python -m tests.test_console

import os
import sys
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from typing import Any

from logic.exceptions import ValidationError
from logic.auth_service import AuthService
from logic.models import FoundPost, Handover, LostPost, Post, Request, User

# Fixed here, so the tests don't depend on anyone's .env
os.environ["UNIVERSITY_EMAIL_DOMAIN"] = "uni.edu.eg"

SECRET_TEXT = "Red stripe inside, small K scratch"


# ---- Helpers ----

def days_ago(days: int) -> str:
    """Return the date this many days ago, as YYYY-MM-DD."""
    return (date.today() - timedelta(days=days)).isoformat()


def expect_error(message: str, action: Callable, *args: Any, **kwargs: Any) -> None:
    """Check that the action raises ValidationError with exactly this message."""
    try:
        action(*args, **kwargs)
    except ValidationError as e:
        assert str(e) == message, f"expected '{message}', got '{e}'"
        return
    raise AssertionError(f"no error, expected '{message}'")


# ---- Accounts (BE1-04) ----

class FakeUserDatabase:
    """Keeps users in a list, with the method names from Docs/contracts.md.

    Only until the real Database is ready (DB-04).
    """

    def __init__(self) -> None:
        self.users = []

    def create_user(
        self,
        full_name: str,
        email: str,
        student_id: str,
        phone: str | None,
        password_hash: str,
    ) -> int:
        user = {
            "id": len(self.users) + 1,
            "full_name": full_name,
            "email": email,
            "student_id": student_id,
            "phone": phone,
            "password_hash": password_hash,
            "role": "student",
            "is_banned": 0,
        }
        self.users.append(user)
        return user["id"]

    def get_user(self, user_id: int) -> dict | None:
        for user in self.users:
            if user["id"] == user_id:
                return user
        return None

    def get_user_by_email(self, email: str) -> dict | None:
        for user in self.users:
            if user["email"] == email:
                return user
        return None

    def list_users(self) -> list[dict]:
        return self.users


def register_sara(service: AuthService, **changes: str) -> User:
    """Register a valid student with some fields changed."""
    account = {
        "full_name": "Sara Ali",
        "email": "sara@uni.edu.eg",
        "student_id": "20230145",
        "phone": "01012345678",
        "password": "password123",
    }
    account.update(changes)
    return service.register(**account)


def test_register_email() -> None:
    service = AuthService(FakeUserDatabase())
    wrong_emails = [
        "sara@gmail.com",
        "sara@notuni.edu.eg",
        "sara@uni.edu.eg.evil.com",
        "sara@evil.com@uni.edu.eg",
        "sa ra@uni.edu.eg",
        "@uni.edu.eg",
        "",
    ]
    for email in wrong_emails:
        expect_error("Use your university email", register_sara, service, email=email)
    assert service.db.users == [], "a wrong email was saved"


def test_register_duplicates() -> None:
    service = AuthService(FakeUserDatabase())
    register_sara(service)
    expect_error(
        "Student ID already registered",
        register_sara,
        service,
        email="omar@uni.edu.eg",
        student_id=" 20230145 ",
    )
    expect_error(
        "Email already registered",
        register_sara,
        service,
        email="SARA@uni.edu.eg",
        student_id="20239999",
    )
    assert len(service.db.users) == 1


def test_register_other_fields() -> None:
    service = AuthService(FakeUserDatabase())
    wrong_fields = [
        ({"full_name": " "}, "Enter your full name"),
        ({"student_id": " "}, "Enter your student ID"),
        ({"phone": "123"}, "Phone number must be 11 digits"),
        ({"phone": "٠١٠١٢٣٤٥٦٧٨"}, "Phone number must be 11 digits"),
        ({"password": "short"}, "Password must be at least 8 characters"),
    ]
    for changes, message in wrong_fields:
        expect_error(message, register_sara, service, **changes)

    # The phone is optional
    assert register_sara(service, phone="").phone is None


def test_password_and_login() -> None:
    service = AuthService(FakeUserDatabase())
    user = register_sara(service)
    row = service.db.get_user(user.id)
    assert "password123" not in row["password_hash"], "the password isn't hashed"

    assert service.login(" SARA@uni.edu.eg ", "password123").id == user.id
    assert not user.is_admin()
    message = "Wrong email or password"
    expect_error(message, service.login, "sara@uni.edu.eg", "wrong-password")
    expect_error(message, service.login, "nobody@uni.edu.eg", "password123")


def test_banned_user() -> None:
    service = AuthService(FakeUserDatabase())
    user = register_sara(service)
    assert service.get_current_user(user.id).id == user.id

    service.db.get_user(user.id)["is_banned"] = 1
    expect_error("This account is banned", service.login, user.email, "password123")
    assert service.get_current_user(user.id) is None
    assert service.get_current_user(999) is None


# ---- Models (BE1-03) ----

def make_user(**changes: str) -> User:
    """Return a valid user with some fields changed."""
    fields = {
        "full_name": "Sara Ali",
        "email": "sara@uni.edu.eg",
        "student_id": "20230145",
        "phone": "01012345678",
    }
    fields.update(changes)
    return User(**fields)


def make_post_fields(**changes: Any) -> dict:
    """Return the fields every post shares, with some of them changed."""
    fields = {
        "user_id": 1,
        "category_id": 1,
        "location_id": 1,
        "title": "Black wallet",
        "hidden_details": SECRET_TEXT,
        "event_date": days_ago(1),
    }
    fields.update(changes)
    return fields


def test_user_email() -> None:
    wrong_emails = [
        "sara@gmail.com",
        "sara@notuni.edu.eg",
        "sara@uni.edu.eg.evil.com",
        "sara@evil.com@uni.edu.eg",
        "sa ra@uni.edu.eg",
        "@uni.edu.eg",
        "",
    ]
    for email in wrong_emails:
        expect_error("Use your university email", make_user(email=email).validate)
    make_user(email="sara@UNI.edu.eg").validate()


def test_user_fields() -> None:
    expect_error("Enter your full name", make_user(full_name="").validate)
    expect_error("Enter your student ID", make_user(student_id="").validate)
    for phone in ["123", "0101234567a", "٠١٠١٢٣٤٥٦٧٨"]:
        expect_error("Phone number must be 11 digits", make_user(phone=phone).validate)

    # The phone is optional
    make_user(phone=None).validate()
    assert make_user(role="admin").is_admin()
    assert not make_user().is_admin()


def test_post_is_abstract() -> None:
    try:
        Post(**make_post_fields())
    except TypeError:
        return
    raise AssertionError("Post was created directly")


def test_post_fields() -> None:
    expect_error("Enter a title", LostPost(**make_post_fields(title="")).validate)
    post = LostPost(**make_post_fields(hidden_details="9 letters"))
    expect_error("Hidden details must be at least 10 characters", post.validate)


def test_event_date() -> None:
    # A day in the allowed range, so only its format is wrong
    no_dashes = days_ago(1).replace("-", "")
    for wrong_date in [days_ago(-1), days_ago(91), "", "yesterday", no_dashes]:
        post = FoundPost(**make_post_fields(event_date=wrong_date))
        expect_error("Pick a date within the last 90 days", post.validate)

    # Today and exactly 90 days ago are both allowed
    FoundPost(**make_post_fields(event_date=days_ago(0))).validate()
    FoundPost(**make_post_fields(event_date=days_ago(90))).validate()


def test_days_open() -> None:
    two_days_ago = datetime.now(timezone.utc) - timedelta(days=2)
    created_at = two_days_ago.strftime("%Y-%m-%d %H:%M:%S")
    assert LostPost(**make_post_fields(created_at=created_at)).days_open() == 2
    assert LostPost(**make_post_fields()).days_open() == 0


def test_public_dict_is_safe() -> None:
    found = FoundPost(
        photo_path="data/uploads/clear.jpg",
        blurred_path="static/uploads/blurred.jpg",
        **make_post_fields(),
    )
    lost = LostPost(**make_post_fields())

    for post in [found, lost]:
        public_data = post.to_public_dict()
        assert "hidden_details" not in public_data
        assert "photo_path" not in public_data
        assert SECRET_TEXT not in str(public_data)
        assert "clear.jpg" not in str(public_data)
        assert post.to_owner_dict()["hidden_details"] == SECRET_TEXT

    assert found.to_public_dict()["blurred_photo_url"] == "/static/uploads/blurred.jpg"
    assert found.to_owner_dict()["photo_path"] == "data/uploads/clear.jpg"
    assert "blurred_photo_url" not in lost.to_public_dict()
    assert found.request_label() == "This is mine"
    assert lost.request_label() == "I found it"

# ---- Requests (BE2-02) ----

def test_request_details() -> None:
    message = "Describe the item in more detail (colour + a unique mark)"
    expect_error(message, Request(post_id=1, sender_id=2, details="black").validate)
    expect_error(message, Request(post_id=1, sender_id=2, details=None).validate)
    Request(post_id=1, sender_id=2, details="Black leather wallet, small K scratch").validate()


def test_handover_confirm() -> None:
    handover = Handover(request_id=1, poster_id=10, sender_id=20, place="Library", meet_time="2026-12-05 10:00")
    assert handover.is_complete() is False
    handover.confirm(10)
    assert handover.is_complete() is False
    handover.confirm(20)
    assert handover.is_complete() is True
    expect_error(
        "Only the poster or the sender can confirm this handover",
        handover.confirm,
        99,
    )
    
# ---- Run the tests ----

TESTS = [
    ("Only university emails can register (R10)", test_register_email),
    ("Student ID and email are unique (R10)", test_register_duplicates),
    ("Wrong register fields are rejected", test_register_other_fields),
    ("Password is hashed and login works", test_password_and_login),
    ("Banned users are logged out", test_banned_user),
    ("Only university emails are valid (R10)", test_user_email),
    ("Wrong user fields are rejected", test_user_fields),
    ("Post is abstract", test_post_is_abstract),
    ("Wrong post fields are rejected", test_post_fields),
    ("T6 Wrong event dates are rejected (R8)", test_event_date),
    ("days_open() counts from the creation day", test_days_open),
    ("Public data has no private fields (R9)", test_public_dict_is_safe),
    ("T4 Too-short request is rejected (R4)", test_request_details),
    ("Handover needs both sides to confirm (R7)", test_handover_confirm),
]


def run_tests() -> int:
    """Run every test, print PASS or FAIL, and return how many failed."""
    failed = 0
    for name, test in TESTS:
        # One broken test shouldn't stop the rest
        try:
            test()
            print(f"PASS  {name}")
        except Exception as e:
            failed = failed + 1
            print(f"FAIL  {name}: {type(e).__name__}: {e}")
    print(f"{len(TESTS) - failed} of {len(TESTS)} tests passed")
    return failed


if __name__ == "__main__":
    if run_tests() > 0:
        sys.exit(1)
