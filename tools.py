import csv
import re
from datetime import date
from pathlib import Path


REF = "kb/carc_rarc_reference.md"


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


class Tools:

    def __init__(self, root):

        self.root = Path(root)
        self.lines = {}

        # Load claim records and handle duplicates
        for row in read_csv(self.root / "data/denials.csv"):

            line_id = row["line_id"]

            if line_id in self.lines:
                if self.lines[line_id] != row:
                    raise ValueError("Duplicate line ID")

            self.lines[line_id] = row

        # Load payer names and aliases
        self.payers = {}

        for row in read_csv(self.root / "data/payers.csv"):

            names = [
                row["payer_name"],
                *row["aliases"].split("|")
            ]

            for name in names:

                key = name.strip().casefold()

                if key in self.payers:
                    if self.payers[key] != row:
                        raise ValueError("Ambiguous payer alias")

                self.payers[key] = row

        # Read the dataset reference date
        notes = (
            self.root / "data/README.md"
        ).read_text(encoding="utf-8")

        self.as_of = date.fromisoformat(
            re.search(
                r"As-of date: (\d{4}-\d{2}-\d{2})",
                notes
            )[1]
        )

        # Load CARC reference sections
        self.reference = (
            self.root / REF
        ).read_text(encoding="utf-8")

        self.codes = dict(
            re.findall(
                r"^### CARC (\d+)\s*\n(.*?)(?=^#{2,3} |\Z)",
                self.reference,
                re.M | re.S
            )
        )

    def claim(self, line_id):
        return self.lines[line_id]

    def payer(self, name):
        return self.payers[name.strip().casefold()]

    def policy(self, payer_id, dos):

        names = {
            "PYR-101": "bluebonnet_health_plan_v" + (
                "1" if dos < date(2026, 7, 1) else "2"
            ),
            "PYR-102": "gulf_coast_mutual_insurance",
            "PYR-103": "pinnacle_care_alliance"
        }

        path = "kb/payer_policies/" + names[payer_id] + ".md"

        content = (
            self.root / path
        ).read_text(encoding="utf-8")

        return path, content
