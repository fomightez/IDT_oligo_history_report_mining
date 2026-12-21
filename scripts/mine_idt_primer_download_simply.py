#!/usr/bin/env python3
"""
mine_idt_primer_download_simply.py

Convert an IDT "Oligo History" .xlsx download into a tab-separated .tsv with
the columns:

    Sequence <tab> Name <tab> Comments

where Comments looks like:  "20 nts; Tm= 53.0 °C"

Usage:
    python mine_idt_primer_download_simply.py OligoHistory.xlsx
    python mine_idt_primer_download_simply.py OligoHistory.xlsx -o primers.tsv

If -o is not given, the output is written next to the input file with the
extension changed to .tsv.

Requires: openpyxl   (pip install openpyxl)
"""

import argparse
import csv
import sys
from pathlib import Path

from openpyxl import load_workbook

# Header names as they appear in the IDT download
COL_NAME = "SequenceName"
COL_SEQ = "Sequence"
COL_LEN = "OligoLength"
COL_TM = "TM"


def clean(value):
    """Return a stripped string for a cell value ('' for empty cells)."""
    return "" if value is None else str(value).strip()


def format_comment(length, tm):
    """Build the comment string, e.g. '20 nts; Tm= 53.0 °C'."""
    parts = []
    if length:
        parts.append(f"{int(float(length))} nts")
    if tm:
        parts.append(f"Tm= {float(tm):.1f} °C")
    return "; ".join(parts)


def main():
    parser = argparse.ArgumentParser(
        description="Turn an IDT OligoHistory .xlsx into a Sequence/Name/Comments .tsv"
    )
    parser.add_argument("xlsx", type=Path, help="IDT OligoHistory .xlsx file")
    parser.add_argument(
        "-o", "--output", type=Path, default=None,
        help="output .tsv path (default: same name as input, with .tsv extension)",
    )
    args = parser.parse_args()

    out_path = args.output or args.xlsx.with_suffix(".tsv")

    wb = load_workbook(args.xlsx, read_only=True, data_only=True)
    ws = wb.active
    rows = ws.iter_rows(values_only=True)

    header = [clean(h) for h in next(rows)]
    missing = [c for c in (COL_NAME, COL_SEQ, COL_LEN, COL_TM) if c not in header]
    if missing:
        sys.exit(f"ERROR: expected column(s) not found in {args.xlsx}: {', '.join(missing)}")
    idx = {name: header.index(name) for name in (COL_NAME, COL_SEQ, COL_LEN, COL_TM)}

    n_written = 0
    n_skipped = 0
    with open(out_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, delimiter="\t", lineterminator="\n")
        writer.writerow(["Sequence", "Name", "Comments"])
        for row in rows:
            seq = clean(row[idx[COL_SEQ]])
            name = clean(row[idx[COL_NAME]])
            if not seq:
                # e.g. "Annealing Fee" lines for duplex oligos have no sequence
                if name:
                    print(f"Skipping row with no sequence: {name}", file=sys.stderr)
                n_skipped += 1
                continue
            comment = format_comment(clean(row[idx[COL_LEN]]), clean(row[idx[COL_TM]]))
            writer.writerow([seq, name, comment])
            n_written += 1

    print(f"Wrote {n_written} primers to {out_path} ({n_skipped} rows skipped)")


if __name__ == "__main__":
    main()
