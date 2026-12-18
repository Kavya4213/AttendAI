"""Validate bundled fixtures and perform a local OpenCV smoke test."""
from hashlib import file_digest
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "model_weights"


def verify_files():
    for line in (MODELS / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split(maxsplit=1)
        with (ROOT / name).open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"Unexpected content in {name}")
    print("Checksums OK")


def test_video(detector, fps):
    path = ROOT / "local_inputs" / f"attendai-{fps}fps.mp4"
    video = cv2.VideoCapture(str(path))
    count = samples = detections = 0
    try:
        if not video.isOpened() or round(video.get(cv2.CAP_PROP_FPS)) != fps:
            raise RuntimeError(f"Could not open {path.name} at {fps} FPS")
        while True:
            ok, frame = video.read()
            if not ok:
                break
            if count % fps == 0:
                detector.setInputSize((frame.shape[1], frame.shape[0]))
                _, faces = detector.detect(frame)
                detections += 0 if faces is None else len(faces)
                samples += 1
            count += 1
    finally:
        video.release()
    print(f"{path.name} — {count} frames, {samples} samples, {detections} faces")
    if (count, samples, detections) != (fps * 5, 5, 0):
        raise RuntimeError("Unexpected sample or detection count")


if __name__ == "__main__":
    verify_files()
    detector = cv2.FaceDetectorYN.create(
        str(MODELS / "face_detection_yunet_2023mar.onnx"), "", (320, 320)
    )
    sface = cv2.FaceRecognizerSF.create(
        str(MODELS / "face_recognition_sface_2021dec.onnx"), ""
    )
    # Smoke-test the network with a blank array, without using a person's image.
    result = sface.feature(np.zeros((112, 112, 3), dtype=np.uint8))
    if result is None or not np.isfinite(result).all() or result.size != 128:
        raise RuntimeError("SFace computation failed")
    print(f"OpenCV {cv2.__version__} — YuNet loaded, SFace computation OK")
    for rate in (15, 30):
        test_video(detector, rate)
    print("Demo assets OK")
