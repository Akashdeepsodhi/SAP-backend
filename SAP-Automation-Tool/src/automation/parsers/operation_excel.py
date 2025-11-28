from __future__ import annotations

from typing import Iterable, List

import pandas as pd

from ..core.logging_config import get_logger
from ..operations.models import OperationRule 


class OperationExcelParser:

	def __init__(self, logger_name: str = "sap_control_automation.operation_parser") -> None:
		self._logger = get_logger(logger_name)

	def parse(self, excel_path: str, *, sheet_name: str = "FI") -> List[OperationRule]:
		df = pd.read_excel(excel_path, sheet_name=sheet_name, header=1)
		df = df.rename(columns=lambda c: str(c).strip())

		required = {"Control Category", "Control Title", "Table", "Column", "Operation"}
		missing = required.difference(df.columns)
		if missing:
			raise ValueError(f"Operation Excel missing required columns: {sorted(missing)}")

		rules: List[OperationRule] = []
		for index, row in df.iterrows():
			if self._is_empty_row(row.values):
				continue
			operation = str(row.get("Operation", "")).strip()
			if not operation:
				self._logger.debug("Skipping row %s without operation", index)
				continue
			rule = OperationRule(
				index=int(index),
				control_category=str(row.get("Control Category", "")).strip(),
				control_title=str(row.get("Control Title", "")).strip(),
				table=str(row.get("Table", "")).strip(),
				column=str(row.get("Column", "")).strip(),
				value=str(row.get("Value", "")).strip(),
				operation=operation,
				logic_description=str(row.get("Logic Description (for reference)", "")).strip(),
			)
			rules.append(rule)

		self._logger.info("Parsed %d operation rules from %s", len(rules), excel_path)
		return rules

	@staticmethod
	def _is_empty_row(values: Iterable[object]) -> bool:
		for value in values:
			if pd.notna(value) and str(value).strip():
				return False
		return True

