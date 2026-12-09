
import pandas as pd


EXPORT_COLUMNS = [
    "case_id",
    "scenario_type",
    "title",
    "preconditions",
    "steps",
    "test_data",
    "expected_result",
    "priority",
]


def create_export_dataframe(cases):
    """Convert test cases into a clean exportable DataFrame."""
    rows = []

    for case in cases:
        row = {
            column: case.get(column, "")
            for column in EXPORT_COLUMNS
        }

        steps = row["steps"]

        if isinstance(steps, list):
            row["steps"] = "\n".join(
                f"{index}. {step}"
                for index, step in enumerate(steps, start=1)
            )

        rows.append(row)

    return pd.DataFrame(rows, columns=EXPORT_COLUMNS)


def export_csv(cases):
    """Return CSV content encoded as UTF-8 with a BOM."""
    dataframe = create_export_dataframe(cases)
    return dataframe.to_csv(index=False).encode("utf-8-sig")
