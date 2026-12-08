import argparse
from pathlib import Path

from scout.persistence.geographic_reference_import import import_reference


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    accepted, rejected = import_reference(args.csv_path, args.version)
    print(f"Imported {accepted} approved locations; rejected {rejected} rows.")


if __name__ == "__main__":
    main()
