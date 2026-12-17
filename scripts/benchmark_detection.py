import argparse
import csv
import math
import time
from pathlib import Path

import cv2


def benchmark(video_path, model_path, sample_fps, output_path):

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise RuntimeError("Unable to open the video.")

    try:

        fps = cap.get(cv2.CAP_PROP_FPS)

        width = int(
            cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        )

        height = int(
            cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        )

        if not math.isfinite(fps) or fps <= 0:
            raise RuntimeError("Invalid video FPS.")

        if width <= 0 or height <= 0:
            raise RuntimeError("Invalid video dimensions.")

        interval = max(
            1, round(fps / sample_fps)
        )

        detector = cv2.FaceDetectorYN.create(
            str(model_path),
            "",
            (width, height),
            score_threshold=0.9,
            nms_threshold=0.3,
            top_k=5000
        )

        frames_read = 0
        frames_analyzed = 0
        total_faces = 0
        total_inference_time = 0

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        start = time.perf_counter()

        with output_path.open(
            "w", newline=""
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Frame",
                "Timestamp_seconds",
                "Detected_faces",
                "Inference_time_ms"
            ])

            while True:

                success, frame = cap.read()

                if not success:
                    break

                frame_index = frames_read

                frames_read += 1

                if frame_index % interval != 0:
                    continue

                frames_analyzed += 1

                h, w = frame.shape[:2]

                detector.setInputSize((w, h))

                inference_start = time.perf_counter()

                _, faces = detector.detect(frame)

                inference_time = (
                    time.perf_counter()
                    - inference_start
                )

                face_count = (
                    len(faces)
                    if faces is not None
                    else 0
                )

                total_faces += face_count

                total_inference_time += inference_time

                writer.writerow([
                    frame_index,
                    round(frame_index / fps, 3),
                    face_count,
                    round(inference_time * 1000, 3)
                ])

        total_time = time.perf_counter() - start

    finally:

        cap.release()

    video_duration = frames_read / fps

    average_inference = (
        total_inference_time / max(frames_analyzed, 1)
    ) * 1000

    throughput = (
        frames_analyzed / max(total_time, 0.000001)
    )

    print("\n========== BENCHMARK RESULTS ==========")

    print(f"Video FPS: {fps:.2f}")
    print(f"Resolution: {width} x {height}")
    print(f"Video duration: {video_duration:.2f} seconds")

    print(f"Frames decoded: {frames_read}")
    print(f"Frames analyzed: {frames_analyzed}")

    print(f"Effective sampling FPS: {fps / interval:.2f}")

    print(f"Total face detections: {total_faces}")

    print(f"Processing time: {total_time:.2f} seconds")

    print(
        f"Average inference time: "
        f"{average_inference:.2f} ms"
    )

    print(
        f"Analysis throughput: "
        f"{throughput:.2f} frames/second"
    )

    if video_duration > 0:

        print(
            f"Real-time factor: "
            f"{total_time / video_duration:.3f}"
        )

    print(f"CSV saved to: {output_path}")

    print("=======================================")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("video")

    parser.add_argument("model")

    parser.add_argument(
        "--sample-fps",
        type=float,
        default=2
    )

    parser.add_argument(
        "--output",
        default="output/benchmark.csv"
    )

    args = parser.parse_args()

    if (
        not math.isfinite(args.sample_fps)
        or args.sample_fps <= 0
    ):
        parser.error(
            "Sampling FPS must be positive."
        )

    benchmark(
        Path(args.video),
        Path(args.model),
        args.sample_fps,
        Path(args.output)
    )