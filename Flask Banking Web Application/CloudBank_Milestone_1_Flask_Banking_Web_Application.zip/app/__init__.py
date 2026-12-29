import secrets
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

from .banking import format_money
from .config import Config
from .db import init_db


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = secrets.token_urlsafe(32)
        app.logger.warning(
            "FLASK_SECRET_KEY is not set; using a temporary development key. Set it before deployment."
        )

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    database_path = app.config["DATABASE"]
    if database_path != ":memory:" and not Path(database_path).is_absolute():
        app.config["DATABASE"] = str((Path(app.root_path).parent / database_path).resolve())
    init_db(app)
    app.jinja_env.filters["money"] = format_money

    @app.before_request
    def make_session_permanent():
        session.permanent = True

    @app.before_request
    def protect_post_requests_with_csrf():
        if request.method == "POST":
            expected = session.get("_csrf_token", "")
            received = request.form.get("_csrf_token", "")
            if not expected or not received or not secrets.compare_digest(expected, received):
                abort(400)

    @app.context_processor
    def inject_csrf_token():
        token = session.get("_csrf_token")
        if not token:
            token = secrets.token_urlsafe(32)
            session["_csrf_token"] = token
        return {"csrf_token": token}

    @app.context_processor
    def inject_signed_in_user():
        from .banking import get_user_by_id
        user = None
        if session.get("user_id"):
            user = get_user_by_id(session["user_id"])
            if user is None:
                session.clear()
        return {"current_user": user}

    @app.errorhandler(400)
    def bad_request(_error):
        return render_template(
            "error.html",
            message="This request could not be verified. Reload the page and try again.",
        ), 400

    @app.errorhandler(404)
    def page_not_found(_error):
        return render_template("error.html", message="The requested page was not found."), 404

    @app.after_request
    def set_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'",
        )
        return response

    from .routes import main
    app.register_blueprint(main)
    return app
