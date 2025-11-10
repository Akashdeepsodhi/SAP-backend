from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Set, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

from ..core.logging_config import get_logger
from ..parsers.table_excel import TableExcelParser
from ..core.errors import MandatoryFieldMissingError, TableFileNotFoundError, MandatoryFieldEmptyError


class MandatoryFieldValidator:

	def __init__(self, logger_name: str = "sap_control_automation.validator") -> None:
		self._logger = get_logger(logger_name)
		self._table_parser = TableExcelParser(logger_name=f"{logger_name}.table")

	def validate_folder(self, table_to_fields: Dict[str, List[str]], folder: str | Path, *, workers: int = 4, fail_fast: bool = False) -> None:
		root = Path(folder)
		if not root.exists() or not root.is_dir():
			raise FileNotFoundError(f"Tables folder not found: {root}")

		def process(table: str, required_fields: List[str]) -> Tuple[str, None]:
			file_path = root / f"{table}.xlsx"
			if not file_path.exists():
				self._logger.error("Missing Excel file for table %s at %s", table, file_path)
				raise TableFileNotFoundError(f"Missing table file: {file_path}")

			actual_columns = self._table_parser.get_columns(str(file_path))
			required_set = set(required_fields)
			self._validate_table(table, required_set, actual_columns)

			# Check for empty cells in each mandatory column
			empties = self._table_parser.find_empty_cells(str(file_path), required_set)
			if empties:
				messages = [f"{field}: {len(rows)} empties at rows {rows[:10]}" for field, rows in empties.items()]
				joined = "; ".join(messages)
				self._logger.error("%s: empty mandatory cells -> %s", table, joined)
				raise MandatoryFieldEmptyError(f"{table}: empty mandatory cells found -> {joined}")
			return (table, None)

		workers = max(1, int(workers))
		if workers == 1:
			for table, required_fields in table_to_fields.items():
				process(table, required_fields)
			return

		with ThreadPoolExecutor(max_workers=workers) as executor:
			futures = {executor.submit(process, table, fields): table for table, fields in table_to_fields.items()}
			for future in as_completed(futures):
				try:
					future.result()
				except Exception:
					if fail_fast:
						executor.shutdown(cancel_futures=True)
						raise
					# else: continue collecting other results; errors were already logged

	def _validate_table(self, table: str, required: Set[str], actual: Set[str]) -> None:
		missing = sorted(list(required.difference(actual)))
		unexpected = sorted(list(actual.difference(required)))

		if missing:
			self._logger.error("%s: missing mandatory fields: %s", table, ", ".join(missing))
			raise MandatoryFieldMissingError(f"{table}: missing mandatory fields: {', '.join(missing)}")

		if unexpected:
			self._logger.warning("%s: found extra non-mandatory columns: %s", table, ", ".join(unexpected))

		self._logger.info("%s: all mandatory fields present (%d)", table, len(required))
