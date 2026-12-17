
import argparse
import csv
from pathlib import Path

from enrollment_demo import load_volunteers


def read_sightings(path, volunteers):

    suggestions = []

    with open(path, newline="") as file:

        reader = csv.DictReader(file)

        for row in reader:

            employee_id = row["employee_id"]

            name = volunteers.get(
                employee_id, "Unknown"
            )

            suggestions.append({
                "frame": int(row["frame"]),
                "elapsed_seconds": float(
                    row["elapsed_seconds"]
                ),
                "employee_id": (
                    employee_id
                    if employee_id in volunteers
                    else "Unknown"
                ),
                "name": name,
                "status": "Pending"
            })

    return suggestions


def save_suggestions(suggestions, path):

    path = Path(path)
    path.parent.mkdir(
        parents=True, exist_ok=True
    )

    with open(path, "w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "frame",
                "elapsed_seconds",
                "employee_id",
                "name",
                "status"
            ]
        )

        writer.writeheader()
        writer.writerows(suggestions)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("sightings", type=Path)

    args = parser.parse_args()

    volunteers = load_volunteers(
        "local_inputs/volunteers.csv"
    )

    suggestions = read_sightings(
        args.sightings,
        volunteers
    )

    save_suggestions(
        suggestions,
        "output/suggestions.csv"
    )

    print("Suggestions:", len(suggestions))
    print("Saved output/suggestions.csv")


if __name__ == "__main__":
    main()
