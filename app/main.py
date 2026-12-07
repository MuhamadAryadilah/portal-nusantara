import os

from flask import Flask, jsonify

app = Flask(__name__)


@app.get("/health")
def health():
    versi = os.environ.get("APP_VERSION", "dev")
    return jsonify(status="ok", layanan="portal-nusantara", versi=versi)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)
