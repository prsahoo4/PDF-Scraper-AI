import re
from pathlib import Path
import pandas as pd

# --- Configuration ---
OUTPUT_DIR = "output"


def clean_column_name(name: str) -> str:
    """Remove HTML tags like <br> and clean up column names."""
    name = re.sub(r"<br\s*/?>", " ", name)
    name = re.sub(r"<[^>]+>", "", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name


def extract_tables_from_md(md_text: str) -> list[tuple[str, pd.DataFrame]]:
    """Extract all markdown tables from text and return as (title, DataFrame) pairs."""
    tables = []
    lines = md_text.split("\n")
    i = 0

    while i < len(lines):
        # Detect table start: line with | and next line is separator |---|
        if "|" in lines[i] and i + 1 < len(lines) and re.match(r"^\|[\s\-:|]+\|$", lines[i + 1].strip()):
            # Look back for nearest heading as table name
            title = find_preceding_heading(lines, i)

            table_lines = []
            while i < len(lines) and "|" in lines[i]:
                table_lines.append(lines[i].strip())
                i += 1

            df = parse_table(table_lines)
            if df is not None and not df.empty:
                tables.append((title, df))
        else:
            i += 1

    return tables


def find_preceding_heading(lines: list[str], table_start: int) -> str:
    """Look backwards from table to find the nearest markdown heading."""
    for j in range(table_start - 1, max(table_start - 10, -1), -1):
        line = lines[j].strip()
        if line.startswith("#"):
            return re.sub(r"^#+\s*", "", line).strip("* ")
    return "Table"


def parse_table(table_lines: list[str]) -> pd.DataFrame | None:
    """Parse markdown table lines into a DataFrame."""
    if len(table_lines) < 3:
        return None

    def split_row(line):
        cells = [c.strip() for c in line.strip("|").split("|")]
        return cells

    header = split_row(table_lines[0])
    # Skip separator (line index 1)
    rows = [split_row(line) for line in table_lines[2:] if not re.match(r"^\|[\s\-:|]+\|$", line.strip())]

    # Align column count
    ncols = len(header)
    rows = [r[:ncols] + [""] * (ncols - len(r)) for r in rows]

    df = pd.DataFrame(rows, columns=header)
    # Forward-fill empty first column (merged cell pattern)
    if df.iloc[:, 0].eq("").any():
        df.iloc[:, 0] = df.iloc[:, 0].replace("", pd.NA).ffill()

    return df


def main():
    root = Path(__file__).parent
    output_base = root / OUTPUT_DIR

    for pdf_folder in sorted(output_base.iterdir()):
        if not pdf_folder.is_dir():
            continue

        md_files = sorted(pdf_folder.glob("*.md"))
        if not md_files:
            continue

        all_tables = []
        for md_file in md_files:
            text = md_file.read_text(encoding="utf-8")
            tables = extract_tables_from_md(text)
            all_tables.extend(tables)

        if not all_tables:
            print(f"No tables found in {pdf_folder.name}")
            continue

        xlsx_path = pdf_folder / f"{pdf_folder.name}_tables.xlsx"
        used_names = {}
        with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
            for title, df in all_tables:
                # Deduplicate sheet names
                base = title[:31]
                if base in used_names:
                    used_names[base] += 1
                    sheet_name = f"{title[:28]}_{used_names[base]}"[:31]
                else:
                    used_names[base] = 1
                    sheet_name = base

                df.columns = [clean_column_name(c) for c in df.columns]
                df.to_excel(writer, sheet_name=sheet_name, index=False)

        print(f"✓ {xlsx_path.name} — {len(all_tables)} table(s) extracted")


if __name__ == "__main__":
    main()
