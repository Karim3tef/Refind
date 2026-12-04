# 8 console test cases T1–T8 (Section 14) — Owners: Backend 1 (T6–T8), Backend 2 (T1–T5)
#
# Run with:  python -m tests.test_console

import os
import sys
import tempfile
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from typing import Any

from PIL import Image
from werkzeug.datastructures import FileStorage

from logic.exceptions import ValidationError
from logic.auth_service import AuthService
from logic.models import FoundPost, Handover, LostPost, Post, Request, User
from logic.post_service import MAX_PHOTO_BYTES, PostService
from logic.request_service import RequestService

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


# ---- Send request (BE2-03) ----

class FakeRequestDatabase:
    """Keeps posts and requests in lists, with the method names from Docs/contracts.md.

    Only until the real Database is ready (DB-06).
    """

    def __init__(self) -> None:
        self.posts = []
        self.requests = []
        self.handovers = []

    def add_post(self, user_id: int, status: str = "open") -> int:
        post = {"id": len(self.posts) + 1, "user_id": user_id, "status": status}
        self.posts.append(post)
        return post["id"]

    def get_post(self, post_id: int) -> dict | None:
        for post in self.posts:
            if post["id"] == post_id:
                return post
        return None

    def request_exists(self, post_id: int, sender_id: int) -> bool:
        for request in self.requests:
            if request["post_id"] == post_id and request["sender_id"] == sender_id:
                return True
        return False

    def requests_last_24h(self, sender_id: int) -> int:
        # The real query counts only the last 24 hours (DB-06)
        count = 0
        for request in self.requests:
            if request["sender_id"] == sender_id:
                count = count + 1
        return count

    def add_request(
        self, post_id: int, sender_id: int, details: str, photo_path: str | None
    ) -> int:
        request = {
            "id": len(self.requests) + 1,
            "post_id": post_id,
            "sender_id": sender_id,
            "details": details,
            "photo_path": photo_path,
            "status": "pending",
        }
        self.requests.append(request)
        return request["id"]

    # ---- Review (BE2-05) ----

    def get_request(self, request_id: int) -> dict | None:
        for request in self.requests:
            if request["id"] == request_id:
                return request
        return None

    def list_requests_for_post(self, post_id: int) -> list[dict]:
        found = []
        for request in self.requests:
            if request["post_id"] == post_id:
                found.append(request)
        return found

    def set_request_status(self, request_id: int, status: str, owner_note: str) -> None:
        request = self.get_request(request_id)
        request["status"] = status
        request["owner_note"] = owner_note

    def reject_other_pending(self, post_id: int, approved_request_id: int) -> None:
        for request in self.list_requests_for_post(post_id):
            if request["id"] != approved_request_id and request["status"] == "pending":
                request["status"] = "rejected"

    def set_post_status(self, post_id: int, status: str) -> None:
        self.get_post(post_id)["status"] = status

    def create_handover(self, request_id: int, place: str, meet_time: str) -> int:
        self.handovers.append({"request_id": request_id, "place": place, "meet_time": meet_time})
        return len(self.handovers)


REQUEST_DETAILS = "Black leather wallet, small K scratch on the back"


def test_request_on_own_post() -> None:
    db = FakeRequestDatabase()
    service = RequestService(db)
    post_id = db.add_post(user_id=1)
    expect_error(
        "You cannot send a request on your own post",
        service.send_request,
        post_id,
        1,
        REQUEST_DETAILS,
    )
    assert db.requests == [], "a request on an own post was saved"


def test_duplicate_request() -> None:
    db = FakeRequestDatabase()
    service = RequestService(db)
    post_id = db.add_post(user_id=1)
    assert service.send_request(post_id, 2, REQUEST_DETAILS) == 1
    expect_error(
        "You already sent a request for this post",
        service.send_request,
        post_id,
        2,
        REQUEST_DETAILS,
    )
    assert len(db.requests) == 1, "the duplicate request was saved"


def test_fourth_request_in_a_day() -> None:
    db = FakeRequestDatabase()
    service = RequestService(db)
    for _ in range(3):
        service.send_request(db.add_post(user_id=1), 2, REQUEST_DETAILS)

    message = "Daily request limit reached (3 per day)"
    fourth_post = db.add_post(user_id=1)
    expect_error(message, service.send_request, fourth_post, 2, REQUEST_DETAILS)
    assert len(db.requests) == 3

    # The limit is per student, so another student can still send
    service.send_request(db.add_post(user_id=1), 3, REQUEST_DETAILS)
    assert len(db.requests) == 4


def test_nothing_saved_when_a_rule_fails() -> None:
    db = FakeRequestDatabase()
    service = RequestService(db)

    closed_post = db.add_post(user_id=1, status="matched")
    expect_error(
        "This post is no longer open",
        service.send_request,
        closed_post,
        2,
        REQUEST_DETAILS,
    )
    expect_error(
        "This post is no longer open",
        service.send_request,
        99,
        2,
        REQUEST_DETAILS,
    )

    open_post = db.add_post(user_id=1)
    expect_error(
        "Describe the item in more detail (colour + a unique mark)",
        service.send_request,
        open_post,
        2,
        "black",
    )
    assert db.requests == [], "a request that broke a rule was saved"



# ---- Review requests (BE2-05) ----

MEET_TIME = "2026-12-06 10:00"


def test_second_approval() -> None:
    db = FakeRequestDatabase()
    service = RequestService(db)
    post_id = db.add_post(user_id=1)
    request_b = service.send_request(post_id, 2, REQUEST_DETAILS)
    request_c = service.send_request(post_id, 3, REQUEST_DETAILS)

    result = service.review_request(request_b, 1, True, "", "Library", MEET_TIME)
    assert result["status"] == "approved"
    assert len(db.handovers) == 1, "approving didn't create a handover"
    assert db.get_post(post_id)["status"] == "matched"
    assert db.get_request(request_c)["status"] == "rejected", "the other request stayed pending"

    expect_error(
        "This post already has an approved request",
        service.review_request,
        request_c,
        1,
        True,
        "",
        "Library",
        MEET_TIME,
    )
    assert len(db.handovers) == 1, "a second handover was created"


def test_only_poster_reviews() -> None:
    db = FakeRequestDatabase()
    service = RequestService(db)
    post_id = db.add_post(user_id=1)
    request_id = service.send_request(post_id, 2, REQUEST_DETAILS)

    # The sender and a third user can't review either
    for user_id in [2, 3]:
        expect_error(
            "Only the poster can review this request",
            service.review_request,
            request_id,
            user_id,
            True,
            "",
            "Library",
            MEET_TIME,
        )
    assert db.get_request(request_id)["status"] == "pending"
    assert db.handovers == []


def test_reject_stores_note() -> None:
    db = FakeRequestDatabase()
    service = RequestService(db)
    post_id = db.add_post(user_id=1)
    request_id = service.send_request(post_id, 2, REQUEST_DETAILS)

    service.review_request(request_id, 1, False, "The wallet has no scratch")
    assert db.get_request(request_id)["status"] == "rejected"
    assert db.get_request(request_id)["owner_note"] == "The wallet has no scratch"
    assert db.get_post(post_id)["status"] == "open", "a rejection changed the post"
    assert db.handovers == []


def test_approve_needs_place_and_time() -> None:
    db = FakeRequestDatabase()
    service = RequestService(db)
    post_id = db.add_post(user_id=1)
    request_id = service.send_request(post_id, 2, REQUEST_DETAILS)

    message = "Enter a meeting place and time"
    expect_error(message, service.review_request, request_id, 1, True, "", "", MEET_TIME)
    expect_error(message, service.review_request, request_id, 1, True, "", "Library", " ")
    assert db.get_request(request_id)["status"] == "pending"
    assert db.get_post(post_id)["status"] == "open"
    assert db.handovers == []


# ---- Create post (BE1-05) ----

class FakePostDatabase:
    """Keeps posts in a list, with the method names from Docs/contracts.md.

    Only until the real Database is ready (DB-05).
    """

    def __init__(self) -> None:
        self.posts = []

    def list_categories(self) -> list[dict]:
        return [{"id": 1, "name": "Wallet"}, {"id": 2, "name": "Phone"}]

    def list_locations(self) -> list[dict]:
        return [{"id": 1, "name": "Library", "building": "Main"}]

    def create_post(self, **post: Any) -> int:
        post["id"] = len(self.posts) + 1
        post["status"] = "open"
        post["created_at"] = "2026-01-01 10:00:00"
        self.posts.append(post)
        return post["id"]

    def get_post(self, post_id: int) -> dict | None:
        for post in self.posts:
            if post["id"] == post_id:
                return post
        return None

    def count_open_lost_posts(self, user_id: int) -> int:
        count = 0
        for post in self.posts:
            is_open_lost = post["type"] == "lost" and post["status"] == "open"
            if post["user_id"] == user_id and is_open_lost:
                count = count + 1
        return count

    def similar_posts(self, post_id: int) -> list[dict]:
        # The date and status conditions are the real query's job (DB-05)
        new_post = self.get_post(post_id)
        matches = []
        for post in self.posts:
            same_category = post["category_id"] == new_post["category_id"]
            if post["type"] != new_post["type"] and same_category:
                matches.append(post)
        return matches[:5]


def make_post_form(**changes: str) -> dict:
    """Return a valid New post form with some fields changed."""
    form = {
        "category_id": "1",
        "location_id": "1",
        "title": "Black wallet",
        "public_note": "Lost near the entrance",
        "hidden_details": SECRET_TEXT,
        "event_date": days_ago(1),
    }
    form.update(changes)
    return form


def make_photo(image_format: str = "JPEG", **save_options: Any) -> FileStorage:
    """Return an uploaded photo: half black, half white."""
    image = Image.new("RGB", (1200, 800), "white")
    image.paste("black", (0, 0, 600, 800))
    stream = BytesIO()
    image.save(stream, image_format, **save_options)
    stream.seek(0)
    return FileStorage(stream=stream, filename="my wallet.jpg")


def make_post_service(folder: str) -> PostService:
    """Return a PostService that saves its photos in a temporary folder."""
    os.makedirs(os.path.join(folder, "data/uploads"))
    os.makedirs(os.path.join(folder, "static/uploads"))
    return PostService(FakePostDatabase(), folder)


def list_saved_photos(folder: str) -> list[str]:
    """Return every photo name saved in the temporary folder."""
    clear_photos = os.listdir(os.path.join(folder, "data/uploads"))
    blurred_photos = os.listdir(os.path.join(folder, "static/uploads"))
    return clear_photos + blurred_photos


def test_create_post_form() -> None:
    service = PostService(FakePostDatabase())
    expect_error("Choose found or lost", service.create_post, 1, "stolen", make_post_form())
    wrong_fields = [
        ({"title": "  "}, "Enter a title"),
        ({"hidden_details": "short"}, "Hidden details must be at least 10 characters"),
        ({"category_id": "99"}, "Choose a category"),
        ({"category_id": "abc"}, "Choose a category"),
        ({"location_id": ""}, "Choose a location"),
        ({"event_date": days_ago(-1)}, "Pick a date within the last 90 days"),
    ]
    for changes, message in wrong_fields:
        form = make_post_form(**changes)
        expect_error(message, service.create_post, 1, "lost", form)
    assert service.db.posts == [], "a wrong post was saved"


def test_lost_post_limit() -> None:
    service = PostService(FakePostDatabase())
    for _ in range(3):
        service.create_post(1, "lost", make_post_form())
    message = "You already have 3 open lost posts"
    expect_error(message, service.create_post, 1, "lost", make_post_form())
    assert len(service.db.posts) == 3

    # Found posts and other users don't count, and a closed post frees a place
    service.create_post(1, "found", make_post_form())
    service.create_post(2, "lost", make_post_form())
    service.db.get_post(1)["status"] = "resolved"
    service.create_post(1, "lost", make_post_form())


def test_photo_is_blurred() -> None:
    with tempfile.TemporaryDirectory() as folder:
        service = make_post_service(folder)
        exif = Image.Exif()
        exif[0x010E] = "SECRET-EXIF"
        photo = make_photo(exif=exif, comment=b"SECRET-COMMENT")
        original_bytes = photo.read()
        photo.seek(0)

        post, _ = service.create_post(1, "found", make_post_form(), photo)

        assert post.photo_path.startswith("data/uploads/")
        assert post.blurred_path.startswith("static/uploads/")
        clear_name = os.path.splitext(os.path.basename(post.photo_path))[0]
        assert "wallet" not in clear_name, "the student's file name was kept"
        assert clear_name not in post.blurred_path, "both photos have the same name"

        with open(os.path.join(folder, post.photo_path), "rb") as clear_file:
            assert clear_file.read() == original_bytes
        blurred_file_path = os.path.join(folder, post.blurred_path)
        with open(blurred_file_path, "rb") as blurred_file:
            assert b"SECRET" not in blurred_file.read(), "private metadata was kept"

        # A sharp edge jumps from black to white, a blurred one passes through grey
        with Image.open(blurred_file_path) as blurred:
            middle = blurred.convert("L").getpixel((blurred.width // 2, 100))
            assert max(blurred.size) <= 400
        assert 60 < middle < 200, "the photo isn't blurred"


def test_photo_types() -> None:
    with tempfile.TemporaryDirectory() as folder:
        service = make_post_service(folder)
        post, _ = service.create_post(1, "found", make_post_form(), make_photo("PNG"))
        assert post.photo_path.endswith(".png")

        # The photo is optional: an empty file input has no file name
        no_photo = FileStorage(stream=BytesIO(), filename="")
        post, _ = service.create_post(1, "found", make_post_form(), no_photo)
        assert post.photo_path is None
        assert post.to_public_dict()["blurred_photo_url"] is None


def test_wrong_photos() -> None:
    with tempfile.TemporaryDirectory() as folder:
        service = make_post_service(folder)
        cut_photo = FileStorage(BytesIO(make_photo().read()[:2000]), filename="cut.jpg")
        # Valid photos with zeros added at the end, so only their size is different
        photo_bytes = make_photo().read()
        too_big = FileStorage(
            BytesIO(photo_bytes.ljust(MAX_PHOTO_BYTES, b"\0")), filename="big.jpg"
        )
        wrong_photos = [
            FileStorage(BytesIO(b"<script>alert(1)</script>"), filename="fake.jpg"),
            make_photo("GIF"),
            cut_photo,
            too_big,
        ]
        for photo in wrong_photos:
            expect_error(
                "Upload a JPG or PNG photo under 5 MB",
                service.create_post,
                1,
                "found",
                make_post_form(),
                photo,
            )

        # A broken rule must not leave a photo behind either
        form = make_post_form(event_date=days_ago(-1))
        message = "Pick a date within the last 90 days"
        expect_error(message, service.create_post, 1, "found", form, make_photo())

        assert list_saved_photos(folder) == [], "a rejected photo was saved"
        assert service.db.posts == [], "a post with a wrong photo was saved"

        just_under = FileStorage(
            BytesIO(photo_bytes.ljust(MAX_PHOTO_BYTES - 1, b"\0")), filename="ok.jpg"
        )
        service.create_post(1, "found", make_post_form(), just_under)


def test_similar_posts_are_public() -> None:
    service = PostService(FakePostDatabase())
    service.create_post(1, "found", make_post_form())
    post, similar_posts = service.create_post(2, "lost", make_post_form())

    assert post.to_owner_dict()["hidden_details"] == SECRET_TEXT, "details weren't saved"
    assert len(similar_posts) == 1
    assert similar_posts[0]["category"] == "Wallet"
    assert similar_posts[0]["area"] == "Library"
    assert SECRET_TEXT not in str(similar_posts)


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
    ("T1 Request on your own post is rejected (R1)", test_request_on_own_post),
    ("T2 Duplicate request is rejected (R2)", test_duplicate_request),
    ("T5 4th request in a day is rejected (R5)", test_fourth_request_in_a_day),
    ("Nothing is saved when a send_request rule fails", test_nothing_saved_when_a_rule_fails),
    ("T3 Second approval is rejected (R3)", test_second_approval),
    ("Only the poster can review a request (R6)", test_only_poster_reviews),
    ("Reject stores the note", test_reject_stores_note),
    ("Approve needs a place and a time", test_approve_needs_place_and_time),
    ("Handover needs both sides to confirm (R7)", test_handover_confirm),
    ("Wrong New post forms are rejected (R8)", test_create_post_form),
    ("4th open lost post is rejected (R11)", test_lost_post_limit),
    ("Public photo is blurred and has no metadata (R9)", test_photo_is_blurred),
    ("JPG, PNG and no photo are accepted", test_photo_types),
    ("Wrong photos are rejected and not saved", test_wrong_photos),
    ("Similar posts have no hidden details (R9)", test_similar_posts_are_public),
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


