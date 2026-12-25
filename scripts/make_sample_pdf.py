"""Generate a realistic, anonymized LIC New Endowment Plan (914) schedule PDF
using pure Python (no external PDF library required) for Document AI smoke testing.
"""

from __future__ import annotations

from pathlib import Path


def _escape_pdf_text(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(lines: list[tuple[str, int, int, int]]) -> bytes:
    """Create a valid single-page PDF with Helvetica text at (x, y) positions.

    lines: list of (text, font_size, x, y_from_bottom)
    """
    stream_parts = ["BT"]
    for text, size, x, y in lines:
        stream_parts.append(f"/F1 {size} Tf")
        stream_parts.append(f"1 0 0 1 {x} {y} Tm")
        stream_parts.append(f"({_escape_pdf_text(text)}) Tj")
    stream_parts.append("ET")
    stream = "\n".join(stream_parts).encode("latin-1", errors="replace")

    objs: list[bytes] = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        f"5 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("ascii")
        + stream
        + b"\nendstream\nendobj\n",
    ]

    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(buf))
        buf.extend(obj)

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    buf.extend(
        (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(buf)


def main() -> Path:
    out_dir = Path("smoke_out")
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "sample_lic_endowment_914.pdf"

    rows = [
        ("LIFE INSURANCE CORPORATION OF INDIA", 15, 130, 790),
        ("POLICY SCHEDULE - ANONYMIZED SAMPLE FOR TESTING", 11, 135, 770),
        ("--------------------------------------------------------------------------------", 10, 40, 750),
        ("Policy Number:          999000123", 10, 45, 725),
        ("Branch Code:            704 (Sample Branch, Kochi)", 10, 45, 707),
        ("Plan Name:              LIC's New Endowment Plan", 10, 45, 689),
        ("Plan Number & Table:    914 (With Profits / Participating Endowment)", 10, 45, 671),
        ("Name of Life Assured:   ANONYMOUS POLICYHOLDER", 10, 45, 653),
        ("Date of Commencement:   15/12/2016", 10, 45, 635),
        ("Date of Maturity:       15/12/2036", 10, 45, 617),
        ("Date of Last Premium:   15/12/2035", 10, 45, 599),
        ("--------------------------------------------------------------------------------", 10, 40, 579),
        ("BENEFIT & PREMIUM SUMMARY", 11, 45, 558),
        ("Basic Sum Assured:      Rs. 10,00,000.00", 10, 45, 535),
        ("Policy Term:            20 Years", 10, 45, 517),
        ("Premium Paying Term:    20 Years", 10, 45, 499),
        ("Mode / Frequency:       Yearly (Annual)", 10, 45, 481),
        ("Installment Premium:    Rs. 50,000.00 (base premium, excl. GST)", 10, 45, 463),
        ("Completed Policy Years: 10 Years (10 annual premiums paid)", 10, 45, 445),
        ("Guaranteed Additions:   Rs. 0.00 (Not Applicable)", 10, 45, 427),
        ("Vested Simple Rev. Bonus (as of 15/12/2026): Rs. 4,00,000.00", 10, 45, 409),
        ("Estimated Surrender Value (from statement):  Rs. 3,50,000.00", 10, 45, 391),
        ("--------------------------------------------------------------------------------", 10, 40, 369),
        ("POLICY TYPE & CLAUSE NOTES", 11, 45, 348),
        ("1. This is a Participating (With-Profits) Endowment Assurance Plan.", 9, 45, 326),
        ("2. Simple Reversionary Bonuses are declared annually and vest on maturity/claim.", 9, 45, 310),
        ("3. Final Additional Bonus (FAB) may be payable only on maturity or death claim", 9, 45, 294),
        ("   after minimum term conditions are met; future bonuses are NOT guaranteed.", 9, 45, 279),
        ("4. Guaranteed Additions: None. Paid-up value applies after 2 full years of premium.", 9, 45, 263),
        ("5. Loan and surrender benefits are available subject to insurer surrender factors.", 9, 45, 247),
        ("--------------------------------------------------------------------------------", 10, 40, 224),
        ("NOTE: Synthetic anonymized fixture created for Policy X-ray Day-1 Document AI", 8, 45, 200),
        ("smoke testing. Replace with a real policy PDF/photo to validate scanned layouts.", 8, 45, 186),
    ]

    pdf_bytes = build_pdf(rows)
    out_path.write_bytes(pdf_bytes)
    print(f"Wrote {out_path} ({len(pdf_bytes)} bytes)")
    return out_path


if __name__ == "__main__":
    main()
