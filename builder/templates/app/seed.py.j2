from __future__ import annotations

import os
import secrets

from werkzeug.security import generate_password_hash

from . import db
from .models import PriceHistory, Stock, User


def seed_market(config: dict) -> None:
    if Stock.query.count() == 0:
        for sector in config["sectors"]:
            stock = Stock(
                symbol=sector["symbol"],
                name=f"{sector['name']} Index",
                sector=sector["name"],
                current_price=sector["base_price"],
            )
            db.session.add(stock)
            db.session.flush()
            db.session.add(PriceHistory(stock_id=stock.id, price=stock.current_price))

    admin_name = config["admin"]["username"]
    if not User.query.filter_by(username=admin_name).first():
        # The admin password comes from the ADMIN_PASSWORD environment variable.
        # If it is not set, a random one is generated and printed once.
        password = os.environ.get("ADMIN_PASSWORD") or config["admin"].get("password") or ""
        if len(password) < 12:
            password = secrets.token_urlsafe(16)
            print(f"[dsyt] Created admin '{admin_name}' with a random password: {password}")
            print("[dsyt] Set ADMIN_PASSWORD before first start to choose your own.")
        db.session.add(
            User(
                username=admin_name,
                password_hash=generate_password_hash(password),
                cash=config["starting_cash"],
            )
        )

    db.session.commit()
