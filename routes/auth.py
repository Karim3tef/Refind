# /login, /register, /logout — Owner: Backend 1
#
# The before_app_request functions run before every page, in the order written here,
# so a new page is protected without adding any code to it.

import secrets

from flask import flash, g, redirect, render_template, request, session, url_for
from werkzeug.wrappers import Response

from logic.auth_service import AuthService
from logic.exceptions import ValidationError
from routes import auth_bp

# "static" is the CSS, the JS and the blurred photos
PUBLIC_ENDPOINTS = ("auth.login", "auth.register", "static")

# Which register field each message is shown under
ERROR_FIELDS = {
    "Enter your full name": "full_name",
    "Enter your student ID": "student_id",
    "Student ID already registered": "student_id",
    "Use your university email": "email",
    "Email already registered": "email",
    "Phone number must be 11 digits": "phone",
    "Password must be at least 8 characters": "password",
    "Passwords do not match": "confirm_password",
}


@auth_bp.before_app_request
def load_current_user() -> None:
    """Load the logged-in user, so every page knows who is asking."""
    g.current_user = None
    if request.endpoint == "static" or "user_id" not in session:
        return
    # Loaded on every request, so a banned user is logged out right away
    g.current_user = AuthService().get_current_user(session["user_id"])
    if g.current_user is None:
        session.clear()


@auth_bp.before_app_request
def check_csrf_token() -> Response | None:
    """Reject a POST form that didn't come from our own pages."""
    if request.method != "POST":
        return None
    session_token = session.get("csrf_token", "")
    form_token = request.form.get("csrf_token", "")
    # compare_digest() only takes non-English text as bytes
    if session_token and secrets.compare_digest(
        session_token.encode(), form_token.encode()
    ):
        return None
    flash("This form has expired. Please try again", "error")
    return redirect(url_for("auth.login"))


@auth_bp.before_app_request
def check_login() -> Response | None:
    """Send visitors to the login page, except on the public pages."""
    if g.current_user is not None or request.endpoint in PUBLIC_ENDPOINTS:
        return None
    flash("Please log in first", "error")
    return redirect(url_for("auth.login"))


@auth_bp.before_app_request
def check_admin() -> Response | None:
    """Keep students out of every admin page."""
    if request.blueprint != "admin" or g.current_user.is_admin():
        return None
    flash("Only admins can open this page", "error")
    return redirect(url_for("home"))


def get_csrf_token() -> str:
    """Return this session's CSRF token, and create it the first time."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


@auth_bp.app_context_processor
def add_template_data() -> dict:
    """Give every template current_user and csrf_token()."""
    return {"current_user": g.get("current_user"), "csrf_token": get_csrf_token}


def start_session(user_id: int) -> None:
    """Log the user in with a clean session."""
    # Nothing saved before the login, like the old CSRF token, should still work after it
    session.clear()
    session["user_id"] = user_id


@auth_bp.route("/login", methods=["GET", "POST"])
def login() -> str | Response:
    """Show the login form, or log the user in."""
    if g.current_user is not None:
        return redirect(url_for("home"))
    if request.method == "GET":
        return render_template("auth/login.html", form={})

    try:
        user = AuthService().login(
            request.form.get("email", ""), request.form.get("password", "")
        )
        start_session(user.id)
        flash("Welcome back", "info")
        return redirect(url_for("home"))
    except ValidationError as e:
        flash(str(e), "error")
        # Not a redirect, so the user keeps what they typed
        return render_template("auth/login.html", form=request.form)


@auth_bp.route("/register", methods=["GET", "POST"])
def register() -> str | Response:
    """Show the register form, or create the account and log the user in."""
    if g.current_user is not None:
        return redirect(url_for("home"))
    if request.method == "GET":
        return render_template("auth/register.html", form={}, errors={})

    try:
        password = request.form.get("password", "")
        # Only catches typos in the form: the second password is never saved
        if password != request.form.get("confirm_password", ""):
            raise ValidationError("Passwords do not match")
        user = AuthService().register(
            request.form.get("full_name", ""),
            request.form.get("email", ""),
            request.form.get("student_id", ""),
            request.form.get("phone", ""),
            password,
        )
        start_session(user.id)
        flash("Your account is ready", "info")
        return redirect(url_for("home"))
    except ValidationError as e:
        message = str(e)
        flash(message, "error")
        errors = {}
        if message in ERROR_FIELDS:
            errors[ERROR_FIELDS[message]] = message
        return render_template("auth/register.html", form=request.form, errors=errors)


@auth_bp.route("/logout", methods=["POST"])
def logout() -> Response:
    """Log the user out. POST only, so a link on another site can't do it."""
    session.clear()
    flash("You are logged out", "info")
    return redirect(url_for("auth.login"))
