## User, Post (abstract), FoundPost, LostPost - Backend 1 | Request, Handover - Backend 2
from typing import Optional

from logic.exceptions import ValidationError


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

    def __init__(self, request_id, finder_id, owner_id):
        self.request_id = request_id
        self.finder_id = finder_id
        self.owner_id = owner_id
        self.confirmed_by = set()

    def confirm(self, user_id):
        self.confirmed_by.add(user_id)

    def is_complete(self):
        return self.finder_id in self.confirmed_by and self.owner_id in self.confirmed_by
