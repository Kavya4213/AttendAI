
import argparse
from pathlib import Path

import cv2


def detect_faces(image_path, model_path):

    image = cv2.imread(str(image_path))

    if image is None:
        raise RuntimeError("Cannot read input image")

    if not Path(model_path).is_file():
        raise FileNotFoundError("Model file not found")

    height, width = image.shape[:2]

    detector = cv2.FaceDetectorYN.create(
        str(model_path),
        "",
        (width, height)
    )

    _, faces = detector.detect(image)

    if faces is None:
        print("No faces detected")
        faces = []

    for face in faces:

        x, y, w, h = map(int, face[:4])

        confidence = float(face[-1])

        cv2.rectangle(
            image,
            (x, y),
            (x + w, y + h),
            (0, 255, 0),
            2
        )

        cv2.putText(
            image,
            f"Face: {confidence:.2f}",
            (x, max(15, y - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

    output = Path("output")
    output.mkdir(exist_ok=True)

    if not cv2.imwrite(
        str(output / "detected_faces.jpg"),
        image
    ):
        raise OSError("Cannot save output image")

    print("Number of detected faces:", len(faces))


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("image")
    parser.add_argument("model")

    args = parser.parse_args()

    try:
        detect_faces(args.image, args.model)

    except (OSError, RuntimeError, cv2.error) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
