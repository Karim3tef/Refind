# PostService: create/update/delete, search, similar_posts, blurring, expire_old — rules R8–R11 — Owner: Backend 1

import os
import secrets
from io import BytesIO
from typing import Any

from PIL import Image, ImageFilter, ImageOps

from data import database
from logic.exceptions import ValidationError
from logic.models import FoundPost, LostPost, Post

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAR_FOLDER = "data/uploads"
BLURRED_FOLDER = "static/uploads"

MAX_OPEN_LOST_POSTS = 3
MAX_PHOTO_BYTES = 5 * 1024 * 1024
PHOTO_MESSAGE = "Upload a JPG or PNG photo under 5 MB"

# Shrinking first makes the blur just as strong on big photos as on small ones
BLURRED_SIZE = (400, 400)
BLUR_RADIUS = 14


class PostService:
    """Creates found and lost posts and protects their private details."""

    def __init__(self, db: Any = None, base_dir: str = PROJECT_DIR) -> None:
        # Tests pass their own database and folder, the app uses the real ones
        if db is None:
            db = database.Database()
        self.db = db
        self.base_dir = base_dir

    def create_post(
        self, user_id: int, type: str, form: dict, photo_file: Any = None
    ) -> tuple[Post, list[dict]]:
        """Save a new post and return it with its similar posts."""
        if type not in ("found", "lost"):
            raise ValidationError("Choose found or lost")

        post = self._build_post(self._read_form(user_id, type, form))
        if post.category == "":
            raise ValidationError("Choose a category")
        if post.area == "":
            raise ValidationError("Choose a location")
        post.validate()
        if type == "lost":
            self._check_lost_post_limit(user_id)

        photo_path = None
        blurred_path = None
        # Only found posts have a photo. Saved last, so a broken rule leaves no files behind
        if type == "found" and photo_file is not None and photo_file.filename:
            photo_path, blurred_path = self._save_photos(photo_file)

        post_id = self._save_post(post, photo_path, blurred_path)
        saved_post = self._build_post(self.db.get_post(post_id))
        return saved_post, self.similar_posts(post_id)

    def similar_posts(self, post_id: int) -> list[dict]:
        """Return the public data of up to 5 similar posts (R9)."""
        public_posts = []
        for row in self.db.similar_posts(post_id):
            public_posts.append(self._build_post(row).to_public_dict())
        return public_posts

    def _check_lost_post_limit(self, user_id: int) -> None:
        # R11: max 3 open lost posts
        if self.db.count_open_lost_posts(user_id) >= MAX_OPEN_LOST_POSTS:
            raise ValidationError("You already have 3 open lost posts")

    def _save_post(
        self, post: Post, photo_path: str | None, blurred_path: str | None
    ) -> int:
        owner_data = post.to_owner_dict()
        return self.db.create_post(
            user_id=post.user_id,
            type=post.type,
            category_id=post.category_id,
            location_id=post.location_id,
            title=post.title,
            public_note=owner_data.get("public_note"),
            photo_path=photo_path,
            blurred_path=blurred_path,
            hidden_details=owner_data["hidden_details"],
            event_date=post.event_date,
        )

    def _read_form(self, user_id: int, type: str, form: dict) -> dict:
        return {
            "user_id": user_id,
            "type": type,
            "category_id": self._to_id(form.get("category_id")),
            "location_id": self._to_id(form.get("location_id")),
            "title": form.get("title", "").strip(),
            "public_note": form.get("public_note", "").strip(),
            "hidden_details": form.get("hidden_details", "").strip(),
            "event_date": form.get("event_date", "").strip(),
        }

    def _to_id(self, value: str | None) -> int | None:
        # Forms send ids as text. A bad id becomes None, so no name will match it
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    def _build_post(self, row: dict) -> Post:
        shared_fields = {
            "user_id": row["user_id"],
            "category_id": row["category_id"],
            "location_id": row["location_id"],
            "title": row["title"],
            "hidden_details": row["hidden_details"],
            "event_date": row["event_date"],
            "category": self._find_name(self.db.list_categories(), row["category_id"]),
            "area": self._find_name(self.db.list_locations(), row["location_id"]),
            # A new post has no id, status or created_at until the database saves it
            "status": row.get("status", "open"),
            "created_at": row.get("created_at"),
            "post_id": row.get("id"),
        }
        if row["type"] == "found":
            return FoundPost(
                photo_path=row.get("photo_path"),
                blurred_path=row.get("blurred_path"),
                **shared_fields,
            )
        return LostPost(public_note=row.get("public_note") or "", **shared_fields)

    def _find_name(self, rows: list[dict], row_id: int | None) -> str:
        for row in rows:
            if row["id"] == row_id:
                return row["name"]
        return ""

    def _save_photos(self, photo_file: Any) -> tuple[str, str]:
        # One byte past the limit is enough to know the photo is too big
        photo_bytes = photo_file.read(MAX_PHOTO_BYTES + 1)
        if len(photo_bytes) >= MAX_PHOTO_BYTES:
            raise ValidationError(PHOTO_MESSAGE)

        # Blur before saving anything, so a broken photo leaves no files behind
        blurred_photo, extension = self._blur_photo(photo_bytes)

        # Two different names, so the public name doesn't reveal the private one
        photo_path = f"{CLEAR_FOLDER}/{secrets.token_hex(16)}{extension}"
        blurred_path = f"{BLURRED_FOLDER}/{secrets.token_hex(16)}.jpg"

        with open(os.path.join(self.base_dir, photo_path), "wb") as clear_file:
            clear_file.write(photo_bytes)
        blurred_photo.save(os.path.join(self.base_dir, blurred_path), "JPEG")
        return photo_path, blurred_path

    def _blur_photo(self, photo_bytes: bytes) -> tuple[Image.Image, str]:
        try:
            # Check the real content, because a file name can lie about its type
            photo = Image.open(BytesIO(photo_bytes), formats=["JPEG", "PNG"])
            extension = ".png" if photo.format == "PNG" else ".jpg"
            # Phones save the rotation as metadata, and the blurred copy won't keep it
            blurred_photo = ImageOps.exif_transpose(photo).convert("RGB")
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
            raise ValidationError(PHOTO_MESSAGE)

        blurred_photo.thumbnail(BLURRED_SIZE)
        blurred_photo = blurred_photo.filter(ImageFilter.GaussianBlur(BLUR_RADIUS))
        # R9: Pillow would copy the photo's comment into the public file
        blurred_photo.info.clear()
        return blurred_photo, extension
