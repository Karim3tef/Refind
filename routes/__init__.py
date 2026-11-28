# routes package — UI tier (Flask blueprints)
#
# Each route file adds its pages to one of these blueprints, for example in routes/auth.py:
#     from routes import auth_bp
#     @auth_bp.route("/login", methods=["GET", "POST"])

from flask import Blueprint, Flask

auth_bp = Blueprint("auth", __name__)
posts_bp = Blueprint("posts", __name__)
requests_bp = Blueprint("requests", __name__)
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def register_blueprints(app: Flask) -> None:
    """Load every route file and attach its blueprint to the app."""
    # Imported here, not at the top, so the route files can import the blueprints above.
    # Importing them runs their @..._bp.route lines before the blueprints are registered.
    from routes import auth, posts, requests, admin

    app.register_blueprint(auth_bp)
    app.register_blueprint(posts_bp)
    app.register_blueprint(requests_bp)
    app.register_blueprint(admin_bp)
