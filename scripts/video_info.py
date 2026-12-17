import cv2

capture = cv2.VideoCapture(
    "local_inputs/sample.mp4"
)

if not capture.isOpened():
    raise RuntimeError("Cannot open video")

try:
    fps = capture.get(cv2.CAP_PROP_FPS)

    frames = capture.get(
        cv2.CAP_PROP_FRAME_COUNT
    )

    width = capture.get(
        cv2.CAP_PROP_FRAME_WIDTH
    )

    height = capture.get(
        cv2.CAP_PROP_FRAME_HEIGHT
    )

    print("FPS:", fps)
    print("Total frames:", frames)
    print("Width:", width)
    print("Height:", height)

    if fps > 0:
        print("Estimated duration:", frames / fps)

    success, frame = capture.read()

    if success:
        print("Array shape:", frame.shape)
        print("Data type:", frame.dtype)

        cv2.imwrite(
            "output/first_frame.jpg",
            frame
        )

finally:
    capture.release()