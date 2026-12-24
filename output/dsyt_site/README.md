# DSYT Market Simulator

Auto-generated full-stack trading website for **The Doon School**.

## Features
- Market dashboard with live prices and charts
- Stock listings by sector
- User registration/login with trading accounts
- Buy/sell execution and portfolio tracking
- Leaderboard ranked by net worth
- Admin panel to publish news events that impact sectors
- Config-driven branding, layout, and market rules

## Quick Start
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open `http://localhost:5000`.

## Configuration
Edit `app_config.json` to modify:
- colors and branding
- starting cash and fees
- volatility and market cadence
- sectors and base prices

## Admin account
- username: `admin`
- password: set `ADMIN_PASSWORD` in `.env` before the first start (12+ characters).
  If it is not set, a random password is generated and printed once in the server log.

## Security before going live
- Copy `.env.example` to `.env` and set `SECRET_KEY` and `ADMIN_PASSWORD`.
- Keep `FLASK_DEBUG=0` and serve over HTTPS (session cookies are HTTPS-only by default).
- Run behind a production server such as gunicorn, not `python run.py`.
