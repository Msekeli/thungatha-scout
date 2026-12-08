import argparse
import csv
from pathlib import Path

FEATURE_CODES = {"PPL", "PPLA", "PPLA2", "PPLA3", "PPLC", "PPLF", "PPLL", "PPLX"}
FIELDS = ["geoname_id", "alias_name", "language_code"]


def populated_place_ids(path: Path) -> set[str]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        return {
            row["geoname_id"]
            for row in csv.DictReader(source)
            if row.get("feature_code") in FEATURE_CODES
        }


def write_aliases(source_path: Path, places_path: Path, output_path: Path) -> int:
    ids = populated_place_ids(places_path)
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
                if not alias or fields[6] == "1" or fields[7] == "1":
                    continue
                if language not in ("", "en"):
                    continue
                writer.writerow(
                    {
                        "geoname_id": fields[1],
                        "alias_name": alias,
                        "language_code": language,
                    }
                )
                count += 1
    return count


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("alternate_names", type=Path)
    parser.add_argument("populated_places", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(
        f"Wrote {write_aliases(args.alternate_names, args.populated_places, args.output)} aliases."
    )


if __name__ == "__main__":
    main()
