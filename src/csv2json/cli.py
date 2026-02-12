from __future__ import annotations

import argparse
import json
from pathlib import Path

from .converter import csv_to_jsonable


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="csv2json",
        description="Convert a CSV file to JSON (array of objects).",
    )
    p.add_argument(
        "input",
        nargs="?",
        default="test.csv",
        help="Input CSV filename (read from csv_files/; default: test.csv)",
    )
    p.add_argument(
        "-o",
        "--output",
        default=None,
        help="Output path (default: based on --format)",
    )
    p.add_argument(
        "--format",
        choices=["json", "jsonl", "txt"],
        default="json",
        help="Output format for downstream tools (default: json)",
    )
    p.add_argument(
        "--encoding",
        default="utf-8",
        help="Input CSV encoding (default: utf-8)",
    )
    p.add_argument(
        "--skip-rows",
        type=int,
        default=None,
        help="Number of initial rows to skip before header (default: auto-detect)",
    )
    p.add_argument(
        "--ensure-ascii",
        action="store_true",
        help="Escape non-ASCII characters in JSON output",
    )
    p.add_argument(
        "--utf8-bom",
        action="store_true",
        help="Write UTF-8 with BOM (helps some uploaders detect encoding)",
    )
    p.add_argument(
        "--indent",
        type=int,
        default=2,
        help="JSON indent (default: 2)",
    )
    return p


CSV_FILES_DIR = Path.cwd() / "csv_files"


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    input_path = Path(args.input)
    # 相対パス（ファイル名のみ）の場合は csv_files から参照
    if input_path.parent == Path("."):
        in_path = CSV_FILES_DIR / input_path.name
    else:
        in_path = input_path
    default_suffix = {
        "json": ".json",
        "jsonl": ".jsonl",
        "txt": ".txt",
    }[args.format]
    out_path = Path(args.output) if args.output else in_path.with_suffix(default_suffix)

    if not in_path.exists():
        if input_path.parent == Path("."):
            raise SystemExit(
                f"Error: {in_path} not found. Put CSV files in {CSV_FILES_DIR}/"
            )
        raise SystemExit(f"Error: {in_path} not found.")

    with in_path.open("r", encoding=args.encoding, newline="") as f:
        data = csv_to_jsonable(f, skip_rows=args.skip_rows)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_encoding = "utf-8-sig" if args.utf8_bom else "utf-8"
    with out_path.open("w", encoding=out_encoding, newline="\n") as w:
        if args.format == "json":
            json.dump(
                data,
                w,
                ensure_ascii=args.ensure_ascii,
                indent=args.indent,
            )
            w.write("\n")
        elif args.format == "jsonl":
            # One JSON object per line (often easier for KB importers)
            for obj in data:
                w.write(json.dumps(obj, ensure_ascii=args.ensure_ascii))
                w.write("\n")
        else:  # txt
            # Plain text representation to avoid "format mismatch" warnings.
            for i, obj in enumerate(data, start=1):
                w.write(f"## Row {i}\n")
                for k, v in obj.items():
                    w.write(f"{k}: {v}\n")
                w.write("\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

