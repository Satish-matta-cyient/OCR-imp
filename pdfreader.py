import io, re, json
import sys
import os
import subprocess
import pandas as pd
from pathlib import Path

def check_dependencies():
    """Check and install required dependencies"""
    global camelot
    try:
        import camelot
    except ImportError:
        print("Installing required Python packages...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "camelot-py[cv]", "pandas"])
        import camelot

    # Check for ghostscript
    try:
        subprocess.run(['gs', '--version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Installing ghostscript...")
        if sys.platform == 'darwin':  # macOS
            subprocess.run(['brew', 'install', 'ghostscript'], check=True)
        elif sys.platform == 'linux':
            subprocess.run(['sudo', 'apt-get', 'update', '-qq'], check=True)
            subprocess.run(['sudo', 'apt-get', 'install', '-y', '-qq', 'ghostscript'], check=True)
        else:
            print("Please install ghostscript manually for your operating system")
    
    # Ensure camelot is imported
    import camelot

def get_pdf_file():
    """Get PDF file path from user input"""
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
        if not os.path.exists(pdf_path):
            print(f"Error: File {pdf_path} does not exist")
            sys.exit(1)
        return pdf_path
    
    print("\nPlease enter the path to your PDF file:")
    while True:
        pdf_path = input().strip()
        if os.path.exists(pdf_path):
            return pdf_path
        print(f"Error: File {pdf_path} does not exist. Please try again:")

def extract_tables_from_pdf(pdf_path):
    """Extract and process tables from PDF"""
    print(f"\nProcessing PDF: {pdf_path}")
    
    # Extract tables using both lattice and stream methods
    print("Extracting tables...")
    tables = list(camelot.read_pdf(pdf_path, pages='all', flavor='lattice')) \
           + list(camelot.read_pdf(pdf_path, pages='all', flavor='stream'))
    
    if not tables:
        print("No tables found in the PDF!")
        return

    print(f"Found {len(tables)} potential tables")

    # Clean & dedupe
    cleaned = []
    seen = set()
    for tbl in tables:
        df = tbl.df.dropna(how='all').reset_index(drop=True)
        if df.empty:
            continue
            
        # detect header row
        header_idx = 0
        header_row = df.iloc[0].astype(str).str.cat(sep=' ')
        if not header_row.replace(' ','').isalpha():
            # find first row with ≥2 non-empty cells
            for i in range(len(df)):
                if df.iloc[i].notna().sum() >= 2:
                    header_idx = i
                    break
        
        # build cols
        raw_header = df.iloc[header_idx].ffill()
        cols = [re.sub(r'\s+',' ', str(c)).strip() or f"Col{i+1}" for i, c in enumerate(raw_header)]
        data = df.iloc[header_idx+1:].copy()
        data.columns = cols
        
        # dedupe
        key = (int(tbl.page), tuple(cols))
        if key in seen:
            continue
        seen.add(key)
        cleaned.append((tbl.page, cols, data))

    if not cleaned:
        print("No valid tables found after cleaning!")
        return

    # Create output directory
    output_dir = Path("extracted_tables")
    output_dir.mkdir(exist_ok=True)

    # Output each as CSV + preview
    all_tables = []
    for page, cols, df in cleaned:
        # print raw CSV
        csv_text = df.to_csv(index=False)
        print(f"\n----- Raw CSV for page {page} -----\n")
        print(csv_text)
        
        # save CSV
        csv_filename = output_dir / f"table_page_{page}.csv"
        with open(csv_filename, 'w', encoding='utf-8') as f:
            f.write(csv_text)
        print(f"✅ Saved {csv_filename}")
        
        # preview
        print(f"\n----- DataFrame preview (page {page}) -----\n")
        print(df.head().to_string())
        print(f"\nTotal rows: {len(df)}")
        
        # collect for JSON
        all_tables.append({
            "page": page,
            "columns": cols,
            "rows": df.to_dict(orient="records")
        })

    # Save all to JSON
    json_path = output_dir / 'pdf_tables_final.json'
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(all_tables, f, ensure_ascii=False, indent=2)
    print(f"\n✅ Extracted {len(all_tables)} tables into {json_path}")

def main():
    try:
        # Check and install dependencies
        check_dependencies()
        
        # Get PDF file
        pdf_path = get_pdf_file()
        
        # Process PDF
        extract_tables_from_pdf(pdf_path)
        
    except Exception as e:
        print(f"\nError: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
