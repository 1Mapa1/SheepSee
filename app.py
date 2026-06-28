import time
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

import database
from detector import detect_sheep, load_model, save_result_image

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "static" / "results"
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "jfif", "png", "webp"}
MAX_FILE_SIZE = 10 * 1024 * 1024

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

database.init_db()


def get_file_extension(filename):
    if not filename or "." not in filename:
        return None
    return filename.rsplit(".", 1)[1].lower()


def allowed_file(filename):
    ext = get_file_extension(filename)
    return ext is not None and ext in ALLOWED_EXTENSIONS


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify(
        {
            "success": False,
            "error": "Файл слишком большой. Максимальный размер — 10 МБ.",
        }
    ), 413


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/history")
def api_history():
    return jsonify({"success": True, "history": database.get_recent_history(20)})


@app.route("/api/count", methods=["POST"])
def api_count():
    if "photo" not in request.files:
        return jsonify(
            {"success": False, "error": "Файл не выбран. Выберите фотографию пастбища."}
        ), 400

    file = request.files["photo"]

    if not file or file.filename == "":
        return jsonify(
            {"success": False, "error": "Файл не выбран. Выберите фотографию пастбища."}
        ), 400

    original_filename = file.filename
    secure_filename(original_filename)

    if not allowed_file(original_filename):
        return jsonify(
            {
                "success": False,
                "error": "Неподдерживаемый формат. Разрешены только JPG, JPEG, JFIF, PNG и WebP.",
            }
        ), 400

    file_bytes = file.read()
    if len(file_bytes) == 0:
        return jsonify(
            {"success": False, "error": "Не удалось прочитать файл. Файл пустой или повреждён."}
        ), 400

    if len(file_bytes) > MAX_FILE_SIZE:
        return jsonify(
            {
                "success": False,
                "error": "Файл слишком большой. Максимальный размер — 10 МБ.",
            }
        ), 400

    start_time = time.perf_counter()

    try:
        nparr = np.frombuffer(file_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if image is None:
            return jsonify(
                {
                    "success": False,
                    "error": "Не удалось открыть изображение. Файл повреждён или не является картинкой.",
                }
            ), 400

        model = load_model()
        count, annotated = detect_sheep(image, model)
    except Exception:
        return jsonify(
            {
                "success": False,
                "error": "Ошибка при обработке изображения моделью. Попробуйте другое фото.",
            }
        ), 500

    try:
        result_filename = save_result_image(annotated, RESULTS_DIR)
    except OSError:
        return jsonify(
            {
                "success": False,
                "error": "Не удалось сохранить результат обработки. Проверьте права доступа к папке results.",
            }
        ), 500

    processing_time = round(time.perf_counter() - start_time, 3)

    try:
        database.add_record(
            original_filename=original_filename,
            result_filename=result_filename,
            sheep_count=count,
            processing_time_seconds=processing_time,
        )
    except Exception:
        return jsonify(
            {
                "success": False,
                "error": "Результат обработан, но не удалось сохранить запись в историю.",
            }
        ), 500

    return jsonify(
        {
            "success": True,
            "count": count,
            "result_url": f"/static/results/{result_filename}",
            "original_filename": original_filename,
            "processing_time_seconds": processing_time,
        }
    )


if __name__ == "__main__":
    print("Загрузка модели...")
    load_model()
    print("Сервер запущен: http://127.0.0.1:5000")
    app.run(debug=True, host="127.0.0.1", port=5000)
