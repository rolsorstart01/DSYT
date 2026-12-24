import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Never run with debug=True on a public server: the debugger can run code.
    debug = os.environ.get("FLASK_DEBUG", "0").lower() in {"1", "true", "yes"}
    app.run(debug=debug)
