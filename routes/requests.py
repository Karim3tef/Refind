# /posts/<id>/request, /my/posts/<id>/requests, /my/requests, /handovers/<id>/confirm — Owner: Backend 2

from flask import flash, g, redirect, request
from werkzeug.wrappers import Response

from logic.exceptions import ValidationError
from logic.request_service import RequestService
from routes import requests_bp

@requests_bp.route("/posts/<int:post_id>/request", methods=["POST"])
def send_request(post_id: int) -> Response:
    """Send a request on a post, then go to My requests."""
    try:
        RequestService().send_request(
            post_id,
            g.current_user.id,
            request.form.get("details", ""),
            request.files.get("photo"),
        )
        flash("Request sent", "info")
        # Plain paths, because the My requests and Post detail routes are other tasks
        return redirect("/my/requests")
    except ValidationError as e:
        flash(str(e), "error")
        return redirect(f"/posts/{post_id}")
