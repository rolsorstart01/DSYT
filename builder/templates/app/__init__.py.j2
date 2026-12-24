from __future__ import annotations

import hmac
import json
import os
import secrets
import time
from pathlib import Path

from flask import Flask, abort, request, session
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth"


def _env_flag(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    return default if value is None else value.strip().lower() in {"1", "true", "yes", "on"}


def create_app() -> Flask:
    app = Flask(__name__)
    root = Path(__file__).resolve().parents[1]
    config_path = root / "app_config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))

    # SECRET_KEY signs the login session. It must come from the environment in
    # production; without it a random key is used and everyone is signed out on restart.
    secret_key = os.environ.get("SECRET_KEY", "")
    if not secret_key or secret_key == "change-me":
        secret_key = secrets.token_hex(32)
        print("[dsyt] SECRET_KEY is not set. Using a random key for this run only.")
    app.config["SECRET_KEY"] = secret_key
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///dsyt.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["APP_CONFIG"] = config
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # forms only, no uploads

    # Session cookies: not readable by scripts, not sent cross-site, HTTPS-only in production.
    secure_cookies = _env_flag("SESSION_COOKIE_SECURE", not _env_flag("FLASK_DEBUG", False))
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=secure_cookies,
        REMEMBER_COOKIE_HTTPONLY=True,
        REMEMBER_COOKIE_SAMESITE="Lax",
        REMEMBER_COOKIE_SECURE=secure_cookies,
    )

    db.init_app(app)
    login_manager.init_app(app)

    from .models import User
    from .routes import register_routes
    from .seed import seed_market

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(User, int(user_id))

    # ---- CSRF protection: every POST form carries a per-session token ----
    def csrf_token() -> str:
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_urlsafe(32)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            expected = session.get("_csrf", "")
            if not expected or not hmac.compare_digest(sent, expected):
                abort(400, "Form expired. Go back, refresh the page and try again.")

    # ---- Simple per-IP rate limit on sign-in and registration ----
    attempts: dict[str, list[float]] = {}

    @app.before_request
    def limit_auth():
        if request.method == "POST" and request.path == "/auth":
            now = time.time()
            ip = request.remote_addr or "unknown"
            recent = [t for t in attempts.get(ip, []) if now - t < 15 * 60]
            if len(recent) >= 10:
                abort(429, "Too many attempts. Try again in 15 minutes.")
            recent.append(now)
            attempts[ip] = recent

    # ---- Security headers ----
    csp = "; ".join([
        "default-src 'self'",
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net",
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net",
        "img-src 'self' data:",
        "font-src 'self' https://cdn.jsdelivr.net",
        "connect-src 'self'",
        "frame-ancestors 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "object-src 'none'",
    ])

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("Content-Security-Policy", csp)
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if request.is_secure or request.headers.get("X-Forwarded-Proto") == "https":
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        return response

    with app.app_context():
        db.create_all()
        seed_market(config)

    register_routes(app)
    return app
