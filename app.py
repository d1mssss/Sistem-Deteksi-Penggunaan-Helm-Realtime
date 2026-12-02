import base64
import cv2
import numpy as np

from flask import Flask, render_template, request, jsonify
from ultralytics import YOLO

app = Flask(__name__)

MODEL_PATH = "best.pt"
IMGSZ = 640
CONFIDENCE = 0.25

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

model = YOLO(MODEL_PATH)
CLASS_NAMES = model.names

# Mapping nama kelas ke teks tampilan
DISPLAY_NAMES = {
    "menggunakan_helm": "Menggunakan Helm",
    "tidak_menggunakan_helm": "Tidak Menggunakan Helm",
    "pakai_helm": "Menggunakan Helm",
    "tidak_pakai_helm": "Tidak Menggunakan Helm",
    "with_helmet": "Menggunakan Helm",
    "without_helmet": "Tidak Menggunakan Helm",
    "helmet": "Menggunakan Helm",
    "no_helmet": "Tidak Menggunakan Helm",
}

def get_display_name(name):
    key = str(name).strip().lower()
    return DISPLAY_NAMES.get(key, str(name))

@app.route("/")
def index():
    return render_template("index.html")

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

        if "," in image_data:
            image_data = image_data.split(",", 1)[1]

        image_bytes = base64.b64decode(image_data)
        image_array = np.frombuffer(image_bytes, dtype=np.uint8)
        frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

        if frame is None:
            return jsonify({
                "success": False,
                "message": "Gambar tidak valid."
            }), 400

        results = model.predict(
            source=frame,
            imgsz=IMGSZ,
            conf=CONFIDENCE,
            verbose=False
        )

        result = results[0]

        # Simpan nama asli, ganti sementara untuk plot
        original_names = result.names.copy()
        for k, v in original_names.items():
            result.names[k] = get_display_name(v)

        annotated_frame = result.plot()

        # Kembalikan nama asli
        result.names = original_names

        detections = []

        if result.boxes is not None:
            for box in result.boxes:
                class_id = int(box.cls[0].item())
                confidence = float(box.conf[0].item())
                class_name = CLASS_NAMES[class_id]

                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().tolist()

                detections.append({
                    "class_id": class_id,
                    "class_name": str(class_name),
                    "display_name": get_display_name(class_name),
                    "confidence": round(confidence * 100, 2),
                    "box": [round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2)]
                })

        success, buffer = cv2.imencode(
            ".jpg",
            annotated_frame,
            [cv2.IMWRITE_JPEG_QUALITY, 85]
        )

        if not success:
            raise RuntimeError("Gagal mengubah hasil deteksi menjadi JPEG.")

        encoded_image = base64.b64encode(buffer.tobytes()).decode("utf-8")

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

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        threaded=True
    )
