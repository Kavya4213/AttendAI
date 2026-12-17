from enrollment_demo import load_volunteers

from suggestion_pipeline import (
    read_sightings,
    save_suggestions
)


def group_suggestions(suggestions):

    known = {}
    unknown = []

    for suggestion in suggestions:

        employee_id = suggestion["employee_id"]

        if employee_id == "Unknown":

            unknown.append(suggestion)
            continue

        if employee_id not in known:

            known[employee_id] = suggestion

        elif (
            suggestion["elapsed_seconds"]
            < known[employee_id]["elapsed_seconds"]
        ):

            known[employee_id] = suggestion

    result = list(known.values()) + unknown

    return sorted(
        result,
        key=lambda item: item["elapsed_seconds"]
    )


def main():

    volunteers = load_volunteers(
        "local_inputs/volunteers.csv"
    )

    suggestions = read_sightings(
        "local_inputs/mock_sightings.csv",
        volunteers
    )

    grouped = group_suggestions(suggestions)

    save_suggestions(
        grouped,
        "output/grouped_suggestions.csv"
    )

    print("Before grouping:", len(suggestions))
    print("After grouping:", len(grouped))


if __name__ == "__main__":
    main()