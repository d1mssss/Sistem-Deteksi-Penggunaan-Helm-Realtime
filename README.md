# Sistem Deteksi Penggunaan Helm

Aplikasi web Flask untuk mendeteksi penggunaan helm melalui kamera menggunakan model YOLOv8.

## Struktur proyek

```text
.
├── app.py
├── best.pt
├── requirements.txt
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── script.js
└── templates/
    └── index.html
```

`best.pt` adalah model yang digunakan aplikasi dan harus tetap berada di folder utama proyek.

## Menjalankan aplikasi

Gunakan Python yang sudah terpasang, lalu jalankan perintah berikut dari folder proyek di Windows:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Buka <http://127.0.0.1:5000> di browser dan izinkan akses kamera. Untuk menghentikan server, tekan `Ctrl+C` di terminal.
