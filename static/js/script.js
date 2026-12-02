const video = document.getElementById("cameraVideo");
const resultImage = document.getElementById("resultImage");
const placeholder = document.getElementById("cameraPlaceholder");

const startButton = document.getElementById("startButton");
const stopButton = document.getElementById("stopButton");

const statusBadge = document.getElementById("statusBadge");
const statusText = document.getElementById("statusText");

const detectionStatus = document.getElementById("detectionStatus");
const detectionList = document.getElementById("detectionList");
const totalCount = document.getElementById("totalCount");
const cameraInfo = document.getElementById("cameraInfo");

const canvas = document.createElement("canvas");
const context = canvas.getContext("2d");

let cameraStream = null;
let detectionRunning = false;
let processingFrame = false;
let timer = null;

function updateStatus(message, type) {
    statusText.textContent = message;
    statusBadge.className = "status-badge " + type;
}

function updateDetectionStatus(title, description) {
    detectionStatus.innerHTML = "<div><strong>" + title + "</strong><p>" + description + "</p></div>";
}

async function startCamera() {
    if (detectionRunning) return;

    try {
        updateStatus("Mengakses kamera...", "inactive");

        cameraStream = await navigator.mediaDevices.getUserMedia({
            video: {
                width: { ideal: 1280 },
                height: { ideal: 720 },
                facingMode: "environment"
            },
            audio: false
        });

        video.srcObject = cameraStream;
        await video.play();

        detectionRunning = true;

        video.style.display = "block";
        resultImage.style.display = "none";
        placeholder.style.display = "none";

        startButton.disabled = true;
        stopButton.disabled = false;

        updateStatus("Kamera aktif", "active");
        updateDetectionStatus("Deteksi sedang berjalan", "Sedang menganalisis gambar kamera.");
        cameraInfo.textContent = "Kamera berhasil diaktifkan";

        processFrame();

    } catch (error) {
        console.error("Camera error:", error);
        updateStatus("Kamera gagal diakses", "error");
        updateDetectionStatus("Tidak dapat mengakses kamera", "Periksa izin kamera pada browser.");
        cameraInfo.textContent = "Akses kamera gagal";
        stopCamera(false);
    }
}

async function processFrame() {
    if (!detectionRunning || processingFrame) return;

    if (video.readyState < 2) {
        timer = setTimeout(processFrame, 300);
        return;
    }

    processingFrame = true;

    try {
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        context.drawImage(video, 0, 0, canvas.width, canvas.height);

        const imageData = canvas.toDataURL("image/jpeg", 0.75);

        const response = await fetch("/detect", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ image: imageData })
        });

        if (!response.ok) throw new Error("Server deteksi memberikan respons gagal.");

        const data = await response.json();
        if (!data.success) throw new Error(data.message || "Deteksi gagal.");

        resultImage.src = "data:image/jpeg;base64," + data.image;
        resultImage.style.display = "block";
        video.style.display = "none";

        updateDetectionResults(data);

    } catch (error) {
        console.error("Detection error:", error);
        updateDetectionStatus("Proses deteksi terganggu", "Periksa koneksi ke server Flask.");
    } finally {
        processingFrame = false;
        if (detectionRunning) {
            timer = setTimeout(processFrame, 300);
        }
    }
}

function updateDetectionResults(data) {
    const detections = data.detections || [];
    totalCount.textContent = data.total + " objek";

    if (detections.length === 0) {
        detectionList.innerHTML = "<div class=\"empty-result\">Tidak ada objek terdeteksi.</div>";
        updateDetectionStatus("Kamera aktif", "Belum ditemukan objek yang terdeteksi.");
        return;
    }

    detectionList.innerHTML = detections.map(function(item) {
        var name = item.display_name || getDisplayName(item.class_name);
        const safeName = escapeHTML(name);
        return "<div class=\"detection-item\"><span>" + safeName + "</span><strong>" + Number(item.confidence).toFixed(0) + "%</strong></div>";
    }).join("");

    updateDetectionStatus("Objek terdeteksi", data.total + " objek ditemukan.");
}


function getDisplayName(className) {
    var key = String(className).trim().toLowerCase();
    var map = {
        "menggunakan_helm": "Menggunakan Helm",
        "tidak_menggunakan_helm": "Tidak Menggunakan Helm",
        "pakai_helm": "Menggunakan Helm",
        "tidak_pakai_helm": "Tidak Menggunakan Helm",
        "with_helmet": "Menggunakan Helm",
        "without_helmet": "Tidak Menggunakan Helm",
        "helmet": "Menggunakan Helm",
        "no_helmet": "Tidak Menggunakan Helm"
    };
    return map[key] || className;
}

function escapeHTML(value) {
    var s = String(value);
    s = s.replace(/&/g, "&amp;");
    s = s.replace(/</g, "&lt;");
    s = s.replace(/>/g, "&gt;");
    s = s.replace(/"/g, "&quot;");
    s = s.replace(/\'/g, "&#039;");
    return s;
}

function stopCamera(updateInterface) {
    if (updateInterface === undefined) updateInterface = true;

    detectionRunning = false;

    if (timer) {
        clearTimeout(timer);
        timer = null;
    }

    if (cameraStream) {
        cameraStream.getTracks().forEach(function(track) {
            track.stop();
        });
        cameraStream = null;
    }

    video.srcObject = null;
    processingFrame = false;

    video.style.display = "none";
    resultImage.style.display = "none";
    placeholder.style.display = "flex";

    startButton.disabled = false;
    stopButton.disabled = true;

    if (updateInterface) {
        updateStatus("Kamera tidak aktif", "inactive");
        updateDetectionStatus("Deteksi dihentikan", "Tekan Mulai Kamera untuk memulai kembali.");
        detectionList.innerHTML = "<div class=\"empty-result\">Belum ada objek terdeteksi.</div>";
        totalCount.textContent = "0 objek";
        cameraInfo.textContent = "Menunggu akses kamera";
    }
}

startButton.addEventListener("click", startCamera);
stopButton.addEventListener("click", function() {
    stopCamera(true);
});

window.addEventListener("beforeunload", function() {
    if (cameraStream) {
        cameraStream.getTracks().forEach(function(track) {
            track.stop();
        });
    }
});
