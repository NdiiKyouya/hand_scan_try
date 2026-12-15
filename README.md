# Face Recognition and Hand Detection

Aplikasi desktop Python yang mendeteksi tangan dan mengenali wajah dari foto referensi yang disimpan secara lokal. Aplikasi hanya menampilkan hasil deteksi dan pengenalan; video tidak diputar.

## Menjalankan di Windows 11

1. Pasang Python 3.11 64-bit dari [python.org](https://www.python.org/downloads/). Saat instalasi, aktifkan opsi **Add Python to PATH**.
2. Buka PowerShell di folder proyek. Jika belum memiliki salinan proyek, jalankan:

   ```powershell
   git clone https://github.com/NdiiKyouya/hand_scan_try.git
   cd hand_scan_try
   ```

3. Buat virtual environment dan pasang dependensi:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

4. Jalankan aplikasi:

   ```powershell
   .\.venv\Scripts\python.exe main.py
   ```

## Mendaftarkan wajah

Buat satu subfolder untuk setiap orang di `known_faces`, lalu masukkan beberapa foto wajah orang tersebut:

```text
known_faces/
  NamaOrang/
    foto-1.jpg
    foto-2.jpg
  OrangLain/
    foto-1.jpg
    foto-2.jpg
```

Folder `known_faces` dibuat otomatis jika belum ada. Aplikasi melatih pengenal dari foto-foto di folder tersebut saat mulai berjalan; tambahkan beberapa foto wajah yang jelas dan bervariasi untuk setiap orang. Foto tidak diunggah—pengenalan dilakukan di komputer ini. Jika tidak ada foto terdaftar, aplikasi tetap mendeteksi wajah dan tangan, tetapi menandai wajah sebagai belum terdaftar.

Pengenalan berbasis OpenCV LBPH dan hasilnya dapat keliru, terutama jika foto referensi atau pencahayaan kurang baik. Uji dengan kondisi penggunaan sebenarnya; ambang pengenalan saat ini diatur di `FACE_MATCH_THRESHOLD` pada `main.py`.

Pastikan izin kamera desktop aktif di **Settings > Privacy & security > Camera**, dan tutup aplikasi lain yang sedang memakai kamera. Tekan **Q** atau **Esc** untuk keluar.

## Menjalankan di Termux untuk Android

Ada dua opsi tampilan: X11 Termux (GUI) atau terminal/headless. Mode headless otomatis digunakan saat Termux dijalankan tanpa `DISPLAY` atau `WAYLAND_DISPLAY`.

1. Pasang paket dasar dan buka izin penyimpanan:

   ```bash
   pkg update
   pkg install python git
   termux-setup-storage
   ```

2. Unduh dan pasang dependensi proyek:

   ```bash
   git clone https://github.com/NdiiKyouya/hand_scan_try.git
   cd hand_scan_try
   python -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements-termux.txt
   ```

   Paket Termux headless tidak membutuhkan pustaka GUI desktop. Jika paket pip tidak tersedia untuk arsitektur perangkat Anda, gunakan paket OpenCV yang disediakan Termux lalu pasang numpy dengan pip:

   ```bash
   pkg install python-numpy opencv
   pip install numpy  # hanya jika python-numpy belum memenuhi modul numpy
   ```

3. Jalankan dalam mode terminal:

   ```bash
   python main.py --headless
   ```

Untuk kamera Termux:API, pasang aplikasi **Termux:API** dari sumber yang sama dengan aplikasi Termux, lalu jalankan:

```bash
pkg install termux-api
python main.py --source termux:0 --headless
```

Berikan izin kamera kepada aplikasi Termux dan Termux:API. MediaPipe bersifat opsional di Android; jika tidak tersedia atau tidak dapat dipasang, aplikasi tetap mendeteksi dan mengenali wajah apabila modul `cv2.face` tersedia.

File atau video lokal juga bisa diproses:

```bash
python main.py --source /sdcard/Pictures/foto.jpg --headless
python main.py --source /sdcard/Movies/video.mp4 --headless
```

Jika sumber adalah angka, misalnya `--source 0`, aplikasi mencoba membuka perangkat kamera melalui OpenCV.
