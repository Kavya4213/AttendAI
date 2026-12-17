from pathlib import Path

from django.core.exceptions import ValidationError


MAX_VIDEO_SIZE = 50 * 1024 * 1024
MAX_IMAGE_SIZE = 10 * 1024 * 1024


def validate_video(file):

    if Path(file.name).suffix.lower() != ".mp4":
        raise ValidationError(
            "Only MP4 video files are allowed."
        )

    if not 0 < file.size <= MAX_VIDEO_SIZE:
        raise ValidationError(
            "Video files must be between 1 byte and 50 MB."
        )

    position = file.tell()

    try:
        file.seek(0)
        header = file.read(12)

    finally:
        file.seek(position)

    if len(header) < 12 or header[4:8] != b"ftyp":
        raise ValidationError(
            "The uploaded file does not have "
            "a supported MP4 container header."
        )


def validate_image(file):

    allowed_extensions = {
        ".jpg", ".jpeg", ".png"
    }

    if Path(file.name).suffix.lower() not in allowed_extensions:
        raise ValidationError(
            "Only JPG, JPEG and PNG images are allowed."
        )

    if not 0 < file.size <= MAX_IMAGE_SIZE:
        raise ValidationError(
            "Image files must be between 1 byte and 10 MB."
        )