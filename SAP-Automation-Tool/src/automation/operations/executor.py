from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Callable, Dict, Iterable, Mapping, Protocol, Sequence

import pandas as pd

from ..core.logging_config import get_logger
from .definitions import OperationDefinition, OPERATION_DEFINITIONS
from .models import OperationResult, OperationRule, normalize_operation_text, normalize_table_key, sanitize_identifier


class OperationExecutionError(RuntimeError):
	"""Raised when an operation rule cannot be executed."""


class OperationDataProvider(Protocol):
	def get_table(self, table_name: str) -> pd.DataFrame:
		...


class DictOperationDataProvider:

	def __init__(self, tables: Mapping[str, pd.DataFrame]) -> None:
		self._tables: Dict[str, pd.DataFrame] = {}
		self._composite_cache: Dict[str, pd.DataFrame] = {}
		for key, df in tables.items():
			self.add_table(key, df)

	def add_table(self, name: str, df: pd.DataFrame) -> None:
		norm = normalize_table_key(name)
		self._tables[norm] = df
		self._composite_cache.pop(norm, None)

	def get_table(self, table_name: str) -> pd.DataFrame:
		norm = normalize_table_key(table_name)
		if norm in self._tables:
			return self._tables[norm]
		if norm in self._composite_cache:
			return self._composite_cache[norm]

		composite = self._build_composite(norm)
		if composite is not None:
			self._composite_cache[norm] = composite
			return composite
		raise OperationExecutionError(f"Table '{table_name}' (normalized '{norm}') not found in provider")

	def _build_composite(self, norm_table: str) -> pd.DataFrame | None:
		usr02_agr = normalize_table_key("USR02 + AGR_USERS")
		if norm_table == usr02_agr:
			usr02 = self._tables.get(normalize_table_key("USR02"))
			agr_users = self._tables.get(normalize_table_key("AGR_USERS"))
			if usr02 is None or agr_users is None:
				raise OperationExecutionError(
					"Composite table 'USR02 + AGR_USERS' requires both 'USR02' and 'AGR_USERS' datasets"
				)
			join_columns = [col for col in ("BNAME", "USER", "USERNAME") if col in usr02.columns and col in agr_users.columns]
			if not join_columns:
				common = list(set(usr02.columns).intersection(set(agr_users.columns)))
				if not common:
					raise OperationExecutionError(
						"Unable to build composite 'USR02 + AGR_USERS'; no common columns between datasets"
					)
				join_columns = common
			df = usr02.merge(agr_users, on=join_columns, how="left", suffixes=("", "_AGR_USERS"))
			return df

		if norm_table == normalize_table_key("AGR_USERS + HR mapping"):
			raise OperationExecutionError(
				"Composite table 'AGR_USERS + HR mapping' not supplied. Provide a pre-joined dataset via "
				"`--table \"AGR_USERS + HR mapping=path.xlsx\"`."
			)
		return None


def _coerce_set(values: Iterable[str] | None, *, transform: Callable[[str], str] | None = None) -> set[str]:
	if values is None:
		return set()
	result: set[str] = set()
	for value in values:
		if value is None:
			continue
		item = str(value).strip()
		if not item:
			continue
		if transform:
			item = transform(item)
		result.add(item)
	return result


def _coerce_timedelta(value: object | None) -> pd.Timedelta | None:
	if value is None:
		return None
	if isinstance(value, pd.Timedelta):
		return value
	if isinstance(value, (int, float)):
		return pd.Timedelta(days=float(value))
	if isinstance(value, str):
		text = value.strip()
		if not text:
			return None
		match = re.match(r"(?P<count>[0-9]+)\s*(?P<unit>day|days|hour|hours|minute|minutes)", text, flags=re.I)
		if match:
			count = float(match.group("count"))
			unit = match.group("unit").lower()
			if unit.startswith("day"):
				return pd.Timedelta(days=count)
			if unit.startswith("hour"):
				return pd.Timedelta(hours=count)
			if unit.startswith("minute"):
				return pd.Timedelta(minutes=count)
		raise ValueError(f"Unable to parse duration from '{value}'")
	raise TypeError(f"Unsupported duration type: {type(value)!r}")


@dataclass
class OperationExecutionContext:
	today: pd.Timestamp | None = None
	authorized_company_codes: Iterable[str] | None = None
	sensitive_tcodes: Iterable[str] | None = None
	additional_sensitive_tcodes: Iterable[str] | None = None
	basis_admin_users: Iterable[str] | None = None
	firefighter_ids: Iterable[str] | None = None
	allowed_assignment_duration: pd.Timedelta | int | float | str | None = None
	firefighter_log_checker: Callable[[pd.DataFrame, OperationRule], pd.Series] | None = None
	custom_rule_handlers: Mapping[str, Callable[[pd.DataFrame, OperationRule, "OperationExecutionContext"], pd.Series]] = field(default_factory=dict)
	extra_variables: Mapping[str, object] | None = None

	def __post_init__(self) -> None:
		self.today = (self.today or pd.Timestamp.utcnow()).normalize()
		if isinstance(self.today, pd.Timestamp) and self.today.tzinfo is not None:
			self.today = self.today.tz_localize(None)
		self.authorized_company_codes = _coerce_set(self.authorized_company_codes, transform=str.upper)
		combined_sensitive = []
		if self.sensitive_tcodes:
			combined_sensitive.extend(self.sensitive_tcodes)
		if self.additional_sensitive_tcodes:
			combined_sensitive.extend(self.additional_sensitive_tcodes)
		self.sensitive_tcodes = _coerce_set(combined_sensitive, transform=str.upper)
		self.basis_admin_users = _coerce_set(self.basis_admin_users, transform=str.upper)
		self.firefighter_ids = _coerce_set(self.firefighter_ids, transform=str.upper)
		if self.allowed_assignment_duration is not None:
			self.allowed_assignment_duration = _coerce_timedelta(self.allowed_assignment_duration)
		if self.extra_variables is None:
			self.extra_variables = {}

	def get_extra_variable(self, key: str, default: object | None = None) -> object | None:
		if not self.extra_variables:
			return default
		return self.extra_variables.get(key, default)

	def get_custom_handler(self, rule: OperationRule) -> Callable[[pd.DataFrame, OperationRule, "OperationExecutionContext"], pd.Series] | None:
		if not self.custom_rule_handlers:
			return None
		return self.custom_rule_handlers.get(rule.rule_id())


class OperationExecutor:

	def __init__(
		self,
		data_provider: OperationDataProvider,
		context: OperationExecutionContext | None = None,
		logger_name: str = "sap_control_automation.operation_executor",
		operation_definitions: Sequence[OperationDefinition] | None = None,
	) -> None:
		self._provider = data_provider
		self._context = context or OperationExecutionContext()
		self._logger = get_logger(logger_name)
		definitions = tuple(operation_definitions or OPERATION_DEFINITIONS)
		self._definition_list: Sequence[OperationDefinition] = definitions
		self._definitions_by_key: Dict[str, OperationDefinition] = {
			normalize_operation_text(definition.operation_text): definition for definition in definitions
		}

	def execute_rule(self, rule: OperationRule) -> OperationResult:
		df = self._provider.get_table(rule.table)
		definition = self._definitions_by_key.get(rule.normalized_operation)
		if definition is None:
			custom = self._context.get_custom_handler(rule)
			if custom is None:
				raise OperationExecutionError(f"No handler registered for operation '{rule.operation}'")
			mask = custom(df, rule, self._context)
		else:
			mask = definition.handler(self, df, rule)

		if mask.dtype != bool:
			raise OperationExecutionError(f"Handler for rule '{rule.operation}' did not return boolean mask")

		flagged = df.loc[mask].copy()
		return OperationResult(rule=rule, flagged_rows=flagged)

	def execute_many(self, rules: Sequence[OperationRule]) -> list[OperationResult]:
		results: list[OperationResult] = []
		for rule in rules:
			try:
				result = self.execute_rule(rule)
				results.append(result)
			except Exception as exc:  # pragma: no cover - bubbled to caller
				self._logger.error(
					"Failed to execute rule %s (%s): %s",
					rule.rule_id(),
					rule.operation,
					exc,
					exc_info=self._logger.isEnabledFor(10),
				)
				raise
		return results

	def list_operation_definitions(self) -> Sequence[OperationDefinition]:
		return self._definition_list

	def get_operation_fields(self, operation_text: str) -> tuple[str, ...] | None:
		key = normalize_operation_text(operation_text)
		definition = self._definitions_by_key.get(key)
		return definition.fields if definition else None

	# --- Helper utilities -------------------------------------------------

	def get_series(self, df: pd.DataFrame, *candidates: str, required: bool = True) -> pd.Series:
		if not candidates:
			raise ValueError("No column candidates provided")
		column_lookup = self._build_column_lookup(df)
		for candidate in candidates:
			if not candidate:
				continue
			key = sanitize_identifier(candidate)
			if key in column_lookup:
				return column_lookup[key]

		if required:
			raise OperationExecutionError(
				f"None of the candidate columns {candidates} found in dataframe columns {list(df.columns)}"
			)
		return pd.Series(dtype=object)

	@staticmethod
	def _build_column_lookup(df: pd.DataFrame) -> Dict[str, pd.Series]:
		lookup: Dict[str, pd.Series] = {}
		for column in df.columns:
			series = df[column]
			token = sanitize_identifier(column)
			if token not in lookup:
				lookup[token] = series

			# Additional synonyms
			no_parentheses = column.split("(", 1)[0].strip()
			if no_parentheses and sanitize_identifier(no_parentheses) not in lookup:
				lookup[sanitize_identifier(no_parentheses)] = series

			if "/" in column:
				for part in column.split("/"):
					part_token = sanitize_identifier(part)
					if part_token not in lookup:
						lookup[part_token] = series
		return lookup

	def string_series(self, series: pd.Series) -> pd.Series:
		return series.astype(str).str.strip()

	def numeric_series(self, series: pd.Series) -> pd.Series:
		return pd.to_numeric(series, errors="coerce")

	def datetime_series(self, series: pd.Series) -> pd.Series:
		result = pd.to_datetime(series, errors="coerce")
		if hasattr(result.dt, "tz") and result.dt.tz is not None:
			result = result.dt.tz_localize(None)  # type: ignore[assignment]
		return result

	def today(self) -> pd.Timestamp:
		return self._context.today  # type: ignore[return-value]

	def require_authorized_company_codes(self) -> set[str]:
		if not self._context.authorized_company_codes:
			raise OperationExecutionError("Authorized company codes not provided in context")
		return set(self._context.authorized_company_codes)

	def sensitive_tcodes_with(self, defaults: Iterable[str]) -> set[str]:
		values = set(item.upper() for item in defaults)
		values.update(self._context.sensitive_tcodes or set())
		if not values:
			raise OperationExecutionError("Sensitive TCODE list is empty")
		return values

	def require_basis_admin_users(self) -> set[str]:
		if not self._context.basis_admin_users:
			raise OperationExecutionError("Basis administrator user list not provided in context")
		return set(self._context.basis_admin_users)

	def require_firefighter_ids(self) -> set[str]:
		if not self._context.firefighter_ids:
			raise OperationExecutionError("Firefighter IDs not provided in context")
		return set(self._context.firefighter_ids)

	def require_allowed_assignment_duration(self) -> pd.Timedelta:
		if not self._context.allowed_assignment_duration:
			raise OperationExecutionError("Allowed assignment duration not provided in context")
		return self._context.allowed_assignment_duration

	def resolve_no_log_entry_mask(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		if self._context.firefighter_log_checker:
			mask = self._context.firefighter_log_checker(df, rule)
			if mask.dtype != bool:
				raise OperationExecutionError("Custom firefighter log checker must return boolean series")
			return mask

		column_lookup = self._build_column_lookup(df)
		for candidate in ("NO_LOG_ENTRY", "NOLOGENTRY"):
			if candidate in column_lookup:
				return column_lookup[candidate].astype(bool)
		for candidate in ("HAS_LOG_ENTRY", "HASLOGENTRY"):
			if candidate in column_lookup:
				return ~column_lookup[candidate].astype(bool)
		for candidate in ("LOG_ENTRY_COUNT", "LOGCOUNT", "LOG_ENTRIES", "LOGENTRYCOUNT"):
			if candidate in column_lookup:
				return column_lookup[candidate].fillna(0).astype(float) <= 0

		justification = column_lookup.get("JUSTIFICATION")
		if justification is not None:
			series = self.string_series(justification)
			return series.str.contains("missing", case=False, na=True)

		raise OperationExecutionError(
			"Unable to determine log entry indicator for firefighter control; "
			"provide 'firefighter_log_checker' in context or include a suitable column"
		)

