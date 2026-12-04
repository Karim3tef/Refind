# /posts/<id>/request, /my/posts/<id>/requests, /my/requests, /handovers/<id>/confirm — Owner: Backend 2

from flask import flash, g, redirect, render_template, request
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


@requests_bp.route("/my/posts/<int:post_id>/requests")
def review_page(post_id: int) -> str | Response:
    """Show the requests on one of my posts."""
    try:
        post, requests = RequestService().requests_for_review(post_id, g.current_user.id)
        return render_template("requests/review.html", post=post, requests=requests)
    except ValidationError as e:
        flash(str(e), "error")
        return redirect("/my/posts")


@requests_bp.route("/my/posts/<int:post_id>/requests", methods=["POST"])
def review_request(post_id: int) -> Response:
    """Approve or reject one request, then come back to the list."""
    try:
        request_id = request.form.get("request_id", type=int)
        if request_id is None:
            raise ValidationError("This request does not exist")
        approve = request.form.get("decision") == "approve"
        RequestService().review_request(
            request_id,
            g.current_user.id,
            approve,
            request.form.get("note", ""),
            request.form.get("place", ""),
            request.form.get("meet_time", ""),
        )
        if approve:
            flash("Request approved", "info")
        else:
            flash("Request rejected", "info")
    except ValidationError as e:
        flash(str(e), "error")
    return redirect(f"/my/posts/{post_id}/requests")
