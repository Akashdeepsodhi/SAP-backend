from __future__ import annotations

from typing import Dict, List, Set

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

