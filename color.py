import os
import pandas as pd
from datetime import datetime
from openpyxl import load_workbook
from openpyxl.styles import PatternFill

# Define the destination folder
destination_folder = r"Z:\90_DIAS_SEM_ANDAMENTOS"

# Function to parse date from filename
def parse_date_from_filename(filename):
    try:
        # Extract date string from filename (assuming format DD_MM_YYYY_HH_MM_...)
        date_str = filename[:10]  # Get DD_MM_YYYY
        return datetime.strptime(date_str, "%d_%m_%Y")
    except ValueError:
        return None

# Function to get the most recent and second most recent files
def get_spreadsheet_files():
    files = [f for f in os.listdir(destination_folder) if f.endswith('.xlsx')]
    dated_files = []
    
    for f in files:
        date = parse_date_from_filename(f)
        if date:
            dated_files.append((f, date))
    
    # Sort files by date descending
    dated_files.sort(key=lambda x: x[1], reverse=True)
    
    if len(dated_files) < 2:
        raise ValueError("Not enough spreadsheet files found for comparison.")
    
    return dated_files[0][0], dated_files[1][0]

# Function to compare spreadsheets and mark matching rows
def compare_and_mark_spreadsheets(latest_file, previous_file):
    # Load the spreadsheets
    latest_df = pd.read_excel(os.path.join(destination_folder, latest_file))
    previous_df = pd.read_excel(os.path.join(destination_folder, previous_file))
    
    # Ensure the ID column exists
    if 'ID PROCESSO' not in latest_df.columns or 'ID PROCESSO' not in previous_df.columns:
        raise ValueError("Column 'ID PROCESSO' not found in one or both spreadsheets.")
    
    # Get IDs from previous file
    previous_ids = set(previous_df['ID PROCESSO'].dropna().astype(str))
    
    # Load the latest workbook for modification
    wb = load_workbook(os.path.join(destination_folder, latest_file))
    ws = wb.active
    
    # Define red fill for marking rows
    red_fill = PatternFill(start_color='FFFF0000', end_color='FFFF0000', fill_type='solid')
    
    # Find the column index for 'ID PROCESSO'
    header_row = next(ws.iter_rows(min_row=1, max_row=1, values_only=True))
    id_col_idx = header_row.index('ID PROCESSO') + 1  # 1-based indexing for openpyxl
    
    # Iterate through rows in the latest spreadsheet
    for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=False), start=2):
        id_value = row[id_col_idx-1].value
        if id_value and str(id_value) in previous_ids:
            # Mark the entire row in red
            for cell in row:
                cell.fill = red_fill
    
    # Save the modified latest spreadsheet
    wb.save(os.path.join(destination_folder, latest_file))

def main():
    try:
        # Get the latest and previous files
        latest_file, previous_file = get_spreadsheet_files()
        print(f"Latest file: {latest_file}")
        print(f"Previous file: {previous_file}")
        
        # Compare and mark spreadsheets
        compare_and_mark_spreadsheets(latest_file, previous_file)
        print(f"Comparison complete. Modified spreadsheet saved as {latest_file}")
        
    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    main()