#!/usr/bin/env python3
"""
compare4ordered_spec_sheet-derivedVSdownloadedDataSheet.py

Check primer data harvested from IDT spec sheets by OCR against the same data
taken from the IDT .xlsx download (via mine_idt_primer_download_simply.py).

Both inputs are tab-separated files with the columns:

    Sequence <tab> Name <tab> Comments

For every row of the OCR-derived file this script finds the matching row of the
downloaded-data file and checks four things:

    1. Sequence   exact match (case-insensitive, whitespace ignored)
    2. Name       exact match
    3. Length     the number in "20 nts" (or "135 bp")
    4. Tm         the number in "Tm= 53.0 °C" (compared to within --tm-tol)

Anything in Comments after the length / Tm part (free-text notes) is ignored.

How rows are paired up (OCR errors can corrupt the very fields you would
otherwise pair on, so this goes from strictest to loosest):
    a. identical sequence (and, if several rows share it, the same name)
    b. identical name
    c. identical name ignoring case / spaces / punctuation
    d. fuzzy: most similar sequence or name (see --fuzzy-cutoff)
Rows paired by (b)-(d) are reported with the method used, because the
mismatch you then see in the other fields is probably an OCR error.

Duplex oligos (IDT lists them as NAME_Sense and NAME_AntiSense, and the OCR
file has a single row "NAME" with a "135 bp" comment and no Tm):
    * the OCR row is paired with the _Sense row (the sequence matches it)
    * the name is accepted if it equals the download name minus "_Sense"
    * "bp" is accepted in place of "nts"
    * a missing Tm in the OCR row is reported as n/a, not as a mismatch
The matching _AntiSense row is then not reported as "missing from OCR file".

Usage:
    python compare4ordered_spec_sheet-derivedVSdownloadedDataSheet.py OCR.tsv DOWNLOADED.tsv
    python compare4ordered_spec_sheet-derivedVSdownloadedDataSheet.py OCR.tsv DOWNLOADED.tsv -o report.tsv

Exit status: 0 if every OCR row fully agrees, 1 if there is any discrepancy.
"""

import argparse
import csv
import difflib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

OK, DIFF, NA = "OK", "DIFF", "n/a"


# --------------------------------------------------------------------------
# Reading
# --------------------------------------------------------------------------
@dataclass
class Primer:
    line_no: int
    sequence: str
    name: str
    comments: str
    length: Optional[int] = None
    length_unit: Optional[str] = None   # "nts" or "bp"
    tm: Optional[float] = None
    used: bool = False
    duplex_partner_consumed: bool = False
    notes: List[str] = field(default_factory=list)


LEN_RE = re.compile(r"(\d+)\s*(nts?|bp)\b", re.IGNORECASE)
TM_RE = re.compile(r"Tm\s*=\s*([0-9]+(?:\.[0-9]+)?)", re.IGNORECASE)


def parse_comments(comments: str):
    """Pull length, unit and Tm out of the start of the Comments field.

    Only the first two ';'-separated pieces are looked at, so free text further
    along (which may itself mention numbers) can never be mistaken for data.
    """
    pieces = [p.strip() for p in comments.split(";")]
    length = unit = tm = None
    if pieces:
        m = LEN_RE.search(pieces[0])
        if m:
            length, unit = int(m.group(1)), m.group(2).lower()
            unit = "nts" if unit.startswith("nt") else "bp"
    for piece in pieces[:2]:
        m = TM_RE.search(piece)
        if m:
            tm = float(m.group(1))
            break
    return length, unit, tm


def norm_seq(s: str) -> str:
    return re.sub(r"\s+", "", s).upper()


def norm_name_loose(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def read_tsv(path: Path) -> List[Primer]:
    primers = []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)
        for line_no, row in enumerate(reader, start=1):
            if not row or not any(c.strip() for c in row):
                continue
            if line_no == 1 and row[0].strip().lower() == "sequence":
                continue  # header
            if len(row) < 2:
                print(f"WARNING: {path.name} line {line_no} has fewer than 2 columns; skipped",
                      file=sys.stderr)
                continue
            seq = norm_seq(row[0])
            name = row[1].strip()
            comments = "\t".join(row[2:]).strip()   # tolerate stray tabs in comments
            p = Primer(line_no, seq, name, comments)
            p.length, p.length_unit, p.tm = parse_comments(comments)
            primers.append(p)
    return primers


# --------------------------------------------------------------------------
# Pairing OCR rows with downloaded rows
# --------------------------------------------------------------------------
def names_equivalent(ocr_name: str, dl_name: str) -> bool:
    """Exact name match, allowing the duplex _Sense suffix on the download side."""
    if ocr_name == dl_name:
        return True
    return bool(re.fullmatch(re.escape(ocr_name) + r"_Sense", dl_name))


def pair_rows(ocr: List[Primer], dl: List[Primer], fuzzy_cutoff: float):
    """Return dict: id(ocr primer) -> (download primer or None, method string)."""
    pairing = {}

    def free(cands):
        return [c for c in cands if not c.used]

    def take(o, d, method):
        d.used = True
        pairing[id(o)] = (d, method)

    # Pass a: identical sequence
    by_seq = {}
    for d in dl:
        by_seq.setdefault(d.sequence, []).append(d)
    for o in ocr:
        cands = free(by_seq.get(o.sequence, []))
        if not cands:
            continue
        same_name = [c for c in cands if names_equivalent(o.name, c.name)]
        take(o, (same_name or cands)[0], "sequence")

    # Pass b: identical name   /  c: loosely identical name
    for label, keyfn in (("name", lambda p: p.name),
                         ("name (ignoring case/punctuation)", lambda p: norm_name_loose(p.name))):
        index = {}
        for d in dl:
            index.setdefault(keyfn(d), []).append(d)
            if label == "name":   # also let the duplex _Sense row be found by its base name
                if d.name.endswith("_Sense"):
                    index.setdefault(d.name[:-len("_Sense")], []).append(d)
            else:
                if d.name.endswith("_Sense"):
                    index.setdefault(norm_name_loose(d.name[:-len("_Sense")]), []).append(d)
        for o in ocr:
            if id(o) in pairing:
                continue
            cands = free(index.get(keyfn(o), []))
            if cands:
                take(o, cands[0], label)

    # Pass d: fuzzy
    for o in ocr:
        if id(o) in pairing:
            continue
        best, best_score, best_why = None, 0.0, ""
        for d in free(dl):
            s_seq = difflib.SequenceMatcher(None, o.sequence, d.sequence).ratio()
            s_name = difflib.SequenceMatcher(None, norm_name_loose(o.name),
                                             norm_name_loose(d.name)).ratio()
            if s_seq >= s_name:
                score, why = s_seq, f"similar sequence {s_seq:.0%}"
            else:
                score, why = s_name, f"similar name {s_name:.0%}"
            if score > best_score:
                best, best_score, best_why = d, score, why
        if best is not None and best_score >= fuzzy_cutoff:
            take(o, best, "fuzzy: " + best_why)
        else:
            pairing[id(o)] = (None, "")
    return pairing


# --------------------------------------------------------------------------
# Field checks
# --------------------------------------------------------------------------
def describe_seq_diff(a: str, b: str) -> str:
    """Short human description of how two sequences differ."""
    if len(a) != len(b):
        head = f"length {len(a)} vs {len(b)}"
    else:
        head = f"{sum(x != y for x, y in zip(a, b))} substitution(s)"
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    bits = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        bits.append(f"pos {i1 + 1}: OCR '{a[i1:i2]}' vs download '{b[j1:j2]}'")
        if len(bits) == 6:
            bits.append("...")
            break
    return head + ("; " + "; ".join(bits) if bits else "")


@dataclass
class Result:
    ocr: Primer
    dl: Optional[Primer]
    method: str
    seq: str = NA
    name: str = NA
    length: str = NA
    tm: str = NA
    details: List[str] = field(default_factory=list)

    @property
    def all_ok(self):
        return self.dl is not None and all(x in (OK, NA) for x in (self.seq, self.name, self.length, self.tm))


def check_pair(o: Primer, d: Optional[Primer], method: str, tm_tol: float) -> Result:
    r = Result(o, d, method)
    if d is None:
        r.seq = r.name = r.length = r.tm = DIFF
        r.details.append("no matching row found in downloaded-data file")
        return r

    # sequence
    if o.sequence == d.sequence:
        r.seq = OK
    else:
        r.seq = DIFF
        r.details.append("sequence: " + describe_seq_diff(o.sequence, d.sequence))

    # name
    if o.name == d.name:
        r.name = OK
    elif names_equivalent(o.name, d.name):
        r.name = OK
        r.details.append(f"name: OK (download calls it '{d.name}'; duplex _Sense row)")
    else:
        r.name = DIFF
        r.details.append(f"name: OCR '{o.name}' vs download '{d.name}'")

    # length
    if o.length is None:
        r.length = DIFF
        r.details.append(f"length: could not read a length from OCR comments '{o.comments[:40]}'")
    elif d.length is None:
        r.length = DIFF
        r.details.append("length: could not read a length from downloaded-data comments")
    elif o.length == d.length:
        r.length = OK
        if o.length_unit != d.length_unit:
            r.details.append(f"length: {o.length} agrees (OCR unit '{o.length_unit}', "
                             f"download unit '{d.length_unit}' - accepted)")
    else:
        r.length = DIFF
        r.details.append(f"length: OCR {o.length} vs download {d.length}")

    # Tm
    if o.tm is None and o.length_unit == "bp":
        r.tm = NA
        r.details.append("Tm: not in OCR comments for this duplex oligo (not checked)"
                         + (f"; download has {d.tm:.1f}" if d.tm is not None else ""))
    elif o.tm is None:
        r.tm = DIFF
        r.details.append("Tm: could not read a Tm from OCR comments")
    elif d.tm is None:
        r.tm = DIFF
        r.details.append("Tm: could not read a Tm from downloaded-data comments")
    elif abs(o.tm - d.tm) <= tm_tol:
        r.tm = OK
    else:
        r.tm = DIFF
        r.details.append(f"Tm: OCR {o.tm:.1f} vs download {d.tm:.1f}")

    if method.startswith(("name", "fuzzy")):
        r.details.insert(0, f"paired by {method}, not by identical sequence")
    return r


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Compare OCR-derived primer .tsv with .tsv derived from the IDT .xlsx download")
    ap.add_argument("ocr_tsv", type=Path, help="OCR-derived .tsv (the data being checked)")
    ap.add_argument("downloaded_tsv", type=Path,
                    help=".tsv made from the IDT .xlsx download (treated as the ground truth)")
    ap.add_argument("-o", "--output", type=Path, default=None,
                    help="also write a per-primer report as a .tsv file")
    ap.add_argument("--tm-tol", type=float, default=0.05,
                    help="Tm values closer than this count as equal (default 0.05 °C)")
    ap.add_argument("--fuzzy-cutoff", type=float, default=0.80,
                    help="minimum similarity (0-1) to pair rows by fuzzy match (default 0.80)")
    args = ap.parse_args()

    ocr = read_tsv(args.ocr_tsv)
    dl = read_tsv(args.downloaded_tsv)
    pairing = pair_rows(ocr, dl, args.fuzzy_cutoff)
    results = [check_pair(o, *pairing[id(o)], args.tm_tol) for o in ocr]

    # Duplex bookkeeping: an unpaired "<name>_AntiSense" row whose "<name>_Sense"
    # was paired is the other half of a duplex, not a primer missing from the OCR file.
    paired_sense_bases = {r.dl.name[:-len("_Sense")] for r in results
                          if r.dl is not None and r.dl.name.endswith("_Sense")}
    dl_only, duplex_halves = [], []
    for d in dl:
        if d.used:
            continue
        if d.name.endswith("_AntiSense") and d.name[:-len("_AntiSense")] in paired_sense_bases:
            duplex_halves.append(d)
        else:
            dl_only.append(d)

    # ---- console report ----
    w = max([len(r.ocr.name) for r in results] + [10])
    print(f"OCR file       : {args.ocr_tsv}  ({len(ocr)} primers)")
    print(f"Downloaded file: {args.downloaded_tsv}  ({len(dl)} primers)\n")
    print(f"{'OCR name':<{w}}  {'Seq':<4} {'Name':<4} {'Len':<4} {'Tm':<4}  Paired by")
    print("-" * (w + 40))
    for r in results:
        print(f"{r.ocr.name:<{w}}  {r.seq:<4} {r.name:<4} {r.length:<4} {r.tm:<4}  {r.method or '-'}")

    problems = [r for r in results if not r.all_ok]
    notes_only = [r for r in results if r.all_ok and r.details]

    if problems:
        print("\n=== DISCREPANCIES ===")
        for r in problems:
            print(f"\n{r.ocr.name}   (OCR line {r.ocr.line_no}"
                  + (f", download line {r.dl.line_no}" if r.dl else "") + ")")
            for line in r.details:
                print("   - " + line)
    if notes_only:
        print("\n=== NOTES (no discrepancy) ===")
        for r in notes_only:
            print(f"\n{r.ocr.name}")
            for line in r.details:
                print("   - " + line)
    if dl_only:
        print("\n=== In downloaded-data file but not matched to any OCR row ===")
        for d in dl_only:
            print(f"   - {d.name}  ({d.sequence[:30]}{'...' if len(d.sequence) > 30 else ''})")
    if duplex_halves:
        print("\n=== Other strand of duplex oligos (covered by the _Sense comparison) ===")
        for d in duplex_halves:
            print(f"   - {d.name}")

    n = len(results)
    def count_ok(attr):
        return sum(getattr(r, attr) in (OK, NA) for r in results)
    print("\n=== SUMMARY ===")
    print(f"OCR rows checked          : {n}")
    print(f"Sequence agrees           : {count_ok('seq')}/{n}")
    print(f"Name agrees               : {count_ok('name')}/{n}")
    print(f"Length agrees             : {count_ok('length')}/{n}")
    print(f"Tm agrees (or n/a)        : {count_ok('tm')}/{n}")
    print(f"Rows with NO discrepancy  : {sum(r.all_ok for r in results)}/{n}")
    print(f"Downloaded rows w/o OCR   : {len(dl_only)}")

    # ---- optional report file ----
    if args.output:
        with open(args.output, "w", encoding="utf-8", newline="") as fh:
            wr = csv.writer(fh, delimiter="\t", lineterminator="\n")
            wr.writerow(["OCR_name", "Sequence", "Name", "Length", "Tm", "Paired_by",
                         "OCR_line", "Download_line", "Details"])
            for r in results:
                wr.writerow([r.ocr.name, r.seq, r.name, r.length, r.tm, r.method,
                             r.ocr.line_no, r.dl.line_no if r.dl else "", " | ".join(r.details)])
            for d in dl_only:
                wr.writerow([d.name, "", "", "", "", "download only", "", d.line_no,
                             "in downloaded-data file but not matched to any OCR row"])
        print(f"\nReport written to {args.output}")

    exit_status = 0 if all(r.all_ok for r in results) else 1
    try:
        get_ipython()          # defined only inside IPython/Jupyter
    except NameError:
        sys.exit(exit_status)  # normal command-line use: keep the exit status
    else:
        print(f"\n(Exit status would be {exit_status}: "
              f"{'all rows agree' if exit_status == 0 else 'discrepancies remain'})")


if __name__ == "__main__":
    main()
