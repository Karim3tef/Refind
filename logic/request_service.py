# RequestService: send/review/cancel requests, confirm_handover — rules R1–R7 — Owner: Backend 2

import os
import secrets
from io import BytesIO
from typing import Any

from PIL import Image

from data import database
from logic.exceptions import PermissionDeniedError, ValidationError
from logic.models import Handover, Request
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

    def review_request(
        self,
        request_id: int,
        poster_id: int,
        approve: bool,
        note: str = "",
        place: str = "",
        meet_time: str = "",
    ) -> dict:
        """Approve or reject a pending request. Return its new status and the handover id."""
        request_row = self.db.get_request(request_id)
        if request_row is None:
            raise ValidationError("This request does not exist")
        post = self.db.get_post(request_row["post_id"])

        # R6: only the poster
        if post["user_id"] != poster_id:
            raise PermissionDeniedError("Only the poster can review this request")

        # R3: checked before the pending check, so a second approval gets this message
        if approve and post["status"] != "open":
            raise ValidationError("This post already has an approved request")
        if request_row["status"] != "pending":
            raise ValidationError("This request was already reviewed")

        place = (place or "").strip()
        meet_time = (meet_time or "").strip()
        if approve and (place == "" or meet_time == ""):
            raise ValidationError("Enter a meeting place and time")

        request = Request(
            post_id=request_row["post_id"],
            sender_id=request_row["sender_id"],
            details=request_row["details"],
            id=request_id,
            status=request_row["status"],
        )
        if not approve:
            request.reject((note or "").strip())
            self.db.set_request_status(request_id, request.status, request.note)
            return {"status": request.status, "handover_id": None}

        request.approve()
        self.db.set_request_status(request_id, request.status, "")
        # R3: the other pending requests on this post are rejected
        self.db.reject_other_pending(request_row["post_id"], request_id)
        self.db.set_post_status(request_row["post_id"], "matched")
        handover_id = self.db.create_handover(request_id, place, meet_time)
        return {"status": request.status, "handover_id": handover_id}

    def requests_for_review(self, post_id: int, poster_id: int) -> tuple[dict, list[dict]]:
        """Return the post and its requests for the poster's review page (R6)."""
        post = self.db.get_post(post_id)
        if post is None:
            raise ValidationError("This post is no longer open")
        if post["user_id"] != poster_id:
            raise PermissionDeniedError("Only the poster can review this request")
        return post, self.db.list_requests_for_post(post_id)

    def confirm_handover(self, handover_id: int, user_id: int) -> bool:
        """R7: confirm my side. Return True only when both sides have confirmed."""
        handover_row = self.db.get_handover(handover_id)
        if handover_row is None:
            raise ValidationError("This handover does not exist")

        request_row = self.db.get_request(handover_row["request_id"])
        post = self.db.get_post(request_row["post_id"])
        handover = Handover(
            request_id=handover_row["request_id"],
            poster_id=post["user_id"],
            sender_id=request_row["sender_id"],
            place=handover_row["place"],
            meet_time=handover_row["meet_time"],
            id=handover_id,
            poster_ok=bool(handover_row["poster_ok"]),
            sender_ok=bool(handover_row["sender_ok"]),
        )

        # R7: only the poster or the sender can confirm this handover
        handover.confirm(user_id)
        side = "poster" if user_id == handover.poster_id else "sender"
        self.db.set_handover_ok(handover_id, side)

        # The post stays matched until the other side confirms too
        if not handover.is_complete():
            return False
        self.db.complete_handover(handover_id)
        self.db.set_post_status(request_row["post_id"], "resolved")
        return True

    def cancel_request(self, request_id: int, sender_id: int) -> None:
        """Cancel my own request, while it is still pending."""
        request_row = self.db.get_request(request_id)
        if request_row is None:
            raise ValidationError("This request does not exist")
        if request_row["sender_id"] != sender_id:
            raise PermissionDeniedError("Only the sender can cancel this request")
        if request_row["status"] != "pending":
            raise ValidationError("Only a pending request can be cancelled")
        self.db.set_request_status(request_id, "cancelled", "")

    def my_requests(self, sender_id: int) -> list[dict]:
        """Return the requests I sent, each with its public post and its handover."""
        categories = self.db.list_categories()
        locations = self.db.list_locations()
        my_requests = []
        for request_row in self.db.list_requests_by_sender(sender_id):
            post_row = self.db.get_post(request_row["post_id"])
            # A deleted post leaves the request in the list, without a card
            if post_row is None:
                request_row["post"] = None
            else:
                request_row["post"] = self._public_post(post_row, categories, locations)
            request_row["handover"] = self.db.get_handover_by_request(request_row["id"])
            my_requests.append(request_row)
        return my_requests

    def _public_post(
        self, row: dict, categories: list[dict], locations: list[dict]
    ) -> dict:
        """R9: only the public fields of a post, never its hidden details."""
        blurred_photo_url = None
        if row.get("blurred_path"):
            blurred_photo_url = "/" + row["blurred_path"]
        return {
            "id": row["id"],
            "type": row["type"],
            "title": row["title"],
            "category": self._find_name(categories, row["category_id"]),
            "area": self._find_name(locations, row["location_id"]),
            "date": row["event_date"],
            "status": row["status"],
            "blurred_photo_url": blurred_photo_url,
        }

    def _find_name(self, rows: list[dict], row_id: int | None) -> str:
        for row in rows:
            if row["id"] == row_id:
                return row["name"]
        return ""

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

