
import argparse
import csv
from pathlib import Path


def validate_video(video_path):

    path = Path(video_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"File not found: {path}"
        )

    if path.suffix.lower() != ".mp4":
        raise ValueError("Only MP4 files are accepted")

    return path


def main():

    parser = argparse.ArgumentParser(
        description="Validate an input video file"
    )

    parser.add_argument(
    "video",
    nargs="?",
    default="local_inputs/test.mp4"
    )

    args = parser.parse_args()

    try:
        path = validate_video(args.video)

        size = path.stat().st_size

        print("File name:", path.name)
        print("Absolute path:", path.resolve())
        print("Size in bytes:", size)

        output = Path("output")
        output.mkdir(exist_ok=True)

        with open(
            output / "video_info.csv",
            "w",
            newline=""
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "filename",
                "size_bytes",
                "extension"
            ])

            writer.writerow([
                path.name,
                size,
                path.suffix
            ])

        print("CSV successfully generated")

    except (ValueError, OSError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
