from __future__ import annotations

from pathlib import Path

from ..core.logging_config import get_logger
from ..validation.mandatory_validator import MandatoryFieldValidator
from ..core.interfaces import Validator
from ..config.yaml_loader import MappingYamlLoader


class ControlAutomationService:

	def __init__(self, loader: MappingYamlLoader | None = None, validator: Validator | None = None) -> None:
		self._logger = get_logger("sap_control_automation.service")
		# Runtime mapping source is YAML; excel parser is removed from runtime path
		self._loader = loader or MappingYamlLoader()
		self._validator = validator or MandatoryFieldValidator()

	def build_maps(self, mapping_yaml_path: str):
		return self._loader.load(mapping_yaml_path)

	def validate_tables(self, mapping_yaml_path: str, tables_folder: str | Path, *, workers: int = 6, fail_fast: bool = False) -> None:
		_, table_to_fields = self._loader.load(mapping_yaml_path)
		self._validator.validate_folder(table_to_fields, tables_folder, workers=workers, fail_fast=fail_fast)
