# User, Post (abstract), FoundPost, LostPost — Backend 1 | Request, Handover — Backend 2

import os
from abc import ABC, abstractmethod
from datetime import date, datetime, timezone
from typing import Any, Optional

from logic.exceptions import PermissionDeniedError, ValidationError

MAX_POST_AGE_DAYS = 90
MIN_HIDDEN_DETAILS_LENGTH = 10


class User:
    """A registered student or admin. Never holds the password hash."""

    def __init__(
        self,
        full_name: str,
        email: str,
        student_id: str,
        phone: str | None = None,
        role: str = "student",
        user_id: int | None = None,
    ) -> None:
        self.id = user_id
        self.full_name = full_name
        self.email = email
        self.student_id = student_id
        self.phone = phone
        self.role = role

    def validate(self) -> None:
        """Raise ValidationError if any field is missing or wrong."""
        if self.full_name == "":
            raise ValidationError("Enter your full name")
        if self.student_id == "":
            raise ValidationError("Enter your student ID")
        if not self._has_university_email():
            raise ValidationError("Use your university email")  # R10
        if self.phone and not self._has_valid_phone():
            raise ValidationError("Phone number must be 11 digits")

    def is_admin(self) -> bool:
        """Return True if this user is an admin."""
        return self.role == "admin"

    def _has_university_email(self) -> bool:
        allowed_domain = os.environ.get("UNIVERSITY_EMAIL_DOMAIN", "").strip().lower()
        if allowed_domain == "":
            raise RuntimeError("UNIVERSITY_EMAIL_DOMAIN is missing. Set it in .env.")

        # split() with no argument also catches tabs and new lines inside the email
        if len(self.email.split()) != 1:
            return False
        # Compare the whole domain: endswith() would also accept "not" + allowed_domain
        parts = self.email.split("@")
        if len(parts) != 2 or parts[0] == "":
            return False
        return parts[1].lower() == allowed_domain

    def _has_valid_phone(self) -> bool:
        # isdigit() alone also accepts Arabic digits, so isascii() keeps it to 0-9
        return len(self.phone) == 11 and self.phone.isascii() and self.phone.isdigit()


class Post(ABC):
    """What found and lost posts share. Use FoundPost or LostPost, not this class."""

    type = ""

    def __init__(
        self,
        user_id: int,
        category_id: int | None,
        location_id: int | None,
        title: str,
        hidden_details: str,
        event_date: str,
        category: str = "",
        area: str = "",
        status: str = "open",
        created_at: str | None = None,
        post_id: int | None = None,
    ) -> None:
        self.id = post_id
        self.user_id = user_id
        self.category_id = category_id
        self.location_id = location_id
        self.title = title
        self.event_date = event_date
        self.category = category
        self.area = area
        self.status = status
        self.created_at = created_at
        # R9: private on purpose, only to_owner_dict() gives it out
        self._hidden_details = hidden_details

    def validate(self) -> None:
        """Raise ValidationError if any field is missing or wrong."""
        if self.title == "":
            raise ValidationError("Enter a title")
        if len(self._hidden_details) < MIN_HIDDEN_DETAILS_LENGTH:
            raise ValidationError("Hidden details must be at least 10 characters")
        self._validate_event_date()

    def _validate_event_date(self) -> None:
        # R8: not in the future and not more than 90 days ago
        message = "Pick a date within the last 90 days"
        try:
            event_day = date.fromisoformat(self.event_date)
        except ValueError:
            raise ValidationError(message)

        # SQLite compares dates as text, so only the exact YYYY-MM-DD form is safe
        if event_day.isoformat() != self.event_date:
            raise ValidationError(message)

        days_ago = (date.today() - event_day).days
        if days_ago < 0 or days_ago > MAX_POST_AGE_DAYS:
            raise ValidationError(message)

    @abstractmethod
    def to_public_dict(self) -> dict:
        """Return only what every signed-in user may see (R9)."""

    @abstractmethod
    def request_label(self) -> str:
        """Return the text of the request button."""

    def _public_fields(self) -> dict:
        # R9: list each public field by name, so a new private field can't slip in
        return {
            "id": self.id,
            "type": self.type,
            "title": self.title,
            "category": self.category,
            "area": self.area,
            "date": self.event_date,
            "status": self.status,
        }

    def to_owner_dict(self) -> dict:
        """Return the public data plus the private fields. Poster and admins only (R9)."""
        owner_data = self.to_public_dict()
        owner_data["user_id"] = self.user_id
        owner_data["category_id"] = self.category_id
        owner_data["location_id"] = self.location_id
        owner_data["event_date"] = self.event_date
        owner_data["hidden_details"] = self._hidden_details
        return owner_data

    def days_open(self) -> int:
        """Return how many days ago the post was created."""
        if self.created_at is None:
            return 0
        created_day = date.fromisoformat(self.created_at[:10])
        # SQLite saves CURRENT_TIMESTAMP in UTC, so today must be in UTC too
        today = datetime.now(timezone.utc).date()
        return (today - created_day).days


class FoundPost(Post):
    """An item someone found. Other users only see its blurred photo."""

    type = "found"

    def __init__(
        self,
        photo_path: str | None = None,
        blurred_path: str | None = None,
        **post_fields: Any,
    ) -> None:
        # post_fields are the fields every post shares, see Post.__init__
        super().__init__(**post_fields)
        self.photo_path = photo_path
        self.blurred_path = blurred_path

    def to_public_dict(self) -> dict:
        """Return the public card with the blurred photo, never the clear one (R9)."""
        public_data = self._public_fields()
        public_data["blurred_photo_url"] = None
        if self.blurred_path:
            public_data["blurred_photo_url"] = "/" + self.blurred_path
        return public_data

    def to_owner_dict(self) -> dict:
        """Return the owner data plus the clear photo path."""
        owner_data = super().to_owner_dict()
        owner_data["photo_path"] = self.photo_path
        return owner_data

    def request_label(self) -> str:
        """Return the button text for the item's owner."""
        return "This is mine"


class LostPost(Post):
    """An item someone lost. It has a public note instead of a photo."""

    type = "lost"

    def __init__(self, public_note: str = "", **post_fields: Any) -> None:
        super().__init__(**post_fields)
        self.public_note = public_note

    def to_public_dict(self) -> dict:
        """Return the public card. Lost posts have no photo."""
        return self._public_fields()

    def to_owner_dict(self) -> dict:
        """Return the owner data plus the public note, for the edit form."""
        owner_data = super().to_owner_dict()
        owner_data["public_note"] = self.public_note
        return owner_data

    def request_label(self) -> str:
        """Return the button text for someone who found the item."""
        return "I found it"


class Request:
    """A request from someone who says an item is theirs."""

    def __init__(
        self,
        post_id: int,
        sender_id: int,
        details: Optional[str],
        id: Optional[int] = None,
        photo_path: Optional[str] = None,
        status: str = "pending",
        note: str = "",
    ) -> None:
        self.id = id
        self.post_id = post_id
        self.sender_id = sender_id
        self.details = details
        self.photo_path = photo_path
        self.status = status
        self.note = note

    def validate(self) -> None:
        """R4: details must be at least 20 characters, else raise ValidationError."""
        if self.details is None or len(self.details.strip()) < 20:
            raise ValidationError(
                "Describe the item in more detail (colour + a unique mark)"
            )

    def approve(self) -> None:
        """Mark the request as approved."""
        self.status = "approved"

    def reject(self, note: str) -> None:
        """Mark the request as rejected with a note."""
        self.status = "rejected"
        self.note = note


class Handover:
    """The meeting where the item is handed over. Both sides must confirm."""

    def __init__(
        self,
        request_id: int,
        poster_id: int,
        sender_id: int,
        place: str,
        meet_time: str,
        id: Optional[int] = None,
        poster_ok: bool = False,
        sender_ok: bool = False,
    ) -> None:
        self.id = id
        self.request_id = request_id
        self.poster_id = poster_id
        self.sender_id = sender_id
        self.place = place
        self.meet_time = meet_time
        self.poster_ok = poster_ok
        self.sender_ok = sender_ok

    def confirm(self, user_id: int) -> None:
        """R7: mark the poster's or the sender's side as confirmed."""
        if user_id == self.poster_id:
            self.poster_ok = True
        elif user_id == self.sender_id:
            self.sender_ok = True
        else:
            raise PermissionDeniedError(
                "Only the poster or the sender can confirm this handover"
            )

    def is_complete(self) -> bool:
        """Return True when both sides have confirmed."""
        return bool(self.poster_ok and self.sender_ok)
