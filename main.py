import logging
import os

from src.server import app

if __name__ == "__main__":
    host = "0.0.0.0"
    port = int(os.environ.get("PORT", "8000"))
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    print(f"\nRunning Battlesnake at http://{host}:{port}")
    app.run(host=host, port=port)
