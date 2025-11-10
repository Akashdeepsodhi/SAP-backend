from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Set


@dataclass(frozen=True)
class ControlMapping:

	control_title: str
	table_name: str
	mandatory_fields: List[str]


TableToFields = Dict[str, Set[str]]
ControlToTable = Dict[str, str]