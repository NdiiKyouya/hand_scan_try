# Hand Scanner

Aplikasi Python sederhana yang mendeteksi posisi tangan melalui kamera dan memutar `vid.mp4` saat tangan sejajar dengan template.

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

4. Jalankan aplikasi dari folder proyek:

   ```powershell
   .\.venv\Scripts\python.exe main.py
   ```

Pastikan `hand_template.png` dan `vid.mp4` berada di folder yang sama dengan `main.py` (keduanya sudah disertakan di proyek). Izinkan akses kamera untuk aplikasi desktop di **Settings > Privacy & security > Camera**. Tutup aplikasi lain yang sedang memakai kamera jika kamera tidak terbuka.

### Audio (opsional)

Tanpa FFmpeg, aplikasi tetap dapat berjalan dan memutar video tanpa audio. Untuk mengaktifkan audio, pasang FFmpeg:

```powershell
winget install --id Gyan.FFmpeg.Shared --exact
```

Buka PowerShell baru, lalu pastikan perintah `ffmpeg -version` dan `ffplay -version` tersedia sebelum menjalankan aplikasi.

Tekan **Esc** untuk keluar atau **Space** untuk mereset deteksi.
