from flask import Flask, request, jsonify
from flask_cors import CORS
from pathlib import Path
import hashlib
import secrets
import json
from functools import wraps
import os
from dotenv import load_dotenv
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from irrigation import irrigation_advice

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}}, allow_headers=["Content-Type", "Authorization"])

BASE_DIR = Path(__file__).resolve().parent
USERS_FILE = BASE_DIR / "users.json"

SECRET_KEY = os.getenv("SECRET_KEY", "agri-nova-dev-secret-change-me")
TOKEN_MAX_AGE = int(os.getenv("AUTH_TOKEN_MAX_AGE", "604800"))
token_serializer = URLSafeTimedSerializer(SECRET_KEY, salt="agri-nova-auth")


def load_users():
    if not USERS_FILE.exists():
        USERS_FILE.write_text("{}", encoding="utf-8")
    try:
        return json.loads(USERS_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        USERS_FILE.write_text("{}", encoding="utf-8")
        return {}


def save_users(users):
    USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def create_auth_token(username):
    return token_serializer.dumps({"username": username})


def read_auth_token(token):
    try:
        payload = token_serializer.loads(token, max_age=TOKEN_MAX_AGE)
        return payload.get("username")
    except (BadSignature, SignatureExpired):
        return None


def require_auth(route):
    @wraps(route)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid token"}), 401

        token = auth_header.split(" ", 1)[1].strip()
        username = read_auth_token(token)
        if not username:
            return jsonify({"error": "Unauthorized"}), 401

        request.username = username
        return route(*args, **kwargs)

    return wrapper


@app.route("/", methods=["GET"])
def home():

    return jsonify({"message": "Agri Nova backend is running", "auth": ["/auth/register", "/auth/login"]})


@app.route("/auth/register", methods=["POST"])
def register():
    payload = request.get_json(silent=True) or {}
    username = (payload.get("username") or "").strip().lower()
    password = payload.get("password") or ""

    if len(username) < 3:
        return jsonify({"error": "Username must be at least 3 characters"}), 400

    if len(password) < 4:
        return jsonify({"error": "Password must be at least 4 characters"}), 400

    users = load_users()
    if username in users:
        return jsonify({"error": "User already exists"}), 409

    users[username] = hash_password(password)
    save_users(users)
    return jsonify({"message": "User registered successfully"})


@app.route("/auth/login", methods=["POST"])
def login():
    payload = request.get_json(silent=True) or {}
    username = (payload.get("username") or "").strip().lower()
    password = payload.get("password") or ""

    users = load_users()
    if users.get(username) != hash_password(password):
        return jsonify({"error": "Invalid username or password"}), 401

    token = create_auth_token(username)
    return jsonify({"token": token, "username": username})

@app.route("/disease",methods=["POST"])
@require_auth
def disease():
    from predict_disease import predict
    if "image" not in request.files:
        return jsonify({"error": "Image file is required"}), 400

    image = request.files["image"]

    path = BASE_DIR / f"temp_{secrets.token_hex(8)}.jpg"
    image.save(path)
    try:
        result = predict(str(path))
        disease_label = (result.get("disease") or "unknown").lower()
        return jsonify({
            "disease": disease_label,
            "confidence": result.get("confidence", 0.0),
            "top_predictions": result.get("top_predictions", []),
            "advice": result.get("advice", "No advice available."),
        })
    except Exception as e:
        return jsonify({"error": f"Prediction failed: {str(e)}"}), 500
    finally:
        if path.exists():
            os.remove(path)


@app.route("/irrigation",methods=["GET"])
@require_auth
def irrigation():

    city = request.args.get("city")
    if not city:
        return jsonify({"error": "city is required"}), 400

    advice = irrigation_advice(city)

    return jsonify({"advice":advice})


@app.route("/market",methods=["GET"])
@require_auth
def market():

    from market_prediction import predict_price

    month = request.args.get("month")
    if month is None:
        return jsonify({"error": "month is required"}), 400

    try:
        month = int(month)
    except ValueError:
        return jsonify({"error": "month must be a number from 1 to 12"}), 400

    if month < 1 or month > 12:
        return jsonify({"error": "month must be in range 1..12"}), 400

    price = predict_price(month)

    return jsonify({"predicted_price":price})


if __name__ == "__main__":
    app.run(debug=True)
    