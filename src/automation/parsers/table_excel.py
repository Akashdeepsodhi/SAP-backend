from __future__ import annotations

from typing import Dict, List, Set, Tuple

import pandas as pd

from ..core.logging_config import get_logger


class TableExcelParser:

	def __init__(self, logger_name: str = "sap_control_automation.table_parser") -> None:
		self._logger = get_logger(logger_name)

	def get_columns(self, excel_path: str) -> Set[str]:
		df = pd.read_excel(excel_path, nrows=0)
		columns = {str(c).strip().upper() for c in df.columns}
		self._logger.info("Read %d columns from %s", len(columns), excel_path)
		return columns

	def parse_table(
		self,
		excel_path: str,
		sheet_name: str | int = 0,
		header_row: int | None = 0,
		strip_headers: bool = True,
	) -> Tuple[List[str], Dict[str, List]]:
		header_idx = header_row if header_row is not None else 0
		df = pd.read_excel(excel_path, sheet_name=sheet_name, header=header_idx)

		raw_headers = list(df.columns)
		headers: List[str] = []
		header_counts: Dict[str, int] = {}

		for raw_header in raw_headers:
			if pd.isna(raw_header):
				clean_header = ""
			else:
				clean_header = str(raw_header)
				if strip_headers:
					clean_header = clean_header.replace("\n", " ").strip()

			if clean_header in header_counts:
				header_counts[clean_header] += 1
				unique_header = f"{clean_header}_{header_counts[clean_header]}"
				self._logger.warning(
					"Duplicate header '%s' found in %s; renamed to '%s'",
					clean_header,
					excel_path,
					unique_header,
				)
				headers.append(unique_header)
			else:
				header_counts[clean_header] = 0
				headers.append(clean_header)

		data_by_column: Dict[str, List] = {}
		for header, (_, column_series) in zip(headers, df.items()):
			data_by_column[header] = column_series.tolist()

		self._logger.info(
			"Parsed table from %s (sheet=%s) with %d headers and %d rows",
			excel_path,
			sheet_name,
			len(headers),
			len(next(iter(data_by_column.values()), [])),
		)
		return headers, data_by_column

	def find_empty_cells(self, excel_path: str, required_fields: Set[str]) -> Dict[str, List[int]]:
		# Read only required columns to reduce memory usage
		df = pd.read_excel(excel_path, usecols=list(required_fields))
		result: Dict[str, List[int]] = {}
		for field in required_fields:
			series = df[field]
			mask = series.isna() | (series.astype(str).str.strip() == "")
			if mask.any():
				# Excel rows are 1-based and include header; pandas index 0 corresponds to Excel row 2
				rows = [int(i) + 2 for i in df.index[mask].tolist()]
				result[field] = rows
		return result

