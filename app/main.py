from flask import Flask, jsonify

app = Flask(__name__)


@app.get("/health")
def health():
    return jsonify(status="ok", layanan="portal-nusantara", versi="1.1.0")


@app.get("/info")
def info():
    komponen = ["aplikasi", "gunicorn"]
    return jsonify(terakhir=komponen[2])


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)
