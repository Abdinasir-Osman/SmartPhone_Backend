import csv
import os
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from datetime import datetime

EXPORT_DIR = "admin_exports"
os.makedirs(EXPORT_DIR, exist_ok=True)

# Auto-filename with timestamp
def _generate_filename(file_type: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(EXPORT_DIR, f"admin_report_{timestamp}.{file_type}")

# ✅ CSV Export
def export_to_csv(data: list[dict]) -> str:
    if not data:
        raise ValueError("No data to export")
    file_path = _generate_filename("csv")
    with open(file_path, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    return file_path

# ✅ Image Export
def export_to_image(data: list[dict]) -> str:
    if not data:
        raise ValueError("No data to export")

    df = pd.DataFrame(data)

    fig, ax = plt.subplots(figsize=(12, 4 + len(df) * 0.4))  # Adjust height dynamically
    ax.axis('tight')
    ax.axis('off')
    table = ax.table(
        cellText=df.values,
        colLabels=df.columns,
        cellLoc='center',
        loc='center',
        colColours=["#f2f2f2"] * len(df.columns)
    )
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 1.4)  # W=1, H=1.4

    file_path = _generate_filename("png")
    plt.savefig(file_path, bbox_inches='tight', dpi=300)
    plt.close()
    return file_path

# ✅ PDF Export
def export_to_pdf(data: list[dict]) -> str:
    if not data:
        raise ValueError("No data to export")

    df = pd.DataFrame(data)

    fig, ax = plt.subplots(figsize=(12, 4 + len(df) * 0.4))  # Dynamic height
    ax.axis('tight')
    ax.axis('off')
    table = ax.table(
        cellText=df.values,
        colLabels=df.columns,
        cellLoc='center',
        loc='center',
        colColours=["#f2f2f2"] * len(df.columns)
    )
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 1.4)

    file_path = _generate_filename("pdf")
    with PdfPages(file_path) as pdf:
        pdf.savefig(fig, bbox_inches='tight')
    plt.close()
    return file_path
