from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime, timezone

from flask import Response, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from . import db
from .market_engine import add_news
from .models import Holding, PriceHistory, Stock, Trade, User

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
MAX_QTY = 1_000_000


def _portfolio_value(user_id: int) -> float:
    holdings = Holding.query.filter_by(user_id=user_id).all()
    total = 0.0
    for h in holdings:
        stock = db.session.get(Stock, h.stock_id)
        total += h.quantity * stock.current_price
    return total


def _int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _float(value, default=None):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def register_routes(app):
    def is_admin() -> bool:
        return current_user.is_authenticated and current_user.username == app.config["APP_CONFIG"]["admin"]["username"]

    @app.context_processor
    def inject_is_admin():
        return {"is_admin": is_admin()}

    @app.route("/")
    def index():
        return render_template("index.html", config=app.config["APP_CONFIG"])

    @app.route("/auth", methods=["GET", "POST"])
    def auth():
        config = app.config["APP_CONFIG"]
        if request.method == "POST":
            action = request.form.get("action", "")
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if action == "register":
                if not USERNAME_RE.match(username):
                    flash("Username must be 3-30 letters, numbers, dots, dashes or underscores")
                elif not 8 <= len(password) <= 200:
                    flash("Password must be at least 8 characters")
                elif username.lower() == config["admin"]["username"].lower() or User.query.filter(
                    db.func.lower(User.username) == username.lower()
                ).first():
                    flash("Username already exists")
                else:
                    user = User(username=username, password_hash=generate_password_hash(password), cash=config["starting_cash"])
                    db.session.add(user)
                    db.session.commit()
                    login_user(user)
                    return redirect(url_for("market"))
            else:
                user = User.query.filter_by(username=username).first()
                if user and len(password) <= 200 and check_password_hash(user.password_hash, password):
                    login_user(user)
                    return redirect(url_for("market"))
                flash("Invalid credentials")
        return render_template("auth.html", config=config)

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        logout_user()
        return redirect(url_for("index"))

    @app.route("/market", methods=["GET", "POST"])
    @login_required
    def market():
        config = app.config["APP_CONFIG"]
        if request.method == "POST":
            stock = db.session.get(Stock, _int(request.form.get("stock_id"), -1))
            qty = _int(request.form.get("quantity"), 0)
            side = request.form.get("side")
            if stock is None or side not in {"BUY", "SELL"} or not 1 <= qty <= MAX_QTY:
                flash("Choose a stock and a whole-number quantity between 1 and 1,000,000")
                return redirect(url_for("market"))
            fee = config["rules"]["broker_fee_percent"] / 100
            cost = qty * stock.current_price * (1 + fee)
            if side == "BUY" and current_user.cash >= cost:
                current_user.cash -= cost
                holding = Holding.query.filter_by(user_id=current_user.id, stock_id=stock.id).first()
                if not holding:
                    holding = Holding(user_id=current_user.id, stock_id=stock.id, quantity=0)
                    db.session.add(holding)
                holding.quantity += qty
                db.session.add(Trade(user_id=current_user.id, stock_id=stock.id, side="BUY", quantity=qty, price=stock.current_price))
                db.session.commit()
            elif side == "SELL":
                holding = Holding.query.filter_by(user_id=current_user.id, stock_id=stock.id).first()
                if holding and holding.quantity >= qty:
                    holding.quantity -= qty
                    current_user.cash += qty * stock.current_price * (1 - fee)
                    db.session.add(Trade(user_id=current_user.id, stock_id=stock.id, side="SELL", quantity=qty, price=stock.current_price))
                    db.session.commit()
        stocks = Stock.query.order_by(Stock.symbol).all()
        chart_data = defaultdict(list)
        for stock in stocks:
            points = PriceHistory.query.filter_by(stock_id=stock.id).order_by(PriceHistory.created_at.desc()).limit(20).all()
            chart_data[stock.symbol] = [p.price for p in reversed(points)]
        return render_template("market.html", config=config, stocks=stocks, chart_data=dict(chart_data))

    @app.route("/portfolio")
    @login_required
    def portfolio():
        holdings = Holding.query.filter_by(user_id=current_user.id).all()
        rows = []
        for h in holdings:
            stock = db.session.get(Stock, h.stock_id)
            rows.append({"symbol": stock.symbol, "qty": h.quantity, "price": stock.current_price, "value": h.quantity * stock.current_price})
        total_value = sum(r["value"] for r in rows)
        net_worth = current_user.cash + total_value
        return render_template("portfolio.html", rows=rows, net_worth=net_worth, cash=current_user.cash)

    @app.route("/leaderboard")
    @login_required
    def leaderboard():
        users = User.query.all()
        board = []
        for user in users:
            board.append({"username": user.username, "net_worth": round(user.cash + _portfolio_value(user.id), 2)})
        board.sort(key=lambda x: x["net_worth"], reverse=True)
        return render_template("leaderboard.html", board=board)

    @app.route("/admin", methods=["GET", "POST"])
    @login_required
    def admin():
        config = app.config["APP_CONFIG"]
        if not is_admin():
            flash("Admin only")
            return redirect(url_for("market"))
        if request.method == "POST":
            title = request.form.get("title", "").strip()[:255]
            sector = request.form.get("sector", "")
            impact = _float(request.form.get("impact"))
            sectors = {s["name"] for s in config["sectors"]}
            if not title or sector not in sectors or impact is None or not -0.9 <= impact <= 1.0:
                flash("Enter a headline, pick a sector and use an impact between -0.9 and 1.0")
                return redirect(url_for("admin"))
            add_news(title, sector, impact, config["volatility"])
            flash("News applied and prices updated")
        return render_template("admin.html", config=config)

    # ---- Your account: data export and permanent deletion ----
    @app.route("/account")
    @login_required
    def account():
        return render_template("account.html", config=app.config["APP_CONFIG"])

    @app.route("/account/export")
    @login_required
    def account_export():
        holdings = Holding.query.filter_by(user_id=current_user.id).all()
        trades = Trade.query.filter_by(user_id=current_user.id).order_by(Trade.created_at).all()
        symbols = {s.id: s.symbol for s in Stock.query.all()}
        data = {
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "user": {"id": current_user.id, "username": current_user.username, "cash": current_user.cash},
            "holdings": [{"symbol": symbols.get(h.stock_id), "quantity": h.quantity} for h in holdings],
            "trades": [
                {
                    "symbol": symbols.get(t.stock_id),
                    "side": t.side,
                    "quantity": t.quantity,
                    "price": t.price,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                }
                for t in trades
            ],
        }
        return Response(
            json.dumps(data, indent=2),
            mimetype="application/json",
            headers={"Content-Disposition": "attachment; filename=dsyt-export.json", "Cache-Control": "no-store"},
        )

    @app.route("/account/delete", methods=["POST"])
    @login_required
    def account_delete():
        if is_admin():
            flash("The admin account can't be deleted here.")
            return redirect(url_for("account"))
        if not check_password_hash(current_user.password_hash, request.form.get("password", "")[:200]):
            flash("Wrong password. Your account was not deleted.")
            return redirect(url_for("account"))
        user_id = current_user.id
        logout_user()
        Trade.query.filter_by(user_id=user_id).delete()
        Holding.query.filter_by(user_id=user_id).delete()
        User.query.filter_by(id=user_id).delete()
        db.session.commit()
        flash("Your account and all its data have been permanently deleted.")
        return redirect(url_for("index"))

    # ---- Legal pages ----
    @app.route("/privacy")
    def privacy():
        return render_template("privacy.html", config=app.config["APP_CONFIG"])

    @app.route("/terms")
    def terms():
        return render_template("terms.html", config=app.config["APP_CONFIG"])
