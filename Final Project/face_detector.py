import cv2
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent

FACE_CONFIDENCE = 0.75
FACE_HOLD_TIME = 2.0
FACE_LOST_TOLERANCE = 0.5
FACE_CHECK_INTERVAL = 0.15


class FaceReadiness:
    def __init__(self):
        self.detector = cv2.FaceDetectorYN.create(
            str(BASE / "models/face_detection_yunet.onnx"),
            "",
            (320, 320),
            FACE_CONFIDENCE,
            0.3,
            5000
        )

        self.reset()

    def reset(self):
        self.face_since = None
        self.last_seen = None
        self.last_check = None
        self.face_count = 0
        self.ready = False

    def update(self, frame):
        now = time.monotonic()

        if self.last_check is not None:
            if now - self.last_check < FACE_CHECK_INTERVAL:
                return self.ready

        self.last_check = now

        if self.last_seen is not None:
            if now - self.last_seen > FACE_LOST_TOLERANCE:
                self.face_since = None
                self.last_seen = None
                self.ready = False

        height, width = frame.shape[:2]
        scale = min(320 / width, 320 / height)

        resized = cv2.resize(
            frame,
            (int(width * scale), int(height * scale))
        )

        h, w = resized.shape[:2]

        self.detector.setInputSize((w, h))
        _, faces = self.detector.detect(resized)

        self.face_count = 0 if faces is None else len(faces)

        if self.face_count > 0:
            if self.face_since is None:
                self.face_since = now
                print("Face detected! Getting ready...", flush=True)

            self.last_seen = now

            if now - self.face_since >= FACE_HOLD_TIME:
                if not self.ready:
                    print("Face ready! Starting countdown.", flush=True)

                self.ready = True

        else:
            self.ready = False

        return self.ready
