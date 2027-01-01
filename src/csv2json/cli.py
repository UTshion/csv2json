from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Iterator, List

from . import lang
from .converter import csv_to_jsonable
from .lang import L
from .progress import Progress


def build_parser() -> argparse.ArgumentParser:
    p = lang.Parser(
        prog="csv2json",
        description=L(
            "Convert a CSV file to JSON (array of objects).",
            "CSV ファイルを JSON（オブジェクトの配列）に変換します。",
        ),
    )
    p.add_argument(
        "input",
        nargs="?",
        default=None,
        help=L(
            "Input CSV filename (read from csv_files/). Omit with --all for batch.",
            "変換する CSV のファイル名（csv_files/ から読みます）。--all で一括変換するときは省略します",
        ),
    )
    p.add_argument(
        "-o",
        "--output",
        default=None,
        help=L(
            "Output path or directory (default: based on --format)",
            "出力先のパス（既定: 入力と同じ場所に、--format に合わせた拡張子で保存）",
        ),
    )
    p.add_argument(
        "--all",
        action="store_true",
        help=L(
            "Convert all CSV files in csv_files/ at once",
            "csv_files/ にあるすべての CSV をまとめて変換する",
        ),
    )
    p.add_argument(
        "--output-dir",
        default="output",
        help=L(
            "Output directory for batch mode (default: output)",
            "一括変換の出力先ディレクトリ（既定: output）",
        ),
    )
    p.add_argument(
        "--format",
        choices=["json", "jsonl", "txt"],
        default="json",
        help=L(
            "Output format for downstream tools (default: json)",
            "出力形式（既定: json）",
        ),
    )
    p.add_argument(
        "--encoding",
        default="utf-8",
        help=L(
            "Input CSV encoding (default: utf-8)",
            "入力 CSV の文字コード（既定: utf-8）",
        ),
    )
    p.add_argument(
        "--skip-rows",
        type=int,
        default=None,
        help=L(
            "Number of initial rows to skip before header (default: auto-detect)",
            "ヘッダー行の前に読み飛ばす行数（既定: 自動判定）",
        ),
    )
    p.add_argument(
        "--ensure-ascii",
        action="store_true",
        help=L(
            "Escape non-ASCII characters in JSON output",
            "JSON の中の ASCII 以外の文字をエスケープする",
        ),
    )
    p.add_argument(
        "--utf8-bom",
        action="store_true",
        help=L(
            "Write UTF-8 with BOM (helps some uploaders detect encoding)",
            "BOM 付き UTF-8 で書き出す（文字コードの自動判定が弱い環境向け）",
        ),
    )
    p.add_argument(
        "--indent",
        type=int,
        default=2,
        help=L(
            "JSON indent (default: 2)",
            "JSON のインデント（既定: 2）",
        ),
    )
    lang.add_option(p)
    return p


CSV_FILES_DIR = Path.cwd() / "csv_files"


class _CountedRows(list):
    """Rows that report to the progress bar as they are written."""

    def __init__(self, rows: List[Dict[str, Any]], progress: Progress) -> None:
        super().__init__(rows)
        self._progress = progress

    def __iter__(self) -> Iterator[Dict[str, Any]]:
        for row in super().__iter__():
            yield row
            self._progress.advance()


def _write_output(
    data: List[Dict[str, Any]],
    out_path: Path,
    fmt: str,
    *,
    ensure_ascii: bool = False,
    indent: int = 2,
    utf8_bom: bool = False,
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_encoding = "utf-8-sig" if utf8_bom else "utf-8"
    with out_path.open("w", encoding=out_encoding, newline="\n") as w:
        if fmt == "json":
            json.dump(data, w, ensure_ascii=ensure_ascii, indent=indent)
            w.write("\n")
        elif fmt == "jsonl":
            for obj in data:
                w.write(json.dumps(obj, ensure_ascii=ensure_ascii))
                w.write("\n")
        else:  # txt
            for i, obj in enumerate(data, start=1):
                w.write(f"## Row {i}\n")
                for k, v in obj.items():
                    w.write(f"{k}: {v}\n")
                w.write("\n")


def _convert_one(
    in_path: Path,
    out_path: Path,
    args: argparse.Namespace,
    progress: Progress,
    prefix: str = "",
) -> None:
    progress.turn(
        "reading",
        prefix + L(f"Reading {in_path.name}", f"{in_path.name} を読み込み中"),
        total=in_path.stat().st_size,
        in_bytes=True,
    )
    with in_path.open("r", encoding=args.encoding, newline="") as f:

        def on_rows() -> None:
            progress.done = f.buffer.tell()

        known = progress.active and f.seekable()  # a named pipe has no position
        data = csv_to_jsonable(
            f, skip_rows=args.skip_rows, on_rows=on_rows if known else None
        )

    progress.turn("writing", prefix + L(f"Writing {out_path.name}", f"{out_path.name} を書き出し中"), total=len(data))
    _write_output(
        _CountedRows(data, progress) if progress.active else data,
        out_path,
        args.format,
        ensure_ascii=args.ensure_ascii,
        indent=args.indent,
        utf8_bom=args.utf8_bom,
    )


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    lang.choose(argv, "CSV2JSON_LANG")
    args = build_parser().parse_args(argv)

    default_suffix = {
        "json": ".json",
        "jsonl": ".jsonl",
        "txt": ".txt",
    }[args.format]

    # 引数なしで csv_files に複数CSVがある場合: 一括変換 + BOM付きUTF-8 をデフォルト
    if args.input is None and not args.all and CSV_FILES_DIR.exists():
        csv_files = sorted(CSV_FILES_DIR.glob("*.csv"))
        if csv_files:
            args.all = True
            args.utf8_bom = True

    if args.all:
        # 一括変換: csv_files/ 内の全CSVを処理
        if not CSV_FILES_DIR.exists():
            raise SystemExit(
                L(f"Error: {CSV_FILES_DIR}/ not found.", f"エラー: {CSV_FILES_DIR}/ がありません。")
            )
        csv_files = sorted(CSV_FILES_DIR.glob("*.csv"))
        if not csv_files:
            raise SystemExit(
                L(f"Error: No CSV files in {CSV_FILES_DIR}/", f"エラー: {CSV_FILES_DIR}/ に CSV ファイルがありません。")
            )
        out_dir = Path(args.output_dir)
        with Progress("reading", L("Converting", "変換中")) as progress:
            for n, in_path in enumerate(csv_files, start=1):
                out_path = out_dir / in_path.with_suffix(default_suffix).name
                _convert_one(
                    in_path, out_path, args, progress, f"[{n}/{len(csv_files)}] "
                )
                progress.say(f"  {in_path.name} -> {out_path}")
        return 0

    # 単一ファイル変換
    input_str = args.input or "test.csv"
    input_path = Path(input_str)
    if input_path.parent == Path("."):
        in_path = CSV_FILES_DIR / input_path.name
    else:
        in_path = input_path

    if not in_path.exists():
        if input_path.parent == Path("."):
            raise SystemExit(
                L(
                    f"Error: {in_path} not found. Put CSV files in {CSV_FILES_DIR}/",
                    f"エラー: {in_path} がありません。CSV ファイルは {CSV_FILES_DIR}/ に置いてください。",
                )
            )
        raise SystemExit(L(f"Error: {in_path} not found.", f"エラー: {in_path} がありません。"))

    out_path = Path(args.output) if args.output else in_path.with_suffix(default_suffix)
    with Progress("reading", L("Converting", "変換中")) as progress:
        _convert_one(in_path, out_path, args, progress)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

