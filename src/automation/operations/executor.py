from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Callable, Dict, Iterable, Mapping, Protocol, Sequence

import pandas as pd

from ..core.logging_config import get_logger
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
	) -> None:
		self._provider = data_provider
		self._context = context or OperationExecutionContext()
		self._logger = get_logger(logger_name)
		self._dispatch: Dict[str, Callable[[pd.DataFrame, OperationRule], pd.Series]] = {
			normalize_operation_text("IF TRDAT < (TODAY - 90) → FLAG"): self._op_inactive_logins,
			normalize_operation_text("IF UFLAG = 64 AND AGR_NAME NOT NULL → FLAG"): self._op_locked_users_with_roles,
			normalize_operation_text("IF (TODAY - PWDCHGDATE) > 90 → FLAG"): self._op_password_age,
			normalize_operation_text("IF Dept(User) ≠ Dept(Role) → FLAG"): self._op_department_mismatch_role,
			normalize_operation_text("IF Dept(User) ≠ Role.Department → FLAG"): self._op_department_mismatch_role_department,
			normalize_operation_text("IF BUKRS NOT IN Authorized_List → FLAG"): self._op_bukrs_not_authorized,
			normalize_operation_text("IF FIELD_VALUE = '*' → FLAG"): self._op_field_value_wildcard,
			normalize_operation_text("IF OBJCT IN ('S_TCODE', 'S_TABU_DIS', 'F_BKPF_BLA', 'S_USER_AGR') AND FIELD_VALUE = '*' → FLAG"): self._op_object_with_wildcard,
			normalize_operation_text("IF TCODE IN (FB01, F-02, SE16N, SU01, OB52, etc.) → FLAG"): self._op_sensitive_tcodes,
			normalize_operation_text("IF TCODE IN (SPRO, SE38, SE80) AND User ≠ Basis_Admin → FLAG"): self._op_basis_admin_check,
			normalize_operation_text("IF DICBERCLS = '*' AND ACTVT = '02' → FLAG"): self._op_table_authorization_wildcard,
			normalize_operation_text("IF BUKRS = '*' → FLAG"): self._op_bukrs_wildcard,
			normalize_operation_text("IF ACTVT IN ('02', '05') → FLAG"): self._op_role_maintenance_activity,
			normalize_operation_text("IF AGR_NAME IN ('SAP_ALL', 'SAP_NEW') → FLAG"): self._op_powerful_roles,
			normalize_operation_text("IF USERID = Firefighter_ID AND No Log Entry → FLAG"): self._op_firefighter_no_log,
			normalize_operation_text("IF VALID_TO IS NULL OR VALID_TO < TODAY → FLAG"): self._op_role_expired,
			normalize_operation_text("IF COUNT(USTYP = 'A') > 1 per Personnel No. → FLAG"): self._op_multiple_dialog_users,
			normalize_operation_text("IF Personnel_No repeated across BNAME → FLAG"): self._op_personnel_assigned_to_multiple_users,
			normalize_operation_text("IF CREATED_BY NOT IN ('GRC_SYSTEM', 'IDM_USER') → FLAG"): self._op_manual_role_assignment,
			normalize_operation_text("IF DATE_TO - DATE_FROM > [Allowed Duration] → FLAG"): self._op_assignment_duration,
		}

	def execute_rule(self, rule: OperationRule) -> OperationResult:
		df = self._provider.get_table(rule.table)
		handler = self._dispatch.get(rule.normalized_operation)
		if handler is None:
			custom = self._context.get_custom_handler(rule)
			if custom is None:
				raise OperationExecutionError(f"No handler registered for operation '{rule.operation}'")

			mask = custom(df, rule, self._context)
		else:
			mask = handler(df, rule)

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

	# --- Helper utilities -------------------------------------------------

	def _get_series(self, df: pd.DataFrame, *candidates: str, required: bool = True) -> pd.Series:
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

	def _string_series(self, series: pd.Series) -> pd.Series:
		return series.astype(str).str.strip()

	def _numeric_series(self, series: pd.Series) -> pd.Series:
		return pd.to_numeric(series, errors="coerce")

	def _datetime_series(self, series: pd.Series) -> pd.Series:
		result = pd.to_datetime(series, errors="coerce")
		if hasattr(result.dt, "tz") and result.dt.tz is not None:
			result = result.dt.tz_localize(None)  # type: ignore[assignment]
		return result

	def _today(self) -> pd.Timestamp:
		return self._context.today  # type: ignore[return-value]

	def _operation_requires_authorized_company_codes(self) -> set[str]:
		if not self._context.authorized_company_codes:
			raise OperationExecutionError("Authorized company codes not provided in context")
		return set(self._context.authorized_company_codes)

	def _operation_requires_sensitive_tcodes(self, defaults: Iterable[str]) -> set[str]:
		values = set(item.upper() for item in defaults)
		values.update(self._context.sensitive_tcodes or set())
		if not values:
			raise OperationExecutionError("Sensitive TCODE list is empty")
		return values

	def _operation_requires_basis_admin_users(self) -> set[str]:
		if not self._context.basis_admin_users:
			raise OperationExecutionError("Basis administrator user list not provided in context")
		return set(self._context.basis_admin_users)

	def _operation_requires_firefighter_ids(self) -> set[str]:
		if not self._context.firefighter_ids:
			raise OperationExecutionError("Firefighter IDs not provided in context")
		return set(self._context.firefighter_ids)

	def _resolve_no_log_entry_mask(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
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
			series = self._string_series(justification)
			return series.str.contains("missing", case=False, na=True)

		raise OperationExecutionError(
			"Unable to determine log entry indicator for firefighter control; "
			"provide 'firefighter_log_checker' in context or include a suitable column"
		)

	# --- Operation handlers -----------------------------------------------

	def _op_inactive_logins(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		last_login = self._datetime_series(self._get_series(df, "TRDAT", "LAST LOGIN DATE"))
		cutoff = self._today() - pd.Timedelta(days=90)
		return last_login < cutoff

	def _op_locked_users_with_roles(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		uflag = self._numeric_series(self._get_series(df, "UFLAG", "USER LOCK INDICATOR"))
		agr_name = self._string_series(self._get_series(df, "AGR_NAME"))
		return (uflag == 64) & agr_name.ne("")

	def _op_password_age(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		try:
			password_change = self._datetime_series(self._get_series(df, "PWDCHGDATE", "PASSWORD CHANGED", "PASSWORD CHANGE DATE"))
		except OperationExecutionError:
			password_change = self._datetime_series(self._get_series(df, "LTIME"))
		valid = password_change.notna()
		age = self._today() - password_change
		return valid & (age > pd.Timedelta(days=90))

	def _op_department_mismatch_role(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		user_dept = self._string_series(
			self._get_series(df, "DEPT(USER)", "USER DEPT", "USER_DEPT", "DEPT USER", "USER DEPARTMENT")
		)
		role_dept = self._string_series(
			self._get_series(df, "DEPT(ROLE)", "ROLE DEPT", "ROLE_DEPT", "DEPT ROLE", "ROLE DEPARTMENT")
		)
		valid = user_dept.ne("") & role_dept.ne("")
		return valid & user_dept.str.upper().ne(role_dept.str.upper())

	def _op_department_mismatch_role_department(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		user_dept = self._string_series(
			self._get_series(df, "DEPT(USER)", "USER DEPT", "USER_DEPARTMENT", "DEPT USER")
		)
		role_dept = self._string_series(
			self._get_series(df, "ROLE.DEPARTMENT", "ROLE DEPARTMENT", "ROLE_DEPT")
		)
		valid = user_dept.ne("") & role_dept.ne("")
		return valid & user_dept.str.upper().ne(role_dept.str.upper())

	def _op_bukrs_not_authorized(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		authorized = self._operation_requires_authorized_company_codes()
		bukrs = self._string_series(self._get_series(df, "BUKRS", "FIELD BUKRS"))
		non_empty = bukrs.ne("")
		return non_empty & ~bukrs.str.upper().isin(authorized)

	def _op_field_value_wildcard(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		field_value = self._string_series(self._get_series(df, "FIELD VALUE", "FIELD_VALUE"))
		return field_value == "*"

	def _op_object_with_wildcard(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		objct = self._string_series(self._get_series(df, "OBJCT"))
		field_value = self._string_series(self._get_series(df, "FIELD VALUE", "FIELD_VALUE"))
		targets = {"S_TCODE", "S_TABU_DIS", "F_BKPF_BLA", "S_USER_AGR"}
		return objct.str.upper().isin(targets) & (field_value == "*")

	def _op_sensitive_tcodes(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		defaults = ["FB01", "F-02", "SE16N", "SU01", "OB52"]
		targets = self._operation_requires_sensitive_tcodes(defaults)
		tcode = self._string_series(self._get_series(df, "TCODE", "S_TCODE"))
		return tcode.str.upper().isin(targets)

	def _op_basis_admin_check(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		targets = {"SPRO", "SE38", "SE80"}
		tcode = self._string_series(self._get_series(df, "TCODE", "S_TCODE"))
		user = self._string_series(self._get_series(df, "USER", "USERNAME", "BNAME"))
		basis_admins = self._operation_requires_basis_admin_users()
		return tcode.str.upper().isin(targets) & ~user.str.upper().isin(basis_admins)

	def _op_table_authorization_wildcard(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		objct = self._string_series(self._get_series(df, "OBJCT"))
		dicbercls = self._string_series(self._get_series(df, "DICBERCLS"))
		actvt = self._string_series(self._get_series(df, "ACTVT"))
		return (objct.str.upper() == "S_TABU_DIS") & (dicbercls == "*") & actvt.str.upper().eq("02")

	def _op_bukrs_wildcard(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		objct = self._string_series(self._get_series(df, "OBJCT"))
		bukrs = self._string_series(self._get_series(df, "BUKRS", "FIELD BUKRS"))
		return (objct.str.upper() == "F_BKPF_BUK") & (bukrs == "*")

	def _op_role_maintenance_activity(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		objct = self._string_series(self._get_series(df, "OBJCT"))
		actvt = self._string_series(self._get_series(df, "ACTVT"))
		return (objct.str.upper() == "S_USER_AGR") & actvt.str.upper().isin({"02", "05"})

	def _op_powerful_roles(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		agr_name = self._string_series(self._get_series(df, "AGR_NAME"))
		return agr_name.str.upper().isin({"SAP_ALL", "SAP_NEW"})

	def _op_firefighter_no_log(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		firefighter_ids = self._operation_requires_firefighter_ids()
		userid = self._string_series(self._get_series(df, "USERID", "USER ID", "BNAME", "USERNAME"))
		no_log_mask = self._resolve_no_log_entry_mask(df, rule)
		return userid.str.upper().isin(firefighter_ids) & no_log_mask

	def _op_role_expired(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		valid_to = self._datetime_series(self._get_series(df, "VALID_TO", "VALID TO"))
		return valid_to.isna() | (valid_to < self._today())

	def _op_multiple_dialog_users(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		ustyp = self._string_series(self._get_series(df, "USTYP"))
		personnel = self._string_series(self._get_series(df, "PERSONNEL_NO", "PERNR", "PERSONNEL NUMBER"))
		is_dialog = ustyp.str.upper() == "A"
		counts = is_dialog.groupby(personnel).transform("sum")
		return is_dialog & (counts > 1)

	def _op_personnel_assigned_to_multiple_users(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		personnel = self._string_series(self._get_series(df, "PERSONNEL_NO", "PERNR", "PERSONNEL NUMBER"))
		bname = self._string_series(self._get_series(df, "BNAME", "USERNAME", "USER"))
		valid = personnel.ne("") & bname.ne("")
		unique_users = bname.groupby(personnel).transform("nunique")
		return valid & (unique_users > 1)

	def _op_manual_role_assignment(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		created_by = self._string_series(self._get_series(df, "CREATED_BY", "CREATED BY"))
		return ~created_by.str.upper().isin({"GRC_SYSTEM", "IDM_USER"})

	def _op_assignment_duration(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
		if not self._context.allowed_assignment_duration:
			raise OperationExecutionError("Allowed assignment duration not provided in context")
		date_from = self._datetime_series(self._get_series(df, "DATE_FROM", "DATE FROM"))
		date_to = self._datetime_series(self._get_series(df, "DATE_TO", "DATE TO")).fillna(self._today())
		duration = date_to - date_from
		return date_from.notna() & (duration > self._context.allowed_assignment_duration)

