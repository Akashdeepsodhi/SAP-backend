from __future__ import annotations

from typing import List


def normalize_table_name(value: str) -> str:
	name = value.strip()
	if "(" in name:
		name = name.split("(", 1)[0]
	return name.strip().upper()


def parse_field_list(raw: str) -> List[str]:
	if not raw or raw.lower() == "nan":
		return []
	result: List[str] = []
	for token in str(raw).split(","):
		field = token.strip().split(":", 1)[0].strip().upper()
		if field:
			result.append(field)
	return result