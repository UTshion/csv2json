from __future__ import annotations

import csv
from typing import Any, Callable, Dict, List, Optional, TextIO


def csv_to_jsonable(
    fp: TextIO,
    *,
    skip_rows: Optional[int] = None,
    dialect: str = "excel",
    on_rows: Optional[Callable[[], None]] = None,
) -> List[Dict[str, Any]]:
    """
    Convert CSV (with header row) to JSON-serializable list[dict].

    - `skip_rows`: number of initial rows to ignore. If None, auto-detect header row.
    - Handles quoted fields with embedded newlines.
    - `on_rows`: called every few hundred rows, e.g. to show progress.
    """
    # Auto-detect header row index for known variants of this CSV.
    if skip_rows is None:
        try:
            pos = fp.tell()
        except Exception:
            pos = None

        try:
            probe_reader = csv.reader(fp, dialect=dialect)
            probe_rows: List[List[str]] = []
            for _ in range(5):
                r = next(probe_reader, None)
                if r is None:
                    break
                probe_rows.append(r)

            header_idx = 0
            for i, r in enumerate(probe_rows):
                s = ",".join(r)
                if ("レッスン名" in s) or ("パート番号" in s):
                    header_idx = i
                    break

            skip_rows = header_idx
        finally:
            # Reset for the real parse
            try:
                if pos is not None:
                    fp.seek(pos)
                else:
                    fp.seek(0)
            except Exception:
                # If we can't seek, fall back to assuming first row is header.
                skip_rows = 0

    reader = csv.reader(fp, dialect=dialect)

    for _ in range(skip_rows):
        next(reader, None)

    header = next(reader, None)
    if not header:
        return []

    # Normalize header names (strip whitespace / remove UTF-8 BOM) and
    # drop empty header columns (this CSV can have trailing commas).
    normalized = []
    for i, h in enumerate(header):
        k = h.strip().lstrip("\ufeff")
        if k:
            normalized.append((i, k))
    if not normalized:
        return []

    rows: List[Dict[str, Any]] = []
    for n, row in enumerate(reader):
        if on_rows is not None and n % 256 == 0:
            on_rows()
        obj: Dict[str, Any] = {}
        for i, k in normalized:
            obj[k] = row[i] if i < len(row) else ""
        rows.append(obj)

    return rows

