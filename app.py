
import base64
import cv2
import numpy as np

from flask import Flask, render_template, request, jsonify
from ultralytics import YOLO


# ==========================================
# KONFIGURASI
# ==========================================

app = Flask(__name__)

MODEL_PATH = "best.pt"
IMGSZ = 640
CONFIDENCE = 0.25

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

# Memuat model YOLOv8
model = YOLO(MODEL_PATH)

CLASS_NAMES = model.names


# ==========================================
# HALAMAN UTAMA
# ==========================================

@app.route("/")
def index():
    return render_template("index.html")


# ==========================================
# API DETEKSI YOLOV8
# ==========================================

@app.route("/detect", methods=["POST"])
def detect():

    try:
        data = request.get_json(silent=True)

        if not data or "image" not in data:
            return jsonify({
                "success": False,
                "message": "Gambar tidak ditemukan."
            }), 400

        image_data = data["image"]

        # Menghapus prefix data URL
        if "," in image_data:
            image_data = image_data.split(",", 1)[1]

        # Decode Base64
        image_bytes = base64.b64decode(image_data)

        image_array = np.frombuffer(
            image_bytes,
            dtype=np.uint8
        )

        frame = cv2.imdecode(
            image_array,
            cv2.IMREAD_COLOR
        )

        if frame is None:
            return jsonify({
                "success": False,
                "message": "Gambar tidak valid."
            }), 400

        # Inferensi YOLOv8
        results = model.predict(
            source=frame,
            imgsz=IMGSZ,
            conf=CONFIDENCE,
            verbose=False
        )

        result = results[0]

        # Mengambil gambar dengan bounding box
        annotated_frame = result.plot()

        detections = []

        if result.boxes is not None:

            for box in result.boxes:

                class_id = int(box.cls[0].item())
                confidence = float(box.conf[0].item())

                class_name = CLASS_NAMES[class_id]

                x1, y1, x2, y2 = (
                    box.xyxy[0].cpu().numpy().tolist()
                )

                detections.append({
                    "class_id": class_id,
                    "class_name": str(class_name),
                    "confidence": round(confidence * 100, 2),
                    "box": [
                        round(x1, 2),
                        round(y1, 2),
                        round(x2, 2),
                        round(y2, 2)
                    ]
                })

        # Encode hasil gambar ke JPEG
        success, buffer = cv2.imencode(
            ".jpg",
            annotated_frame,
            [cv2.IMWRITE_JPEG_QUALITY, 85]
        )

        if not success:
            raise RuntimeError("Gagal mengubah hasil deteksi menjadi JPEG.")

        encoded_image = base64.b64encode(
            buffer.tobytes()
        ).decode("utf-8")

        return jsonify({
            "success": True,
            "image": encoded_image,
            "total": len(detections),
            "detections": detections
        })

    except Exception as error:

        app.logger.exception("Detection error")

        return jsonify({
            "success": False,
            "message": "Terjadi kesalahan saat memproses deteksi."
        }), 500


# ==========================================
# MENJALANKAN SERVER
# ==========================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        threaded=True
    )
