"""The executive deliverables must disclose how weakly the uplift ranking validates.

`uplift_validation` shows the contact-uplift ranking is not significant (Qini permutation
p-value above 5%), and the README says the expected-incremental-profit figure rests on it.
The committed PDF report, deck and workbook still presented the TRY figure as material and
the model controls as passed without that caveat. These checks read the files with the
standard library (the report uses Helvetica, so its text is plain in the page streams).
"""

from __future__ import annotations

import base64
import binascii
import json
import re
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = json.loads((ROOT / "artifacts/results/executive_summary.json").read_text())
P_VALUE = f"{SUMMARY['uplift_qini_permutation_p_value']:.3f}"


def _pdf_page_texts() -> list[str]:
    data = (ROOT / "report/Aurelia_Bank_SME_Relationship_Sales_Executive_Report.pdf").read_bytes()
    texts = []
    for match in re.finditer(rb"stream\r?\n(.*?)\s*endstream", data, re.S):
        raw = match.group(1)
        try:
            if raw.rstrip().endswith(b"~>"):  # ReportLab wraps Flate data in ASCII85
                raw = base64.a85decode(raw.strip().removeprefix(b"<~").removesuffix(b"~>"))
            stream = zlib.decompress(raw)
        except (zlib.error, ValueError, binascii.Error):
            continue
        strings = re.findall(rb"\(((?:[^()\\]|\\.)*)\)\s*Tj", stream)
        if strings:
            texts.append(" ".join(s.decode("latin-1") for s in strings))
    return texts


def test_report_discloses_uplift_validation() -> None:
    pages = [text for text in _pdf_page_texts() if "incremental" in text.lower()]
    joined = " ".join(pages)
    assert SUMMARY["uplift_qini_permutation_p_value"] > 0.05
    assert joined.count(P_VALUE) >= 2, "report must quote the Qini permutation p-value"
    assert "not significant at 5%" in joined
    assert "Commercial value is material" not in joined


def _zip_text(path: Path, member_pattern: str) -> str:
    with zipfile.ZipFile(path) as archive:
        return " ".join(
            archive.read(name).decode("utf-8")
            for name in archive.namelist()
            if re.fullmatch(member_pattern, name)
        )


def test_deck_discloses_uplift_validation() -> None:
    deck = ROOT / "presentation/Aurelia_Bank_SME_Relationship_Sales_Executive_Deck_EN.pptx"
    assert f"Qini p = {P_VALUE}" in _zip_text(deck, r"ppt/slides/slide2\.xml")
    assert f"Qini p = {P_VALUE}" in _zip_text(deck, r"ppt/slides/slide7\.xml")


def test_workbook_discloses_uplift_validation() -> None:
    workbook = ROOT / "excel/Aurelia_Bank_SME_Relationship_Sales_Workbench.xlsx"
    assert f"Qini permutation p = {P_VALUE}" in _zip_text(workbook, r"xl/worksheets/sheet\d+\.xml")
