
import argparse
import csv
from pathlib import Path

import cv2


def process_video(video_path, model_path):

    output = Path("output/detections")
    output.mkdir(parents=True, exist_ok=True)

    capture = cv2.VideoCapture(str(video_path))

    try:
        if not capture.isOpened():
            raise RuntimeError("Cannot open video")

        fps = capture.get(cv2.CAP_PROP_FPS)

        if fps <= 0:
            raise RuntimeError("Invalid video FPS")

        detector = cv2.FaceDetectorYN.create(
            str(model_path),
            "",
            (320, 320)
        )

        frame_index = 0
        sampled = 0
        total_detections = 0

        with open(
            output / "detections.csv",
            "w",
            newline=""
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "frame",
                "elapsed_seconds",
                "x", "y",
                "width", "height",
                "confidence",
                "crop_filename"
            ])

            while True:

                success, frame = capture.read()

                if not success:
                    break

                if frame_index % max(1, round(fps)) == 0:

                    height, width = frame.shape[:2]

                    detector.setInputSize(
                        (width, height)
                    )

                    _, faces = detector.detect(frame)

                    annotated = frame.copy()

                    if faces is not None:

                        for i, face in enumerate(faces):

                            x, y, w, h = map(
                                int, face[:4]
                            )

                            confidence = float(face[-1])

                            x1 = max(0, x)
                            y1 = max(0, y)

                            x2 = min(width, x + w)
                            y2 = min(height, y + h)

                            if x2 <= x1 or y2 <= y1:
                                continue

                            crop = frame[
                                y1:y2, x1:x2
                            ]

                            filename = (
                                f"face_{frame_index}_{i}.jpg"
                            )

                            if not cv2.imwrite(
                                str(output / filename),
                                crop
                            ):
                                raise OSError(
                                    "Cannot save crop"
                                )

                            cv2.rectangle(
                                annotated,
                                (x1, y1),
                                (x2, y2),
                                (0, 255, 0),
                                2
                            )

                            writer.writerow([
                                frame_index,
                                round(frame_index / fps, 3),
                                x1, y1,
                                x2 - x1,
                                y2 - y1,
                                round(confidence, 4),
                                filename
                            ])

                            total_detections += 1

                    if not cv2.imwrite(
                        str(output /
                            f"frame_{frame_index}.jpg"),
                        annotated
                    ):
                        raise OSError("Cannot save frame")

                    sampled += 1

                frame_index += 1

        if frame_index == 0:
            raise RuntimeError("No frames decoded")

        print("Sampled frames:", sampled)
        print("Total detections:", total_detections)
        print("Results:", output)

    finally:
        capture.release()


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("video")
    parser.add_argument("model")

    args = parser.parse_args()

    try:
        process_video(args.video, args.model)

    except (RuntimeError, OSError, cv2.error) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
