from __future__ import annotations

from typing import Dict, List, Tuple

import pandas as pd

from ..core.logging_config import get_logger
from ..core.utils import normalize_table_name, parse_field_list
from ..core.errors import MappingParseError


class MappingExcelParser:

	def __init__(self, logger_name: str = "sap_control_automation.mapping_parser") -> None:
		self._logger = get_logger(logger_name)

	def parse(self, excel_path: str) -> Tuple[Dict[str, str], Dict[str, List[str]]]:
		df = pd.read_excel(excel_path)

		required_columns = {"Control Title", "Table", "Mandatory_Fields"}
		missing = required_columns.difference(set(df.columns))
		if missing:
			raise MappingParseError(f"Mapping Excel missing required columns: {sorted(missing)}")

		control_to_table: Dict[str, str] = {}
		table_to_fields: Dict[str, List[str]] = {}

		for _, row in df.iterrows():
			control_title = str(row["Control Title"]).strip()
			raw_table = str(row["Table"]).strip()
			table_name = normalize_table_name(raw_table)
			raw_fields = str(row["Mandatory_Fields"]).strip()
			field_names = parse_field_list(raw_fields)

			if not control_title or not table_name:
				self._logger.warning("Skipping row with empty control or table: %s", row.to_dict())
				continue

			control_to_table[control_title] = table_name
			if table_name not in table_to_fields:
				table_to_fields[table_name] = []
			table_to_fields[table_name].extend(field_names)

		for table, fields in table_to_fields.items():
			seen = set()
			normalized: List[str] = []
			for f in fields:
				if f not in seen and f:
					seen.add(f)
					normalized.append(f)
			table_to_fields[table] = normalized

		self._logger.info("Parsed %d controls and %d tables from mapping", len(control_to_table), len(table_to_fields))
		return control_to_table, table_to_fields

