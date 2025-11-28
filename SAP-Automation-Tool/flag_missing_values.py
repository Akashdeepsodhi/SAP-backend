"""
Script to flag rows with missing values from TVAK, TVLK, and TVLP Excel files.
Outputs a new Excel file with all flagged rows.
"""

from __future__ import annotations

import pandas as pd
from pathlib import Path
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

import warnings
warnings.filterwarnings('ignore', category=UserWarning, module='openpyxl')


def is_missing_value(value) -> bool:
    """Check if a value is considered missing (NaN, None, or empty string)."""
    if pd.isna(value):
        return True
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def flag_rows_with_missing_values(excel_path: Path) -> pd.DataFrame:
    """
    Read Excel file and flag rows that have any missing value in any column.
    
    Args:
        excel_path: Path to the Excel file
        
    Returns:
        DataFrame containing only the flagged rows with an added 'Source File' column
    """
    print(f"Reading {excel_path.name}...")
    
    # Read Excel file
    df = pd.read_excel(excel_path, engine='openpyxl')
    
    # Identify rows with any missing values
    flagged_rows = []
    for idx, row in df.iterrows():
        # Check if any column has a missing value
        has_missing = any(is_missing_value(value) for value in row.values)
        if has_missing:
            # Convert row to dict and add source file info
            flagged_row = row.to_dict()
            flagged_row['Source File'] = excel_path.name
            flagged_row['Original Row Number'] = idx + 2  # +2 because Excel is 1-indexed and header is row 1
            flagged_rows.append(flagged_row)
    
    if flagged_rows:
        flagged_df = pd.DataFrame(flagged_rows)
        print(f"  Found {len(flagged_df)} flagged rows (rows with missing values)")
        return flagged_df
    else:
        print(f"  No flagged rows found")
        return pd.DataFrame()


def export_flagged_rows(all_flagged_rows: list[pd.DataFrame], output_path: Path):
    """
    Export all flagged rows to an Excel file with separate sheets for each source file.
    
    Args:
        all_flagged_rows: List of DataFrames, each containing flagged rows from one file
        output_path: Path where the output Excel file will be saved
    """
    workbook = Workbook()
    workbook.properties.creator = "SAP Automation Tool"
    workbook.properties.title = "Flagged Rows - Missing Values"
    workbook.iso_dates = True
    workbook.remove(workbook.active)  # Remove default sheet
    
    # Style definitions
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    data_header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    data_header_font = Font(bold=True)
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    summary_data = []
    total_flagged = 0
    
    # Process each file's flagged rows
    for flagged_df in all_flagged_rows:
        if flagged_df.empty:
            continue
        
        source_file = flagged_df['Source File'].iloc[0] if 'Source File' in flagged_df.columns else 'Unknown'
        flagged_count = len(flagged_df)
        total_flagged += flagged_count
        
        # Create sheet for this source file
        sheet_name = sanitize_sheet_name(source_file.replace('.xlsx', '')[:31])
        worksheet = workbook.create_sheet(sheet_name)
        
        # Add source file info
        worksheet.append(["SOURCE FILE INFORMATION"])
        worksheet.append(["Source File", source_file])
        worksheet.append(["Flagged Rows", flagged_count])
        worksheet.append([])  # Empty row
        
        # Style the header
        for col in range(1, 3):
            cell = worksheet.cell(row=1, column=col)
            cell.fill = header_fill
            cell.font = header_font
        
        # Add flagged rows data
        worksheet.append(["FLAGGED ROWS"])
        data_start_row = worksheet.max_row + 2
        
        # Write headers
        headers = list(flagged_df.columns)
        worksheet.append(headers)
        header_row = worksheet.max_row
        
        # Style data headers
        for col in range(1, len(headers) + 1):
            cell = worksheet.cell(row=header_row, column=col)
            cell.fill = data_header_fill
            cell.font = data_header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
        # Write data rows
        for row_data in dataframe_to_rows(flagged_df, index=False, header=False):
            worksheet.append(row_data)
        
        # Auto-adjust column widths
        for col_num, header in enumerate(headers, 1):
            max_width = len(str(header))
            for row in worksheet.iter_rows(min_col=col_num, max_col=col_num, min_row=data_start_row):
                for cell in row:
                    try:
                        if cell.value and len(str(cell.value)) > max_width:
                            max_width = len(str(cell.value))
                    except:
                        pass
            adjusted_width = min(max_width + 2, 50)
            worksheet.column_dimensions[worksheet.cell(row=1, column=col_num).column_letter].width = adjusted_width
        
        # Add borders to all data cells
        for row in worksheet.iter_rows(min_row=data_start_row, max_row=worksheet.max_row, min_col=1, max_col=len(headers)):
            for cell in row:
                cell.border = thin_border
                cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        
        summary_data.append({
            "Source File": source_file,
            "Flagged Rows": flagged_count
        })
    
    # Create combined sheet with all flagged rows
    if total_flagged > 0:
        combined_df = pd.concat(all_flagged_rows, ignore_index=True) if all_flagged_rows else pd.DataFrame()
        if not combined_df.empty:
            combined_sheet = workbook.create_sheet("ALL_FLAGGED_ROWS", 0)
            
            # Write headers
            headers = list(combined_df.columns)
            combined_sheet.append(headers)
            header_row = combined_sheet.max_row
            
            # Style headers
            for col in range(1, len(headers) + 1):
                cell = combined_sheet.cell(row=header_row, column=col)
                cell.fill = data_header_fill
                cell.font = data_header_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            
            # Write data rows
            for row_data in dataframe_to_rows(combined_df, index=False, header=False):
                combined_sheet.append(row_data)
            
            # Add borders
            for row in combined_sheet.iter_rows(min_row=header_row + 1, max_row=combined_sheet.max_row, min_col=1, max_col=len(headers)):
                for cell in row:
                    cell.border = thin_border
                    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            
            # Auto-adjust column widths
            for col_num, header in enumerate(headers, 1):
                max_width = len(str(header))
                for row in combined_sheet.iter_rows(min_col=col_num, max_col=col_num):
                    for cell in row:
                        try:
                            if cell.value and len(str(cell.value)) > max_width:
                                max_width = len(str(cell.value))
                        except:
                            pass
                adjusted_width = min(max_width + 2, 50)
                combined_sheet.column_dimensions[combined_sheet.cell(row=1, column=col_num).column_letter].width = adjusted_width
    
    # Add summary sheet
    if summary_data:
        summary_sheet = workbook.create_sheet("SUMMARY", 0)
        summary_df = pd.DataFrame(summary_data)
        
        # Write headers
        summary_sheet.append(list(summary_df.columns))
        header_row = summary_sheet.max_row
        
        for col in range(1, len(summary_df.columns) + 1):
            cell = summary_sheet.cell(row=header_row, column=col)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Write data
        for _, row_data in summary_df.iterrows():
            summary_sheet.append(list(row_data.values))
        
        # Add total row
        summary_sheet.append(["TOTAL", total_flagged])
        total_row = summary_sheet.max_row
        for col in range(1, 3):
            cell = summary_sheet.cell(row=total_row, column=col)
            cell.font = Font(bold=True)
            if col == 1:
                cell.fill = PatternFill(start_color="FFE699", end_color="FFE699", fill_type="solid")
            else:
                cell.fill = PatternFill(start_color="FFE699", end_color="FFE699", fill_type="solid")
        
        # Auto-adjust summary sheet column widths
        for col_num, header in enumerate(summary_df.columns, 1):
            max_width = len(str(header))
            for row in summary_sheet.iter_rows(min_col=col_num, max_col=col_num):
                for cell in row:
                    try:
                        if cell.value and len(str(cell.value)) > max_width:
                            max_width = len(str(cell.value))
                    except:
                        pass
            adjusted_width = min(max_width + 2, 50)
            summary_sheet.column_dimensions[summary_sheet.cell(row=1, column=col_num).column_letter].width = adjusted_width
    
    # Save workbook
    workbook.save(str(output_path))
    print(f"\n[SUCCESS] Flagged rows exported to: {output_path}")
    print(f"Total flagged rows across all files: {total_flagged}")


def sanitize_sheet_name(name: str, max_length: int = 31) -> str:
    """Sanitize a name to be a valid Excel sheet name."""
    invalid_chars = ['[', ']', ':', '*', '?', '/', '\\']
    sanitized = name
    for char in invalid_chars:
        sanitized = sanitized.replace(char, '_')
    
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    
    return sanitized


def main():
    """Main function to process all three Excel files."""
    # Define base directory and file paths
    base_dir = Path(__file__).parent
    files_to_process = [
        base_dir / "Copy of TVAK All Fields.xlsx",
        base_dir / "Copy of TVLK All fields.xlsx",
        base_dir / "Copy of TVLP All fields.xlsx"
    ]
    
    # Verify files exist
    for file_path in files_to_process:
        if not file_path.exists():
            print(f"WARNING: File not found: {file_path}")
            print(f"  Looking for files with similar names...")
            # Try to find similar files
            possible_files = list(base_dir.glob(f"*{file_path.stem.split()[-1]}*.xlsx"))
            if possible_files:
                print(f"  Found similar files: {[f.name for f in possible_files]}")
    
    # Filter to only existing files
    existing_files = [f for f in files_to_process if f.exists()]
    
    if not existing_files:
        print("ERROR: No input files found!")
        return
    
    print(f"Processing {len(existing_files)} file(s)...\n")
    
    # Process each file and collect flagged rows
    all_flagged_rows = []
    for file_path in existing_files:
        try:
            flagged_df = flag_rows_with_missing_values(file_path)
            if not flagged_df.empty:
                all_flagged_rows.append(flagged_df)
        except Exception as e:
            print(f"ERROR processing {file_path.name}: {e}")
            continue
    
    # Export results
    if not all_flagged_rows:
        print("\n[INFO] No flagged rows found in any file.")
        return
    
    # Create output directory if it doesn't exist
    output_dir = base_dir / "flagged_results"
    output_dir.mkdir(exist_ok=True)
    
    # Generate output filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"flagged_missing_values_{timestamp}.xlsx"
    
    export_flagged_rows(all_flagged_rows, output_path)


if __name__ == "__main__":
    main()

