"""Regenerates the sample PDF documents in src/sample_data/sample_documents/
from the .txt files there (the .txt files are the source of truth - edit
those, then re-run this to refresh the PDFs).

Not an app dependency - only needed to run this script:
    pip install fpdf2
    python scripts/generate_sample_pdfs.py
"""

from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "src" / "sample_data" / "sample_documents"

TITLES = {
    "charter": "Project/Program Charter",
    "scope_plan": "Scope Management Plan",
    "schedule_plan": "Schedule Management Plan",
    "cost_plan": "Cost Management Plan",
    "lessons_learned": "Historical Lessons Learned Register",
    "opa": "Organizational Process Assets",
    "eef": "Enterprise Environmental Factors",
}

PROGRAM_NAME = "Checkout Modernization"


def build_pdf(title: str, body: str) -> FPDF:
    pdf = FPDF(format="Letter")
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 10, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if not body.lstrip().startswith("Program:"):
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(90, 90, 90)
        pdf.multi_cell(0, 6, f"Program: {PROGRAM_NAME}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_text_color(0, 0, 0)
    pdf.ln(6)

    for paragraph in body.strip().split("\n\n"):
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, paragraph.strip(), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(4)

    return pdf


def main() -> None:
    txt_files = sorted(SAMPLE_DIR.glob("*.txt"))
    if not txt_files:
        raise SystemExit(f"No .txt files found in {SAMPLE_DIR}")

    for txt_path in txt_files:
        key = txt_path.stem
        title = TITLES.get(key, key.replace("_", " ").title())
        body = txt_path.read_text()

        pdf = build_pdf(title, body)
        pdf_path = txt_path.with_suffix(".pdf")
        pdf.output(str(pdf_path))
        print(f"wrote {pdf_path.relative_to(SAMPLE_DIR.parent.parent.parent)}")


if __name__ == "__main__":
    main()
