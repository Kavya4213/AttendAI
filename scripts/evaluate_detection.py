import argparse
import csv
from pathlib import Path

import cv2


def collect_frames(video, model, interval, limit):

    output = Path("output/evaluation")

    output.mkdir(parents=True, exist_ok=True)

    csv_path = output / "predictions.csv"

    if csv_path.exists():
        raise RuntimeError(
            "Evaluation already exists. "
            "Preserve or rename the previous "
            "evaluation folder first."
        )

    cap = cv2.VideoCapture(str(video))

    if not cap.isOpened():
        raise RuntimeError("Cannot open video.")

    try:

        fps = cap.get(cv2.CAP_PROP_FPS)

        if fps <= 0:
            raise RuntimeError("Invalid video FPS.")

        stride = max(1, round(fps * interval))

        detector = cv2.FaceDetectorYN.create(
            str(model),
            "",
            (320, 320),
            score_threshold=0.9,
            nms_threshold=0.3
        )

        frame_index = 0
        saved = 0

        with csv_path.open(
            "w", newline=""
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "frame",
                "predicted_faces",
                "actual_faces",
                "true_positives"
            ])

            while saved < limit:

                success, frame = cap.read()

                if not success:
                    break

                current = frame_index
                frame_index += 1

                if current % stride != 0:
                    continue

                height, width = frame.shape[:2]

                detector.setInputSize(
                    (width, height)
                )

                _, faces = detector.detect(frame)

                annotated = frame.copy()

                face_count = 0

                if faces is not None:

                    face_count = len(faces)

                    for face in faces:

                        x, y, w, h = map(
                            int, face[:4]
                        )

                        cv2.rectangle(
                            annotated,
                            (x, y),
                            (x + w, y + h),
                            (0, 255, 0),
                            2
                        )

                raw_path = output / (
                    f"frame_{saved:03d}_original.jpg"
                )

                prediction_path = output / (
                    f"frame_{saved:03d}_predicted.jpg"
                )

                if not cv2.imwrite(
                    str(raw_path), frame
                ):
                    raise RuntimeError(
                        "Could not save original frame."
                    )

                if not cv2.imwrite(
                    str(prediction_path), annotated
                ):
                    raise RuntimeError(
                        "Could not save predicted frame."
                    )

                writer.writerow([
                    saved,
                    face_count,
                    "",
                    ""
                ])

                saved += 1

    finally:

        cap.release()

    print(f"Saved {saved} evaluation frames.")

    print(f"Complete the CSV at: {csv_path}")


def calculate_metrics(csv_path):

    tp = 0
    fp = 0
    fn = 0

    with open(csv_path, newline="") as file:

        for row in csv.DictReader(file):

            if (
                row["actual_faces"] == ""
                or row["true_positives"] == ""
            ):
                raise ValueError(
                    "Complete every CSV row first."
                )

            predicted = int(row["predicted_faces"])
            actual = int(row["actual_faces"])
            matched = int(row["true_positives"])

            if not 0 <= matched <= min(
                predicted, actual
            ):
                raise ValueError(
                    "Invalid annotation values."
                )

            tp += matched
            fp += predicted - matched
            fn += actual - matched

    precision = (
        tp / (tp + fp)
        if tp + fp
        else 0
    )

    recall = (
        tp / (tp + fn)
        if tp + fn
        else 0
    )

    f1 = (
        2 * precision * recall
        / (precision + recall)
        if precision + recall
        else 0
    )

    print("\n===== EVALUATION RESULTS =====")

    print("True positives:", tp)
    print("False positives:", fp)
    print("False negatives:", fn)

    print(f"Precision: {precision:.2%}")
    print(f"Recall: {recall:.2%}")
    print(f"F1 score: {f1:.4f}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    collect = commands.add_parser("collect")

    collect.add_argument("video")
    collect.add_argument("model")

    collect.add_argument(
        "--interval",
        type=float,
        default=2
    )

    collect.add_argument(
        "--limit",
        type=int,
        default=20
    )

    score = commands.add_parser("score")

    score.add_argument("csv")

    args = parser.parse_args()

    if args.command == "collect":

        if args.interval <= 0 or args.limit <= 0:
            parser.error(
                "Interval and limit must be positive."
            )

        collect_frames(
            args.video,
            args.model,
            args.interval,
            args.limit
        )

    elif args.command == "score":

        calculate_metrics(args.csv)