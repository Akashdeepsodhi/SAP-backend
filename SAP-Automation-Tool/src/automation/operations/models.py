from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Tuple


_MULTI_SPACE_RE = re.compile(r"\s+")
_PUNCTUATION_RE = re.compile(r"[^0-9A-Za-z]+")


def normalize_operation_text(text: str) -> str:
	if not text:
		return ""
	normalized = (
		text.replace("\u2192", "->")
		.replace("\u2018", "'")
		.replace("\u2019", "'")
		.replace("\u201c", '"')
		.replace("\u201d", '"')
		.strip()
	)
	normalized = _MULTI_SPACE_RE.sub(" ", normalized.lower())
	return normalized


def normalize_table_key(table_name: str) -> str:
	if not table_name:
		return ""
	table = _MULTI_SPACE_RE.sub(" ", table_name.strip().lower())
	return table


def sanitize_identifier(label: str) -> str:
	token = _PUNCTUATION_RE.sub("_", label).strip("_")
	return token.upper()


@dataclass(frozen=True)
class OperationRule:
	index: int
	control_category: str
	control_title: str
	table: str
	column: str
	value: str
	operation: str
	logic_description: str

	@property
	def normalized_operation(self) -> str:
		return normalize_operation_text(self.operation)

	@property
	def normalized_table(self) -> str:
		return normalize_table_key(self.table)

	@property
	def table_tokens(self) -> Tuple[str, ...]:
		raw = self.table or ""
		parts = re.split(r"[+/]", raw)
		return tuple(part.strip() for part in parts if part and part.strip())

	def rule_id(self) -> str:
		category = sanitize_identifier(self.control_category or "UNCATEGORIZED")
		title = sanitize_identifier(self.control_title or f"ROW_{self.index}")
		return f"{category}__{title}__{self.index}"


@dataclass
class OperationResult:
	rule: OperationRule
	flagged_rows: "pd.DataFrame"  # type: ignore[name-defined]

