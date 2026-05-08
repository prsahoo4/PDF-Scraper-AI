import logging
from pathlib import Path
from tqdm import tqdm
from marker.converters.pdf import PdfConverter
from marker.models import create_model_dict

# --- Configuration ---
PDF_INPUT_DIR = "pdf-07May2026"
OUTPUT_DIR = "output"

# --- Logging ---
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


def convert_pdf(pdf_path: Path, output_base: Path, converter: PdfConverter):
    """Convert a PDF to markdown pages using marker."""
    folder_name = pdf_path.stem
    out_dir = output_base / folder_name
    out_dir.mkdir(parents=True, exist_ok=True)

    log.info(f"Converting: {pdf_path.name}")
    rendered = converter(str(pdf_path))
    log.info(f"Conversion complete for: {pdf_path.name}")

    markdown = rendered.markdown
    pages = markdown.split("\n---\n") if "\n---\n" in markdown else [markdown]
    log.info(f"Extracted {len(pages)} page(s)")

    for i, page_text in tqdm(enumerate(pages, start=1), total=len(pages), desc="Saving pages"):
        md_file = out_dir / f"page_{i:03d}.md"
        md_file.write_text(page_text.strip(), encoding="utf-8")

    # Save images if any
    if rendered.images:
        img_dir = out_dir / "images"
        img_dir.mkdir(exist_ok=True)
        for img_name, img in tqdm(rendered.images.items(), desc="Saving images"):
            img.save(img_dir / img_name)
        log.info(f"Saved {len(rendered.images)} images")
    else:
        log.info("No images extracted")


def main():
    root = Path(__file__).parent
    input_dir = root / PDF_INPUT_DIR
    output_base = root / OUTPUT_DIR
    output_base.mkdir(parents=True, exist_ok=True)

    pdfs = list(input_dir.glob("*.pdf"))
    if not pdfs:
        log.warning(f"No PDF files found in {input_dir}")
        return

    log.info(f"Found {len(pdfs)} PDF(s) in {input_dir}")
    log.info("Loading marker models...")
    model_dict = create_model_dict()
    converter = PdfConverter(artifact_dict=model_dict)
    log.info("Models loaded successfully")

    for pdf_path in tqdm(pdfs, desc="Processing PDFs"):
        convert_pdf(pdf_path, output_base, converter)

    log.info(f"Done. Output saved to: {output_base}")


if __name__ == "__main__":
    main()
