import argparse
from pathlib import Path

from scout.persistence.geographic_reference_import import import_reference


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--aliases", type=Path)
    args = parser.parse_args()
    counts = import_reference(args.csv_path, args.version, args.aliases)
    print(
        f"Imported locations={counts[0]} rejected={counts[1]} "
        f"aliases={counts[2]} alias_rejected={counts[3]}"
    )


if __name__ == "__main__":
    main()
