"""Utility module for exporting flagged rows to Excel files."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import List

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

import pandas as pd

from ..operations.models import OperationResult
from ..core.logging_config import get_logger


class ExcelExporter:
	"""Exports operation results (flagged rows) to Excel workbooks."""

	def __init__(self, logger_name: str = "sap_control_automation.excel_exporter") -> None:
		self._logger = get_logger(logger_name)

	def export_results(self, results: List[OperationResult], output_dir: str | Path) -> None:
		"""
		Export all operation results to a single Excel workbook with multiple sheets.
		
		Args:
			results: List of OperationResult objects containing flagged rows
			output_dir: Directory where the Excel file will be saved
		"""
		output_path = Path(output_dir).expanduser().resolve()
		output_path.mkdir(parents=True, exist_ok=True)

		timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
		filename = f"flagged_rows_{timestamp}.xlsx"
		excel_file = output_path / filename

		workbook = Workbook()
		# Set proper workbook properties to prevent Excel repair warnings
		workbook.properties.creator = "SAP Automation Tool"
		workbook.properties.title = "Flagged Rows"  # Shortened to avoid warnings
		workbook.iso_dates = True  # Use ISO date format for compatibility
		# Suppress openpyxl's verbose warning about sheet names
		import warnings
		warnings.filterwarnings('ignore', category=UserWarning, module='openpyxl')
		workbook.remove(workbook.active)  # Remove default sheet

		summary_data = []
		sheet_count = 0

		for result in results:
			flagged_count = len(result.flagged_rows)
			
			if flagged_count == 0:
				# Still log but don't create a sheet for empty results
				self._logger.info(
					"[%s] No flagged rows found", result.rule.rule_id()
				)
				summary_data.append({
					"Rule ID": result.rule.rule_id(),
					"Control Title": result.rule.control_title,
					"Table": result.rule.table,
					"Column": result.rule.column,
					"Flagged Rows": 0,
					"Status": "PASSED"
				})
				continue

			# Create a sheet for this rule
			sheet_name = self._sanitize_sheet_name(result.rule.rule_id())
			worksheet = workbook.create_sheet(sheet_name)
			sheet_count += 1

			# Add rule metadata
			worksheet.append(["RULE INFORMATION"])
			worksheet.append(["Rule ID", result.rule.rule_id()])
			worksheet.append(["Control Title", result.rule.control_title])
			worksheet.append(["Control Category", result.rule.control_category])
			worksheet.append(["Table", result.rule.table])
			worksheet.append(["Column", result.rule.column])
			worksheet.append(["Operation", result.rule.operation])
			worksheet.append(["Logic Description", result.rule.logic_description])
			worksheet.append([])  # Empty row

			# Style the header
			header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
			header_font = Font(bold=True, color="FFFFFF")
			for col in range(1, 3):
				cell = worksheet.cell(row=1, column=col)
				cell.fill = header_fill
				cell.font = header_font

			# Add flagged rows data
			worksheet.append(["FLAGGED ROWS"])
			data_start_row = worksheet.max_row + 2

			# Write headers
			headers = list(result.flagged_rows.columns)
			worksheet.append(headers)
			header_row = worksheet.max_row

			# Style data headers
			header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
			header_font = Font(bold=True)
			for col in range(1, len(headers) + 1):
				cell = worksheet.cell(row=header_row, column=col)
				cell.fill = header_fill
				cell.font = header_font
				cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

			# Write data rows
			for row_data in dataframe_to_rows(result.flagged_rows, index=False, header=False):
				worksheet.append(row_data)

			# Auto-adjust column widths
			for col_num, header in enumerate(headers, 1):
				max_width = len(str(header))
				for row in worksheet.iter_rows(min_col=col_num, max_col=col_num):
					for cell in row:
						try:
							if len(str(cell.value)) > max_width:
								max_width = len(str(cell.value))
						except:
							pass
				adjusted_width = min(max_width + 2, 50)
				worksheet.column_dimensions[worksheet.cell(row=1, column=col_num).column_letter].width = adjusted_width

			# Add borders to all data cells
			thin_border = Border(
				left=Side(style='thin'),
				right=Side(style='thin'),
				top=Side(style='thin'),
				bottom=Side(style='thin')
			)
			for row in worksheet.iter_rows(min_row=data_start_row, max_row=worksheet.max_row, min_col=1, max_col=len(headers)):
				for cell in row:
					cell.border = thin_border
					cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)

			self._logger.info(
				"[%s] Exported %d flagged rows to sheet '%s'",
				result.rule.rule_id(),
				flagged_count,
				sheet_name
			)
			summary_data.append({
				"Rule ID": result.rule.rule_id(),
				"Control Title": result.rule.control_title,
				"Table": result.rule.table,
				"Column": result.rule.column,
				"Flagged Rows": flagged_count,
				"Status": "FLAGGED"
			})

		# Add summary sheet
		if summary_data:
			summary_sheet = workbook.create_sheet("SUMMARY", 0)
			summary_df = pd.DataFrame(summary_data)
			
			# Write headers
			summary_sheet.append(list(summary_df.columns))
			header_row = summary_sheet.max_row

			header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
			header_font = Font(bold=True, color="FFFFFF")
			for col in range(1, len(summary_df.columns) + 1):
				cell = summary_sheet.cell(row=header_row, column=col)
				cell.fill = header_fill
				cell.font = header_font
				cell.alignment = Alignment(horizontal="center", vertical="center")

			# Write data
			for _, row_data in summary_df.iterrows():
				summary_sheet.append(list(row_data.values))

			# Color code status
			for row_idx in range(2, summary_sheet.max_row + 1):
				status_cell = summary_sheet.cell(row=row_idx, column=6)  # Status column
				if status_cell.value == "FLAGGED":
					status_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
					status_cell.font = Font(color="9C0006", bold=True)
				else:
					status_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
					status_cell.font = Font(color="006100", bold=True)

			# Auto-adjust summary sheet column widths
			for col_num, header in enumerate(summary_df.columns, 1):
				max_width = len(str(header))
				for row in summary_sheet.iter_rows(min_col=col_num, max_col=col_num):
					for cell in row:
						try:
							if len(str(cell.value)) > max_width:
								max_width = len(str(cell.value))
						except:
							pass
				adjusted_width = min(max_width + 2, 50)
				summary_sheet.column_dimensions[summary_sheet.cell(row=1, column=col_num).column_letter].width = adjusted_width

		# Save workbook with proper settings
		try:
			workbook.save(str(excel_file))
		except Exception as save_error:
			self._logger.error("Error saving workbook: %s", save_error)
			raise
		
		self._logger.info("Exported %d rule results to %s", len(results), excel_file)
		print(f"\n[SUCCESS] Flagged rows exported to: {excel_file}")

	@staticmethod
	def _sanitize_sheet_name(name: str, max_length: int = 31) -> str:
		"""
		Sanitize a name to be a valid Excel sheet name.
		Excel sheet names cannot contain: [ ] : * ? / and must be <= 31 characters
		"""
		invalid_chars = ['[', ']', ':', '*', '?', '/', '\\']
		sanitized = name
		for char in invalid_chars:
			sanitized = sanitized.replace(char, '_')
		
		# Truncate if necessary
		if len(sanitized) > max_length:
			sanitized = sanitized[:max_length]
		
		return sanitized
