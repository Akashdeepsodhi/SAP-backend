from __future__ import annotations

from typing import Dict, List, Tuple

import yaml

from ..core.logging_config import get_logger


class MappingYamlLoader:

	def __init__(self, logger_name: str = "sap_control_automation.yaml_loader") -> None:
		self._logger = get_logger(logger_name)

	def load(self, yaml_path: str) -> Tuple[Dict[str, List[str]], Dict[str, List[str]]]:
		with open(yaml_path, "r", encoding="utf-8") as f:
			data = yaml.safe_load(f) or {}

		controls = data.get("controls", [])
		tables = data.get("tables", {})

		# controls may be a list of {control_title, table} or {control_title, tables: []}
		control_to_tables: Dict[str, List[str]] = {}
		table_to_fields: Dict[str, List[str]] = {}

		for c in controls:
			control_title = str(c.get("control_title", "")).strip()
			if not control_title:
				continue
			if "tables" in c and isinstance(c["tables"], list):
				tables_list = [str(t).strip().upper() for t in c["tables"] if str(t).strip()]
				control_to_tables[control_title] = list(dict.fromkeys(tables_list))
			else:
				table = str(c.get("table", "")).strip().upper()
				if table:
					control_to_tables[control_title] = [table]

		for table_name, payload in tables.items():
			fields = [str(x).strip().upper() for x in (payload or {}).get("mandatory_fields", [])]
			table_to_fields[str(table_name).strip().upper()] = list(dict.fromkeys([f for f in fields if f]))

		self._logger.info("Loaded YAML config: %d controls, %d tables", len(control_to_tables), len(table_to_fields))
		return control_to_tables, table_to_fields


