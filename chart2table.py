import base64
import json
import re
from pathlib import Path
from io import StringIO
import boto3
import pandas as pd
from tqdm import tqdm

# --- Configuration ---
OUTPUT_DIR = "output"
REGION = "ca-central-1"
MODEL_ID = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"

PROMPT = """Analyze this chart/graph image. Extract ALL data points visible in the chart.
Use the actual legend labels and axis labels from the chart as column headers (not generic names like Blue_Line).
Extract data at the highest granularity possible. If the chart shows yearly data, provide quarterly or monthly estimates by interpolating between visible points. Capture every inflection, peak, trough, and fluctuation visible in the curves.
Return ONLY a CSV-formatted table with appropriate column headers and rows.
No explanation, no markdown formatting, just raw CSV data.
If you cannot extract exact values, provide your best estimates from the visual."""

bedrock = boto3.client("bedrock-runtime", region_name=REGION)


def image_to_base64(img_path: Path) -> str:
    return base64.b64encode(img_path.read_bytes()).decode("utf-8")


def get_media_type(img_path: Path) -> str:
    ext = img_path.suffix.lower()
    return {"jpeg": "image/jpeg", "jpg": "image/jpeg", "png": "image/png"}.get(ext.lstrip("."), "image/jpeg")


def build_image_title_map(pdf_folder: Path) -> dict[str, str]:
    """Scan .md files to map image filenames to their preceding headings."""
    title_map = {}
    md_files = sorted(pdf_folder.glob("*.md"))

    for md_file in md_files:
        lines = md_file.read_text(encoding="utf-8").split("\n")
        for i, line in enumerate(lines):
            match = re.search(r"!\[.*?\]\((.+?)\)", line)
            if match:
                img_name = match.group(1).strip()
                for j in range(i - 1, max(i - 10, -1), -1):
                    if lines[j].strip().startswith("#"):
                        title = re.sub(r"^#+\s*", "", lines[j]).strip("* ")
                        title_map[img_name] = title
                        break

    return title_map


def extract_table_from_image(img_path: Path) -> pd.DataFrame | None:
    img_b64 = image_to_base64(img_path)
    media_type = get_media_type(img_path)

    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 4096,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": img_b64}},
                    {"type": "text", "text": PROMPT},
                ],
            }
        ],
    })

    try:
        resp = bedrock.invoke_model(modelId=MODEL_ID, contentType="application/json", accept="application/json", body=body)
        result = json.loads(resp["body"].read())
        text = result["content"][0]["text"]
    except Exception as e:
        tqdm.write(f"  ✗ API error: {img_path.name} — {e}")
        return None

    # Clean response
    text = re.sub(r"```(?:csv)?\n?", "", text).strip()

    try:
        df = pd.read_csv(StringIO(text))
        if df.empty or len(df.columns) < 2:
            return None
        return df
    except Exception:
        return None


def main():
    root = Path(__file__).parent
    output_base = root / OUTPUT_DIR

    for pdf_folder in sorted(output_base.iterdir()):
        if not pdf_folder.is_dir():
            continue

        img_dir = pdf_folder / "images"
        if not img_dir.exists():
            continue

        images = sorted(img_dir.glob("*.jpeg")) + sorted(img_dir.glob("*.png"))
        if not images:
            continue

        print(f"Processing charts: {pdf_folder.name} ({len(images)} images)")

        # Build image → title map from .md files
        title_map = build_image_title_map(pdf_folder)

        tables = []
        failed = []

        for img_path in tqdm(images, desc="Extracting chart data"):
            df = extract_table_from_image(img_path)
            if df is not None:
                title = title_map.get(img_path.name, img_path.stem.replace("_", " ").strip())
                tables.append((title, df))
            else:
                failed.append(img_path.name)
                tqdm.write(f"  ⚠ Skipped: {img_path.name}")

        # Save results
        if tables:
            xlsx_path = pdf_folder / f"{pdf_folder.name}_charts.xlsx"
            used_names = {}
            with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
                for name, df in tables:
                    clean_name = re.sub(r"[\[\]:*?/\\]", "", name)[:31]
                    if clean_name in used_names:
                        used_names[clean_name] += 1
                        sheet_name = f"{clean_name[:28]}_{used_names[clean_name]}"[:31]
                    else:
                        used_names[clean_name] = 1
                        sheet_name = clean_name
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
            print(f"✓ {xlsx_path.name} — {len(tables)} chart(s) extracted")

        # Write summary
        summary_path = pdf_folder / "chart_extraction_summary.txt"
        with open(summary_path, "w") as f:
            f.write(f"Total images: {len(images)}\n")
            f.write(f"Extracted: {len(tables)}\n")
            f.write(f"Failed: {len(failed)}\n\n")
            if failed:
                f.write("Failed images:\n")
                for name in failed:
                    f.write(f"  - {name}\n")

        if failed:
            print(f"  {len(failed)} image(s) could not be parsed — see chart_extraction_summary.txt")


if __name__ == "__main__":
    main()
