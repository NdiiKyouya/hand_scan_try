import argparse
import os
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np

try:
    import cv2
except ImportError as error:
    raise RuntimeError(
        "OpenCV tidak tersedia. Di Termux jalankan: pkg install python && pip install -r requirements-termux.txt"
    ) from error

try:
    import mediapipe as mp
except (ImportError, AttributeError):
    mp = None


PROJECT_DIR = Path(__file__).resolve().parent
KNOWN_FACES_DIR = PROJECT_DIR / "known_faces"
FACE_SIZE = (160, 160)
FACE_MATCH_THRESHOLD = 70.0
WINDOW_NAME = "Face Recognition and Hand Detection"


class TermuxCameraSource:
    def __init__(self, camera_id="0"):
        self.camera_id = camera_id
        self.last_capture = 0.0
        self.interval = 0.5
        self.temp_path = Path(tempfile.gettempdir()) / "hand_scan_termux_frame.jpg"

    def isOpened(self):
        return subprocess.run(
            ["sh", "-c", "command -v termux-camera-photo >/dev/null"],
            check=False,
        ).returncode == 0

    def read(self):
        now = time.monotonic()
        if now - self.last_capture < self.interval:
            time.sleep(max(0.0, self.interval - (now - self.last_capture)))

        self.last_capture = time.monotonic()
        result = subprocess.run(
            [
                "termux-camera-photo",
                "-c",
                str(self.camera_id),
                str(self.temp_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            print(
                "Gagal mengambil foto Termux: "
                f"{result.stderr.strip() or result.stdout.strip()}"
            )
            return False, None

        frame = cv2.imread(str(self.temp_path))
        return frame is not None, frame

    def release(self):
        try:
            self.temp_path.unlink(missing_ok=True)
        except OSError:
            pass


def normalize_face(gray_image, bounds):
    x, y, width, height = bounds
    face = gray_image[y : y + height, x : x + width]
    face = cv2.equalizeHist(face)
    return cv2.resize(face, FACE_SIZE)


def load_face_recognizer(face_detector):
    KNOWN_FACES_DIR.mkdir(parents=True, exist_ok=True)
    person_dirs = sorted(path for path in KNOWN_FACES_DIR.iterdir() if path.is_dir())
    if not person_dirs:
        print(f"Belum ada data wajah. Tambahkan foto ke: {KNOWN_FACES_DIR}")
        return None, {}

    training_faces = []
    training_labels = []
    label_names = {}

    for label, person_dir in enumerate(person_dirs):
        label_names[label] = person_dir.name
        image_paths = sorted(
            path
            for path in person_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}
        )
        for image_path in image_paths:
            image = cv2.imread(str(image_path))
            if image is None:
                print(f"Peringatan: foto tidak dapat dibaca: {image_path}")
                continue

            gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            faces = face_detector.detectMultiScale(
                gray_image,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(60, 60),
            )
            if len(faces) == 0:
                print(f"Peringatan: wajah tidak ditemukan di {image_path}")
                continue

            largest_face = max(faces, key=lambda bounds: bounds[2] * bounds[3])
            training_faces.append(normalize_face(gray_image, largest_face))
            training_labels.append(label)

    if not training_faces:
        print(f"Tidak ada foto wajah yang bisa dipakai di {KNOWN_FACES_DIR}")
        return None, {}

    if not hasattr(cv2, "face") or not hasattr(cv2.face, "LBPHFaceRecognizer_create"):
        raise RuntimeError(
            "Modul face OpenCV tidak tersedia. Pasang opencv-contrib-python "
            "sesuai requirements.txt."
        )

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(
        np.asarray(training_faces, dtype=np.uint8),
        np.asarray(training_labels, dtype=np.int32),
    )
    print(
        f"Model wajah siap: {len(training_faces)} foto, "
        f"{len(set(training_labels))} orang terdaftar."
    )
    return recognizer, label_names


def identify_face(recognizer, label_names, normalized_face):
    if recognizer is None:
        return "Belum ada data wajah"

    label, distance = recognizer.predict(normalized_face)
    if distance > FACE_MATCH_THRESHOLD:
        return "Wajah tidak dikenal"
    return label_names.get(label, "Wajah tidak dikenal")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Deteksi wajah dan tangan dari kamera, video, atau foto."
    )
    parser.add_argument(
        "--source",
        default="0",
        help="ID kamera, path video/foto, atau termux:<ID-kamera>",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Tidak membuka jendela GUI (cocok untuk Termux)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=0.5,
        help="Jeda minimum mode kamera termux dalam detik",
    )
    return parser.parse_args()


def open_source(source, interval):
    if source.startswith("termux:"):
        camera_id = source.partition(":")[2] or "0"
        camera = TermuxCameraSource(camera_id)
        camera.interval = max(0.1, interval)
        if not camera.isOpened():
            camera.release()
            raise RuntimeError(
                "termux-camera-photo tidak tersedia. Pasang Termux:API dan "
                "aplikasi Termux:API, lalu beri izin kamera."
            )
        return camera

    if source.isdigit():
        camera = cv2.VideoCapture(int(source))
    else:
        camera = cv2.VideoCapture(source)
    if not camera.isOpened():
        camera.release()
        raise RuntimeError(
            f"Sumber tidak dapat dibuka: {source}. Periksa izin kamera atau path file."
        )
    return camera


def main():
    args = parse_args()
    is_termux = bool(os.environ.get("TERMUX_VERSION"))
    headless = args.headless or is_termux and not (
        os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
    )

    face_detector = cv2.CascadeClassifier(
        str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
    )
    if face_detector.empty():
        raise RuntimeError("Model deteksi wajah bawaan OpenCV tidak dapat dimuat.")

    recognizer = None
    label_names = {}
    if hasattr(cv2, "face") and hasattr(cv2.face, "LBPHFaceRecognizer_create"):
        recognizer, label_names = load_face_recognizer(face_detector)
    else:
        KNOWN_FACES_DIR.mkdir(parents=True, exist_ok=True)
        print("Pengenalan wajah LBPH tidak tersedia; deteksi wajah masih aktif.")

    mp_hands = None
    mp_drawing = None
    hands = None
    if mp is not None:
        mp_hands = mp.solutions.hands
        mp_drawing = mp.solutions.drawing_utils
        hands = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6,
        )
    else:
        print("MediaPipe tidak tersedia; deteksi tangan dilewati.")

    camera = open_source(args.source, args.interval)
    print(
        f"Deteksi berjalan ({'terminal/headless' if headless else 'jendela GUI'}). "
        "Tekan Q atau Esc untuk keluar."
    )
    try:
        while True:
            success, frame = camera.read()
            if not success:
                if args.source.isdigit() or args.source.startswith("termux:"):
                    raise RuntimeError("Gagal membaca gambar dari sumber.")
                break
            if frame is None:
                continue

            frame = cv2.flip(frame, 1)
            gray_image = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_detector.detectMultiScale(
                gray_image,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(60, 60),
            )

            for bounds in faces:
                x, y, width, height = bounds
                normalized_face = normalize_face(gray_image, bounds)
                name = identify_face(recognizer, label_names, normalized_face)
                color = (0, 200, 0) if name in label_names.values() else (0, 165, 255)
                cv2.rectangle(frame, (x, y), (x + width, y + height), color, 2)
                cv2.putText(
                    frame,
                    name,
                    (x, max(y - 10, 25)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    color,
                    2,
                )

            hand_count = 0
            if hands is not None:
                hand_results = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                hand_count = len(hand_results.multi_hand_landmarks or [])
                if hand_results.multi_hand_landmarks:
                    for hand_landmarks in hand_results.multi_hand_landmarks:
                        mp_drawing.draw_landmarks(
                            frame,
                            hand_landmarks,
                            mp_hands.HAND_CONNECTIONS,
                        )

            status = f"Wajah: {len(faces)}  |  Tangan: {hand_count}"
            cv2.putText(
                frame,
                status,
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 255),
                2,
            )
            if headless:
                print(status)
            else:
                try:
                    cv2.imshow(WINDOW_NAME, frame)
                except cv2.error as error:
                    print(f"GUI tidak tersedia, beralih ke terminal: {error}")
                    headless = True

            if not headless:
                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q")):
                    break
    finally:
        if hands is not None:
            hands.close()
        camera.release()
        if not headless:
            cv2.destroyAllWindows()

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print(f"Error: {error}")
        raise SystemExit(1) from error
