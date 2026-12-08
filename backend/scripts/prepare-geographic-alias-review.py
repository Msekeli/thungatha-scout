import argparse
import csv
from pathlib import Path

FIELDS = [
    "geoname_id",
    "alias_name",
    "language_code",
    "is_preferred",
    "is_short",
    "is_colloquial",
    "is_historic",
    "review_status",
    "auto_resolvable",
]


def approved_ids(path: Path) -> set[str]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        return {
            row["geoname_id"]
            for row in csv.DictReader(source)
            if row.get("review_status") == "approved"
            and row.get("category") == "populated_place"
        }


def write_candidates(source_path: Path, places_path: Path, output_path: Path) -> int:
    ids = approved_ids(places_path)
    count = 0
    with source_path.open(encoding="utf-8", newline="") as source:
        with output_path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=FIELDS)
            writer.writeheader()
            for line in source:
                fields = line.rstrip("\n").split("\t")
                if len(fields) < 8 or fields[1] not in ids:
                    continue
                language, alias = fields[2], fields[3].strip()
                colloquial, historic = fields[6], fields[7]
                if not alias or colloquial == "1" or historic == "1":
                    continue
                if language not in ("", "en"):
                    continue
                writer.writerow(
                    {
                        "geoname_id": fields[1],
                        "alias_name": alias,
                        "language_code": language,
                        "is_preferred": fields[4],
                        "is_short": fields[5],
                        "is_colloquial": colloquial,
                        "is_historic": historic,
                        "review_status": "pending",
                        "auto_resolvable": "false",
                    }
                )
                count += 1
    return count


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("alternate_names", type=Path)
    parser.add_argument("approved_places", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(
        f"Wrote {write_candidates(args.alternate_names, args.approved_places, args.output)} pending alias candidates."
    )


if __name__ == "__main__":
    main()
