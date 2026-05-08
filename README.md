# PDF Scraper Automation

Extracts all content from PDF files — text, tables, and charts/graphs — and produces a single Excel file ready to share.

---

## What This Does

1. **Converts PDF pages to Markdown** — each page becomes a separate `.md` file with full text, tables, and image references preserved.
2. **Extracts tables from Markdown** — detects all tabular data in the `.md` files and saves each table as a sheet in an Excel file.
3. **Extracts data from charts/graphs** — uses AI (Claude Sonnet via AWS) to read chart images and convert them into tabular data.
4. **Merges everything into one Excel file** — combines tables and chart data into a single `.xlsx` file with clearly labeled sheets.

---

## Output Structure

```
output/
└── <PDF Name>/
    ├── page_001.md                    ← Full text of page 1
    ├── page_002.md                    ← Full text of page 2
    ├── ...
    ├── images/                        ← All charts/graphs extracted as images
    │   ├── _page_3_Figure_4.jpeg
    │   └── ...
    ├── <PDF Name>_tables.xlsx         ← Tables found in markdown
    ├── <PDF Name>_charts.xlsx         ← Data extracted from chart images
    ├── <PDF Name>_FINAL.xlsx          ← ⭐ The merged file you share
    └── chart_extraction_summary.txt   ← Summary of chart extraction results
```

---

## System Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                        PDF SCRAPER AUTOMATION                        │
└─────────────────────────────────────────────────────────────────────┘

     ┌──────────┐
     │  PDF(s)  │
     │  Input   │
     └────┬─────┘
          │
          ▼
┌─────────────────────┐
│  Step 1: scraper.py │  ← Uses Marker AI (local, free)
│  PDF → Markdown     │
└────┬───────────┬────┘
     │           │
     ▼           ▼
┌─────────┐  ┌──────────┐
│  .md    │  │  images/ │
│  files  │  │  (charts)│
└────┬────┘  └─────┬────┘
     │             │
     ▼             ▼
┌──────────────┐  ┌─────────────────────┐
│ Step 2:      │  │ Step 3:             │
│ extractor.py │  │ chart2table.py      │  ← Uses Claude Sonnet (AWS Bedrock)
│ (local,free) │  │ (API, ~$1-2 total)  │
└──────┬───────┘  └──────────┬──────────┘
       │                     │
       ▼                     ▼
┌──────────────┐  ┌─────────────────────┐
│ _tables.xlsx │  │ _charts.xlsx        │
└──────┬───────┘  └──────────┬──────────┘
       │                     │
       └──────────┬──────────┘
                  │
                  ▼
        ┌──────────────────┐
        │  Step 4: merge.py│
        │  (local, free)   │
        └────────┬─────────┘
                 │
                 ▼
        ┌──────────────────┐
        │  ⭐ _FINAL.xlsx  │  ← Share this file
        │                  │
        │  T_ = tables     │
        │  C_ = charts     │
        └──────────────────┘
```

---

## Cost & Time Summary

```
┌────────────────┬──────────────┬─────────────┬──────────────────────┐
│ Step           │ Time         │ Cost        │ Runs On              │
├────────────────┼──────────────┼─────────────┼──────────────────────┤
│ 1. scraper.py  │ 5–15 min     │ Free        │ Local (Marker AI)    │
│ 2. extractor.py│ ~2 seconds   │ Free        │ Local (regex/pandas) │
│ 3. chart2table │ 3–7 min      │ ~$1–2       │ AWS Bedrock API      │
│ 4. merge.py    │ Instant      │ Free        │ Local (pandas)       │
└────────────────┴──────────────┴─────────────┴──────────────────────┘
```

---

## Setup (One-Time)

### Step 1: Create a Conda Environment

```bash
conda create -n pdf-scraper python=3.11 -y
conda activate pdf-scraper
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Configure AWS (for chart extraction)

You need an AWS account with access to Amazon Bedrock (Claude Sonnet model) in the `ca-central-1` region.

```bash
aws configure
```

Enter your:
- AWS Access Key ID
- AWS Secret Access Key
- Default region: `ca-central-1`
- Default output format: (just press Enter)

Make sure your IAM user has:
- Permission: `bedrock:InvokeModel`
- Model access enabled for Claude Sonnet in the Bedrock console (ca-central-1)

### Step 4: Install Ollama (Optional — not needed if using AWS)

Only if you want to experiment with local models:
```bash
brew install ollama
```

---

## How to Run

**Always activate the environment first:**
```bash
conda activate pdf-scraper
```

### Run Order: 1 → 2 → 3 → 4

---

### Step 1: Convert PDF to Markdown

```bash
python scraper.py
```

- **What it does:** Reads all PDFs from the `pdf-07May2026/` folder, converts each page to a `.md` file, and extracts images.
- **Time:** ~5–15 minutes for a 47-page PDF (depends on content complexity).
- **First run:** Will download AI models (~1–2 GB). This only happens once.
- **Output:** `output/<PDF Name>/page_001.md`, `page_002.md`, etc. + `images/` folder.

> ⚠️ Close heavy apps (Chrome, Docker) before running — this uses significant RAM.

---

### Step 2: Extract Tables from Markdown

```bash
python extractor.py
```

- **What it does:** Scans all `.md` files, finds markdown tables, and saves them as sheets in an Excel file.
- **Time:** A few seconds.
- **Output:** `output/<PDF Name>/<PDF Name>_tables.xlsx`
- **No API calls** — runs entirely locally, completely free.

---

### Step 3: Extract Data from Charts

```bash
python chart2table.py
```

- **What it does:** Sends each chart/graph image to Claude Sonnet (via AWS Bedrock) to extract the underlying data.
- **Time:** ~3–7 minutes for 40 images (~5–10 seconds per image).
- **Cost:** ~$1–2 for 40 images (AWS Bedrock pricing).
- **Output:** `output/<PDF Name>/<PDF Name>_charts.xlsx`
- **Note:** Some decorative or very complex images may fail — check `chart_extraction_summary.txt` for details.

> ⚠️ Do NOT run this at the same time as Step 1 (RAM constraints).

---

### Step 4: Merge into Final Excel

```bash
python merge.py
```

- **What it does:** Combines the tables Excel and charts Excel into one file.
- **Time:** Instant.
- **Output:** `output/<PDF Name>/<PDF Name>_FINAL.xlsx` ← **This is the file you share.**

Sheet naming in the final file:
- `T_` prefix = table extracted from markdown text
- `C_` prefix = data extracted from a chart/graph image

---

## Changing the Input Folder

By default, PDFs are read from `pdf-07May2026/` in the project root. Place your PDF files there, or change the path by editing the `PDF_INPUT_DIR` variable at the top of `scraper.py`:

```python
PDF_INPUT_DIR = "your-folder-name"
```

The folder structure should look like:
```
Scraper Automation/
├── pdf-07May2026/          ← Put your PDFs here
│   ├── file1.pdf
│   └── file2.pdf
├── scraper.py
├── extractor.py
├── chart2table.py
├── merge.py
└── ...
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `scraper.py` is slow or crashes | Close other apps to free RAM. M1 Pro 16GB is the minimum. |
| First run downloads large files | Normal — marker downloads AI models (~1–2 GB) on first use. |
| `chart2table.py` gives API errors | Check `aws configure` is set to `ca-central-1` and model access is enabled in Bedrock console. |
| Some charts show "⚠ Skipped" | Expected for decorative graphics or very complex multi-panel figures. |
| Excel sheet names look truncated | Excel has a 31-character limit for sheet names. |

---

## File Summary

| File | Purpose |
|------|---------|
| `scraper.py` | PDF → Markdown + Images |
| `extractor.py` | Markdown tables → Excel |
| `chart2table.py` | Chart images → Excel (via AWS Bedrock) |
| `merge.py` | Combines both Excel files into one |
| `test_one.py` | Test script for single chart extraction |
| `requirements.txt` | Python dependencies |
