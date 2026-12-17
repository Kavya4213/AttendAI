import csv
from pathlib import Path


def load_volunteers(path):

    volunteers = {}

    with open(path, newline="") as file:

        reader = csv.DictReader(file)

        for row in reader:

            employee_id = row["employee_id"]

            if employee_id in volunteers:
                raise ValueError("Duplicate employee ID")

            volunteers[employee_id] = row["name"]

    return volunteers


def main():

    path = Path("local_inputs/volunteers.csv")

    volunteers = load_volunteers(path)

    for employee_id, name in volunteers.items():
        print(employee_id, name)

    print("Total registered:", len(volunteers))


if __name__ == "__main__":
    main()