import uuid
from pathlib import Path

import cv2
from ultralytics import YOLO

SHEEP_CLASS_ID = 18
CONFIDENCE_THRESHOLD = 0.25
MODEL_NAME = "yolov8n.pt"
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / MODEL_NAME

_model = None


def load_model():
    global _model
    if _model is None:
        _model = YOLO(str(MODEL_PATH))
    return _model


def detect_sheep(image_bgr, model=None):
    if model is None:
        model = load_model()

    results = model.predict(
        image_bgr,
        conf=CONFIDENCE_THRESHOLD,
        classes=[SHEEP_CLASS_ID],
        verbose=False,
    )

    annotated = image_bgr.copy()
    count = 0

    if results and len(results) > 0:
        boxes = results[0].boxes
        if boxes is not None and len(boxes) > 0:
            count = len(boxes)
            for box in boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                conf = float(box.conf[0])
                cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 200, 0), 2)
                label = f"овца {conf:.2f}"
                (tw, th), baseline = cv2.getTextSize(
                    label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
                )
                cv2.rectangle(
                    annotated,
                    (x1, y1 - th - baseline - 4),
                    (x1 + tw, y1),
                    (0, 200, 0),
                    -1,
                )
                cv2.putText(
                    annotated,
                    label,
                    (x1, y1 - baseline - 2),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )

    return count, annotated


def save_result_image(image_bgr, results_dir):
    results_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.jpg"
    filepath = results_dir / filename
    if not cv2.imwrite(str(filepath), image_bgr):
        raise OSError(f"Не удалось сохранить изображение: {filepath}")
    return filename
