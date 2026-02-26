import pandas as pd
import json
import os
import sys

CSV_OUTPUT = "output_excel.csv"
JSON_OUTPUT = "output_excel.json"
RAW_OUTPUT = "raw_excel.json"

def excel_to_json(excel_path: str) -> list:
    print(f"Attempting to read file: {excel_path}")
    # Check file type
    import subprocess
    file_type = subprocess.run(['file', excel_path], capture_output=True, text=True).stdout.strip()
    print(f"File type: {file_type}")

    # Read Excel or CSV
    try:
        if excel_path.endswith('.csv'):
            print("Reading as CSV")
            df = pd.read_csv(excel_path)
        elif excel_path.endswith('.xls'):
            print("Reading as XLS")
            df = pd.read_excel(excel_path, engine='xlrd')
        else:
            print("Reading as XLSX")
            df = pd.read_excel(excel_path, engine='openpyxl')
    except Exception as e:
        raise Exception(f"Failed to read file: {str(e)}")

    # Clean any unnamed columns
    df.columns = [str(c).strip() if not str(c).startswith("Unnamed") else f"Col{i}" for i, c in enumerate(df.columns)]

    # Drop empty rows
    df.dropna(how='all', inplace=True)

    # Convert to list of dictionaries
    return df.to_dict(orient="records")

def save_outputs(data: list):
    if not data:
        print(json.dumps([{"error": "No data extracted from file"}]))
        return

    df = pd.DataFrame(data)
    df.to_csv(CSV_OUTPUT, index=False)
    df.to_json(JSON_OUTPUT, orient="records", indent=2)

    with open(RAW_OUTPUT, "w", encoding="utf-8") as f:
        json.dump({"raw_data": data}, f, ensure_ascii=False, indent=2)

    # Print clean JSON to stdout
    print(json.dumps(data, ensure_ascii=False, indent=2))

def main():
    # Hardcoded file path (replace with your actual file path)
    excel_path = "/Users/sathishmatta/Desktop/OCR IMP/extracted_table.csv"

    if not os.path.isfile(excel_path):
        print(json.dumps([{"error": f"File does not exist: {excel_path}"}]))
        sys.exit(1)

    try:
        data = excel_to_json(excel_path)
        save_outputs(data)
    except Exception as e:
        print(json.dumps([{"error": str(e)}]))
        sys.exit(1)

if __name__ == "__main__":
    main()