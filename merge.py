import re
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook

# --- Configuration ---
OUTPUT_DIR = "output"


def main():
    root = Path(__file__).parent
    output_base = root / OUTPUT_DIR

    for pdf_folder in sorted(output_base.iterdir()):
        if not pdf_folder.is_dir():
            continue

        tables_xlsx = pdf_folder / f"{pdf_folder.name}_tables.xlsx"
        charts_xlsx = pdf_folder / f"{pdf_folder.name}_charts.xlsx"

        if not tables_xlsx.exists() and not charts_xlsx.exists():
            continue

        final_path = pdf_folder / f"{pdf_folder.name}_FINAL.xlsx"
        used_names = {}

        with pd.ExcelWriter(final_path, engine="openpyxl") as writer:
            # Add markdown tables first
            if tables_xlsx.exists():
                wb = load_workbook(tables_xlsx, read_only=True)
                for sheet in wb.sheetnames:
                    df = pd.read_excel(tables_xlsx, sheet_name=sheet)
                    name = f"T_{sheet}"[:31]
                    name = _dedupe(name, used_names)
                    df.to_excel(writer, sheet_name=name, index=False)
                wb.close()

            # Add chart-extracted tables
            if charts_xlsx.exists():
                wb = load_workbook(charts_xlsx, read_only=True)
                for sheet in wb.sheetnames:
                    df = pd.read_excel(charts_xlsx, sheet_name=sheet)
                    name = f"C_{sheet}"[:31]
                    name = _dedupe(name, used_names)
                    df.to_excel(writer, sheet_name=name, index=False)
                wb.close()

        print(f"✓ {final_path.name} — merged successfully")


def _dedupe(name: str, used: dict) -> str:
    """Ensure unique sheet names."""
    if name in used:
        used[name] += 1
        return f"{name[:28]}_{used[name]}"[:31]
    used[name] = 1
    return name


if __name__ == "__main__":
    main()
