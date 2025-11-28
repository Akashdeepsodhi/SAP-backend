from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Protocol, Set, Tuple


class MappingParser(Protocol):

	def parse(self, excel_path: str) -> Tuple[Dict[str, str], Dict[str, List[str]]]:
		...


class TableParser(Protocol):

	def get_columns(self, excel_path: str) -> Set[str]:
		...


class Validator(Protocol):

	def validate_folder(self, table_to_fields: Dict[str, List[str]], folder: str | Path, *, workers: int = 4, fail_fast: bool = False) -> None:
		...
