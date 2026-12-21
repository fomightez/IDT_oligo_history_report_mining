#!/usr/bin/env python3
"""
Extract name, sequence, number of bases, Tm (and a few other values) for oligos from the
"Oligo History" .xlsx that can be downloaded from IDT, and write them as a .csv that has the
SAME columns, in the SAME order, as the .csv written by idt_primer_spec_sheet_ocr.py.
That way the output can go straight into the same later steps (merging with the primer list)
as the output of the OCR script.

No OCR is involved, so none of the OCR checking / retrying happens here. Columns that only make
sense for scanned spec sheets are filled with 'NA'.

Setup:
    pip install openpyxl

Usage:
    python idt_primer_download_miner.py OligoHistory.xlsx                # writes OligoHistory.csv
    python idt_primer_download_miner.py OligoHistory.xlsx -o primers.csv

Where each output column comes from
-----------------------------------
    file            name of the .xlsx file (takes the place of the PDF name)
    page            NA   (no pages in a download)
    sheet_on_page   NA
    name            xlsx 'SequenceName'
    name_check      STATUS_VALUE (see SETTINGS)
    name_fix        NA
    sequence        xlsx 'Sequence'  (modified oligos keep IDT's /56-FAM/.../ZEN/.../3IABkFQ/ notation,
                    just like the OCR script's output)
    bases_reported  xlsx 'OligoLength'
    bases_counted   NA
    tm_c            xlsx 'TM'
    folding_tm_c    NA   (not in the download)
    mw_sheet        xlsx 'CalcMW'   (the calculated molecular weight IDT prints on the spec sheet)
    mw_calc         NA
    mw_check        NA
    ext_sheet       xlsx 'ExtCoeff'
    ext_calc        NA
    ext_check       NA
    check           STATUS_VALUE (see SETTINGS)
    fix             NA
    text_fixes      NA

Rows in the download without a sequence (for example the "Annealing Fee" line IDT adds for each duplex
oligo) are skipped, and a note is printed for each. A duplex oligo's two strands each have their own
row in the download ('<name>_Sense' and '<name>_AntiSense'); both are written, under those names.
"""
import argparse
import csv
import sys
from pathlib import Path

from openpyxl import load_workbook

# ================================================================ SETTINGS
# Value written to the two status columns, 'check' and 'name_check'. The OCR script puts things like
# 'OK' / 'REVIEW' / 'SUSPECT_BRACKET' there. Nothing was OCR'd here, so there is nothing to review.
#   'OK'  -> downloaded data is treated as fine, so later steps don't flag it for review (default)
#   'NA'  -> consistent with the other unused columns
STATUS_VALUE = 'OK'

# Value for every column that does not apply to a download.
NOT_APPLICABLE = 'NA'
# ====================================================================================

# Same columns, same order, as idt_primer_spec_sheet_ocr.py
FIELDS = ["file", "page", "sheet_on_page", "name", "name_check", "name_fix", "sequence", "bases_reported",
          "bases_counted", "tm_c", "folding_tm_c", "mw_sheet", "mw_calc", "mw_check", "ext_sheet",
          "ext_calc", "ext_check", "check", "fix", "text_fixes"]

# Column headers in the IDT download
COL_NAME, COL_SEQ, COL_LEN = "SequenceName", "Sequence", "OligoLength"
COL_TM, COL_MW, COL_EXT = "TM", "CalcMW", "ExtCoeff"
REQUIRED = (COL_NAME, COL_SEQ, COL_LEN, COL_TM, COL_MW, COL_EXT)


def text(value):
    """Cell value as a stripped string ('' for an empty cell)."""
    return "" if value is None else str(value).strip()


def to_number(value, as_int=False):
    """Convert a cell to float (or int). The download stores many numbers as text, and large extinction
    coefficients as e.g. '1.3004e+006'. Returns None if the cell is empty or not a number."""
    s = text(value).replace(",", "")
    if not s:
        return None
    try:
        x = float(s)
    except ValueError:
        return None
    return int(round(x)) if as_int else x


def or_na(value):
    return NOT_APPLICABLE if value is None else value


def main():
    ap = argparse.ArgumentParser(
        description="Turn an IDT OligoHistory .xlsx into a .csv laid out like the output of "
                    "idt_primer_spec_sheet_ocr.py")
    ap.add_argument("xlsx", type=Path, help="IDT OligoHistory .xlsx download")
    ap.add_argument("-o", "--output", type=Path, default=None,
                    help="output .csv (default: same name as the input, with a .csv extension)")
    args = ap.parse_args()

    out = args.output or args.xlsx.with_suffix(".csv")

    ws = load_workbook(args.xlsx, read_only=True, data_only=True).active
    rows_iter = ws.iter_rows(values_only=True)
    header = [text(h) for h in next(rows_iter)]
    missing = [c for c in REQUIRED if c not in header]
    if missing:
        sys.exit(f"ERROR: column(s) not found in {args.xlsx.name}: {', '.join(missing)}")
    ix = {c: header.index(c) for c in REQUIRED}

    rows = []
    for n, r in enumerate(rows_iter, start=1):
        name, seq = text(r[ix[COL_NAME]]), text(r[ix[COL_SEQ]])
        if not seq:
            if name:
                print(f"skipped (no sequence): {name}")
            continue
        row = {f: NOT_APPLICABLE for f in FIELDS}
        row.update({
            "file": args.xlsx.name,
            "name": name,
            "name_check": STATUS_VALUE,
            "sequence": seq,
            "bases_reported": or_na(to_number(r[ix[COL_LEN]], as_int=True)),
            "tm_c": or_na(to_number(r[ix[COL_TM]])),
            "mw_sheet": or_na(to_number(r[ix[COL_MW]])),
            "ext_sheet": or_na(to_number(r[ix[COL_EXT]], as_int=True)),
            "check": STATUS_VALUE,
        })
        rows.append(row)
        print(f"{row['name']} | {row['bases_reported']} bases | Tm {row['tm_c']}", flush=True)

    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"\nWrote {len(rows)} rows to {out}")


if __name__ == "__main__":
    main()
