import io
import csv
import re
import os
import google.generativeai as genai
import pandas as pd
from pathlib import Path
from typing import Optional
from docx import Document
from docx.shared import Inches
import json

# ---------------- CONFIGURATION ----------------
API_KEY = os.getenv("GENAI_API_KEY", "AIzaSyC8ip3mDchQgTR2CfP-4MoDtLQUoj-ZPVU")

IMAGE_PATH = "HW Images/test1.png"
CSV_OUTPUT = "extracted_table.csv"
JSON_OUTPUT = "extracted_table.json"
WORD_OUTPUT = "extracted_table.docx"

# ---------------- SETUP GEMINI ----------------
def setup_gemini(api_key: str) -> None:
    genai.configure(api_key=api_key)

# ---------------- UPLOAD IMAGE ----------------
def upload_image_file(file_path: str) -> Optional[object]:
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        print(f"❌ Image file not found: {file_path}")
        return None
    return genai.upload_file(path=path, mime_type="image/png")

# ---------------- EXTRACT RAW CSV ----------------
def extract_table_as_csv(file_obj: object, model_name: str = "models/gemini-1.5-pro") -> Optional[str]:
    if not file_obj:
        print("❌ Invalid file object")
        return None
    model = genai.GenerativeModel(model_name)
    prompt = """
Extract the table from this image and return it as clean, comma-separated CSV.
• Automatically detect column headers and include them.
• Include all rows and columns as seen.
• Merge multi-line cells into a single line.
• Return only raw CSV text — no markdown, no explanation.
"""
    try:
        resp = model.generate_content([prompt, file_obj])
        return resp.text.strip()
    except Exception as e:
        print(f"❌ Error extracting table: {e}")
        return None

# ---------------- PARSE AND SAVE ----------------
def parse_and_save_csv(raw_csv: str, csv_path: str, json_path: str) -> Optional[pd.DataFrame]:
    """
    Parse raw CSV text using pandas with lenient parsing, save to CSV and JSON, and return DataFrame.
    """
    try:
        # Use pandas to robustly parse even if some rows are malformed
        df = pd.read_csv(
            io.StringIO(raw_csv),
            sep=',',
            engine='python',
            skipinitialspace=True,
            on_bad_lines='warn'
        )
    except Exception as e:
        print(f"❌ Error parsing CSV with pandas: {e}")
        return None

    # Save to CSV
    try:
        df.to_csv(csv_path, index=False, encoding='utf-8')
        print(f"✅ Parsed CSV saved to {csv_path}")
    except Exception as e:
        print(f"❌ Error saving CSV: {e}")

    # Save to JSON
    try:
        df.to_json(json_path, orient="records", indent=2, force_ascii=False)
        print(f"✅ Parsed JSON saved to {json_path}")
        
        # Save raw CSV data as JSON
        raw_json_path = "raw_data.json"
        raw_data = {"raw_csv": raw_csv}
        with open(raw_json_path, 'w', encoding='utf-8') as f:
            json.dump(raw_data, f, indent=2, ensure_ascii=False)
        print(f"✅ Raw data JSON saved to {raw_json_path}")
    except Exception as e:
        print(f"❌ Error saving JSON: {e}")

    return df

def save_as_word(df: pd.DataFrame, word_path: str, raw_csv: str) -> None:
    """
    Save the DataFrame as a Word document with formatted table and raw output.
    """
    try:
        doc = Document()
        
        # Add title
        doc.add_heading('Extracted Table Data', 0)
        
        # Add raw CSV output section
        doc.add_heading('Raw CSV Output', level=1)
        doc.add_paragraph(raw_csv)
        doc.add_paragraph('-------------------------------')
        
        # Add formatted table section
        doc.add_heading('Formatted Table', level=1)
        
        # Add table
        table = doc.add_table(rows=1, cols=len(df.columns))
        table.style = 'Table Grid'
        
        # Add headers
        header_cells = table.rows[0].cells
        for i, column in enumerate(df.columns):
            header_cells[i].text = str(column)
        
        # Add data rows
        for _, row in df.iterrows():
            cells = table.add_row().cells
            for i, value in enumerate(row):
                cells[i].text = str(value) if pd.notna(value) else ''
        
        # Save the document
        doc.save(word_path)
        print(f"✅ Word document saved to {word_path}")
    except Exception as e:
        print(f"❌ Error saving Word document: {e}")

# ---------------- MAIN ----------------
def main():
    setup_gemini(API_KEY)
    file_obj = upload_image_file(IMAGE_PATH)
    if not file_obj:
        return

    raw_csv = extract_table_as_csv(file_obj)
    if not raw_csv:
        return

    print("\n----- Raw CSV from Gemini -----\n")
    print(raw_csv)
    print("\n-------------------------------\n")

    df = parse_and_save_csv(raw_csv, CSV_OUTPUT, JSON_OUTPUT)
    if df is None:
        return

    # Save as Word document with raw output
    save_as_word(df, WORD_OUTPUT, raw_csv)

    print("\n----- DataFrame Preview -----\n")
    print(df.head())

if __name__ == "__main__":
    main()




