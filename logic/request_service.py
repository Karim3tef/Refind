# RequestService: send/review/cancel requests, confirm_handover — rules R1–R7 — Owner: Backend 2

import os
import secrets
from io import BytesIO
from typing import Any

from PIL import Image

from data import database
from logic.exceptions import ValidationError
from logic.models import Request
from logic.post_service import MAX_PHOTO_BYTES, PHOTO_MESSAGE, PROJECT_DIR

MAX_REQUESTS_PER_DAY = 3
CLEAR_FOLDER = "data/uploads"


class RequestService:
    """Sends, reviews and cancels requests on posts."""

    def __init__(self, db: Any = None, base_dir: str = PROJECT_DIR) -> None:
        # Tests pass their own database and folder, the app uses the real ones
        if db is None:
            db = database.Database()
        self.db = db
        self.base_dir = base_dir

    def send_request(
        self, post_id: int, sender_id: int, details: str, photo_file: Any = None
    ) -> int:
        """Save a new request and return its id. Nothing is saved if a rule fails."""
        post = self.db.get_post(post_id)

        # Check 1: the post exists and is open
        if post is None or post["status"] != "open":
            raise ValidationError("This post is no longer open")

        # Check 2: R1
        if post["user_id"] == sender_id:
            raise ValidationError("You cannot send a request on your own post")

        # Check 3: R2 is also enforced by UNIQUE(post_id, sender_id), but we check first for a clear message
        if self.db.request_exists(post_id, sender_id):
            raise ValidationError("You already sent a request for this post")

        # Check 4: R5, max 3 requests in 24 hours
        if self.db.requests_last_24h(sender_id) >= MAX_REQUESTS_PER_DAY:
            raise ValidationError("Daily request limit reached (3 per day)")

        # Check 5: R4
        details = (details or "").strip()
        Request(post_id=post_id, sender_id=sender_id, details=details).validate()

        # The photo is saved last, so a broken rule leaves no file behind
        photo_path = None
        if photo_file is not None and photo_file.filename:
            photo_path = self._save_photo(photo_file)

        return self.db.add_request(post_id, sender_id, details, photo_path)

    def _save_photo(self, photo_file: Any) -> str:
        # One byte past the limit is enough to know the photo is too big
        photo_bytes = photo_file.read(MAX_PHOTO_BYTES + 1)
        if len(photo_bytes) >= MAX_PHOTO_BYTES:
            raise ValidationError(PHOTO_MESSAGE)

        # Check the real content, because a file name can lie about its type
        try:
            photo = Image.open(BytesIO(photo_bytes), formats=["JPEG", "PNG"])
            photo.load()
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
            raise ValidationError(PHOTO_MESSAGE)

        extension = ".png" if photo.format == "PNG" else ".jpg"
        # Random name, and the clear folder is never served directly (R9)
        photo_path = f"{CLEAR_FOLDER}/{secrets.token_hex(16)}{extension}"
        with open(os.path.join(self.base_dir, photo_path), "wb") as photo_out:
            photo_out.write(photo_bytes)
        return photo_path
