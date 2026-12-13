import cv2
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent

FACE_HOLD_TIME = 2.0
FACE_CHECK_INTERVAL = 0.15

detector = cv2.FaceDetectorYN.create(
    str(BASE / "models/face_detection_yunet.onnx"),
    "",
    (320, 320),
    0.85,
    0.3,
    5000
)

camera = cv2.VideoCapture(0, cv2.CAP_V4L2)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

if not camera.isOpened():
    raise RuntimeError("Could not open camera")

face_since = None
ready = False

print("Waiting for a face...", flush=True)
print("Press Ctrl+C to stop.", flush=True)

try:
    while True:
        ok, frame = camera.read()

        if not ok:
            face_since = None
            ready = False
            time.sleep(0.1)
            continue

        height, width = frame.shape[:2]
        scale = min(320 / width, 320 / height)

        resized = cv2.resize(
            frame,
            (int(width * scale), int(height * scale))
        )

        h, w = resized.shape[:2]

        detector.setInputSize((w, h))
        _, faces = detector.detect(resized)

        now = time.monotonic()

        count = 0 if faces is None else len(faces)

        if count > 0:
            if face_since is None:
                face_since = now
                print(f"Face detected! ({count} face(s))", flush=True)

            held = now - face_since

            if held >= FACE_HOLD_TIME and not ready:
                ready = True
                print("READY! Countdown would begin now.", flush=True)

        else:
            if face_since is not None:
                print("Face lost. Waiting again...", flush=True)

            face_since = None
            ready = False

        time.sleep(FACE_CHECK_INTERVAL)

except KeyboardInterrupt:
    print("\nTest stopped.")

finally:
    camera.release()
