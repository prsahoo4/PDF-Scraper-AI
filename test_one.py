"""Quick test: extract table from a single chart image and visualize."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from chart2table import extract_table_from_image

img = Path("output/BNY Mellon 2026/images/_page_25_Figure_12.jpeg")
print(f"Testing: {img.name}")

result = extract_table_from_image(img)
if result is not None:
    title, df = result
    print(f"\n✓ Success! Chart: {title}")
    print(df.to_string())

    # Plot for visual comparison
    fig, ax = plt.subplots(figsize=(12, 6))
    plot_df = df.apply(pd.to_numeric, errors="coerce")
    if plot_df.columns[0] in ["Year", "Date"] or plot_df.iloc[:, 0].mean() > 1900:
        plot_df.set_index(plot_df.columns[0], inplace=True)
    plot_df.plot(ax=ax)
    plt.title(title)
    plt.tight_layout()
    plt.savefig("test_chart_comparison.png", dpi=150)
    plt.show()
    print("\n✓ Chart saved to test_chart_comparison.png")
else:
    print("\n✗ Failed to extract data from this image.")
