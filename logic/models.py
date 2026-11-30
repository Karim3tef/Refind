# User, Post (abstract), FoundPost, LostPost - Backend 1 | Request, Handover - Backend 2
from typing import Optional

from logic.exceptions import PermissionDeniedError, ValidationError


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
        place: str,
        meet_time: str,
        id: Optional[int] = None,
        poster_ok: bool = False,
        sender_ok: bool = False,
    ) -> None:
        self.id = id
        self.request_id = request_id
        self.place = place
        self.meet_time = meet_time
        self.poster_ok = poster_ok
        self.sender_ok = sender_ok

    def confirm(self, user_id: int, poster_id: int, sender_id: int) -> None:
        """R7: mark the poster's or the sender's side as confirmed."""
        if user_id == poster_id:
            self.poster_ok = True
        elif user_id == sender_id:
            self.sender_ok = True
        else:
            raise PermissionDeniedError(
                "Only the poster or the sender can confirm this handover"
            )

    def is_complete(self) -> bool:
        """Return True when both sides have confirmed."""
        return self.poster_ok and self.sender_ok
