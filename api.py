from flask import Flask, request, jsonify, send_from_directory
from pymongo import MongoClient
from pymongo.errors import ConnectionError
from dotenv import load_dotenv
import os
import time
from datetime import datetime, timezone

# Завантаження змінних середовища
load_dotenv()
app = Flask(__name__)

# Налаштування MongoDB
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("DB_NAME", "macro_db")
CLIENT = MongoClient(MONGO_URI)
DB = CLIENT[DB_NAME]
VERSIONS_COLLECTION = DB["versions"]

# Налаштування папки для оновлень
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Ендпоїнт для перевірки останньої версії
@app.route("/api/check_version", methods=["GET"])
def check_version():
    latest = VERSIONS_COLLECTION.find_one(sort=[("version", -1)])
    if latest:
        return jsonify({
            "latest_version": latest["version"],
            "download_url": f"http://your-server-ip:5000/api/download/{latest['filename']}",
            "release_date": latest.get("upload_date", datetime.now(timezone.utc).isoformat())
        })
    return jsonify({"error": "Версії не знайдено"}), 404

# Ендпоїнт для завантаження оновлення
@app.route("/api/download/<filename>", methods=["GET"])
def download_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=True)

# Ендпоїнт для завантаження нового оновлення
@app.route("/api/upload_update", methods=["POST"])
def upload_update():
    if "file" not in request.files:
        return jsonify({"error": "Файл не знайдено"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Назва файлу порожня"}), 400

    if file and file.filename.endswith((".zip", ".exe")):
        filename = f"update_{int(time.time())}{os.path.splitext(file.filename)[1]}"
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(file_path)

        version = request.form.get("version", f"v{int(time.time())}")  # Версія за замовчуванням
        VERSIONS_COLLECTION.insert_one({
            "filename": filename,
            "version": version,
            "upload_date": datetime.now(timezone.utc).isoformat()
        })

        return jsonify({"message": "Оновлення завантажено", "filename": filename, "version": version, "status": "success"})
    return jsonify({"error": "Недопустимий формат файлу"}), 400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)