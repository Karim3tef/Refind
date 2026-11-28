# app.py — UI tier. Creates the Flask app, registers routes, reads SECRET_KEY from env. Owner: Backend 1
#
# Run with:  flask --app app run

import os

from flask import Flask, render_template

from routes import register_blueprints

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_env_file(path: str) -> None:
    """Copy the KEY=value lines of a .env file into os.environ."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as env_file:
        for line in env_file:
            line = line.strip()
            if line == "" or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            # setdefault: a variable already set in the terminal wins over .env
            os.environ.setdefault(key.strip(), value.strip())


def create_app() -> Flask:
    """Build the Flask app with its settings and all the route blueprints."""
    load_env_file(os.path.join(BASE_DIR, ".env"))

    secret_key = os.environ.get("SECRET_KEY")
    # No default on purpose: a hard-coded key would let anyone forge session cookies
    if not secret_key:
        raise RuntimeError("SECRET_KEY is missing. Copy .env.example to .env and set it.")

    app = Flask(__name__)
    # flash() and the login session both need the secret key to sign the cookie
    app.config["SECRET_KEY"] = secret_key

    register_blueprints(app)

    @app.route("/")
    def home() -> str:
        """Home page. Shows the base layout until the Browse page is ready."""
        return render_template("base.html")

    return app


app = create_app()
