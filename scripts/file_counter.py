def count_videos(files):

    video_count = 0

    for filename in files:

        if filename.lower().endswith(".mp4"):
            print("Valid video:", filename)
            video_count += 1

        else:
            print("Skipped:", filename)

    return video_count


def main():

    files = [
        "office_morning.mp4",
        "office_evening.mp4",
        "entrance.mp4",
        "employee_photo.jpg",
        "notes.txt",
        "parking.MP4"
    ]

    print("CCTV Attendance System")
    print("----------------------")

    total_videos = count_videos(files)

    print("----------------------")
    print("Total files:", len(files))
    print("Total videos:", total_videos)
    print("Skipped files:", len(files) - total_videos)


if __name__ == "__main__":
    main()