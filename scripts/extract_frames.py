
import argparse
import csv
from pathlib import Path

import cv2


def extract_frames(video_path, interval=1.0):

    if interval <= 0:
        raise ValueError("Interval must be positive")

    output = Path("output/frames")
    output.mkdir(parents=True, exist_ok=True)

    capture = cv2.VideoCapture(str(video_path))

    try:
        if not capture.isOpened():
            raise RuntimeError("Cannot open video")

        fps = capture.get(cv2.CAP_PROP_FPS)

        if fps <= 0:
            raise RuntimeError("Invalid frame rate")

        frame_step = max(1, round(fps * interval))

        frame_index = 0
        saved = 0

        with open(
            output / "frames.csv",
            "w",
            newline=""
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "frame_index",
                "elapsed_seconds",
                "filename"
            ])

            while True:

                success, frame = capture.read()

                if not success:
                    break

                if frame_index % frame_step == 0:

                    elapsed = frame_index / fps

                    filename = (
                        f"frame_{frame_index:06d}.jpg"
                    )

                    if not cv2.imwrite(
                        str(output / filename), frame
                    ):
                        raise OSError("Cannot save frame")

                    writer.writerow([
                        frame_index,
                        round(elapsed, 3),
                        filename
                    ])

                    saved += 1

                frame_index += 1

        if frame_index == 0:
            raise RuntimeError("No frames decoded")

        print("Total decoded frames:", frame_index)
        print("Sampled frames saved:", saved)

    finally:
        capture.release()


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("video", type=Path)

    parser.add_argument(
        "--interval",
        type=float,
        default=1.0
    )

    args = parser.parse_args()

    try:
        extract_frames(args.video, args.interval)

    except (ValueError, RuntimeError, OSError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
