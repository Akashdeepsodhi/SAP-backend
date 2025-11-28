from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Protocol, Sequence

import pandas as pd

from .models import OperationRule


class OperationHelper(Protocol):
	def get_series(self, df: pd.DataFrame, *candidates: str, required: bool = True) -> pd.Series: ...
	def string_series(self, series: pd.Series) -> pd.Series: ...
	def numeric_series(self, series: pd.Series) -> pd.Series: ...
	def datetime_series(self, series: pd.Series) -> pd.Series: ...
	def today(self) -> pd.Timestamp: ...
	def require_authorized_company_codes(self) -> set[str]: ...
	def sensitive_tcodes_with(self, defaults: Iterable[str]) -> set[str]: ...
	def require_basis_admin_users(self) -> set[str]: ...
	def require_firefighter_ids(self) -> set[str]: ...
	def resolve_no_log_entry_mask(self, df: pd.DataFrame, rule: OperationRule) -> pd.Series: ...
	def require_allowed_assignment_duration(self) -> pd.Timedelta: ...


OperationHandler = Callable[[OperationHelper, pd.DataFrame, OperationRule], pd.Series]


@dataclass(frozen=True)
class OperationDefinition:
	operation_text: str
	handler: OperationHandler
	fields: tuple[str, ...]
	description: str = ""


def _fields(*names: str) -> tuple[str, ...]:
	seen: list[str] = []
	for name in names:
		if name and name not in seen:
			seen.append(name)
	return tuple(seen)


_REGISTRY: list[OperationDefinition] = []


def register_operation(
	operation_text: str, *, fields: tuple[str, ...], description: str = ""
) -> Callable[[OperationHandler], OperationHandler]:
	def decorator(func: OperationHandler) -> OperationHandler:
		_REGISTRY.append(
			OperationDefinition(
				operation_text=operation_text,
				handler=func,
				fields=fields,
				description=description,
			)
		)
		return func

	return decorator


# --- User hygiene ------------------------------------------------------------

@register_operation(
	"IF TRDAT < (TODAY - 90) → FLAG",
	fields=_fields("TRDAT", "LAST LOGIN DATE"),
	description="Flag users inactive for more than 90 days.",
)
def _op_inactive_logins(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	last_login = helper.datetime_series(helper.get_series(df, "TRDAT", "LAST LOGIN DATE"))
	cutoff = helper.today() - pd.Timedelta(days=90)
	return last_login < cutoff


@register_operation(
	"IF UFLAG = 64 AND AGR_NAME NOT NULL → FLAG",
	fields=_fields("UFLAG", "USER LOCK INDICATOR", "AGR_NAME"),
	description="Detect locked users that still keep role assignments.",
)
def _op_locked_users_with_roles(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	uflag = helper.numeric_series(helper.get_series(df, "UFLAG", "USER LOCK INDICATOR"))
	agr_name = helper.string_series(helper.get_series(df, "AGR_NAME"))
	return (uflag == 64) & agr_name.ne("")


@register_operation(
	"IF (TODAY - PWDCHGDATE) > 90 → FLAG",
	fields=_fields("PWDCHGDATE", "PASSWORD CHANGED", "PASSWORD CHANGE DATE", "LTIME"),
	description="Detect passwords older than 90 days.",
)
def _op_password_age(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	try:
		password_change = helper.datetime_series(
			helper.get_series(df, "PWDCHGDATE", "PASSWORD CHANGED", "PASSWORD CHANGE DATE")
		)
	except Exception:
		password_change = helper.datetime_series(helper.get_series(df, "LTIME"))
	valid = password_change.notna()
	age = helper.today() - password_change
	return valid & (age > pd.Timedelta(days=90))


@register_operation(
	"IF VALID_TO IS NULL OR VALID_TO < TODAY → FLAG",
	fields=_fields("VALID_TO", "VALID TO"),
	description="Identify expired or unset validity dates.",
)
def _op_role_expired(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	valid_to = helper.datetime_series(helper.get_series(df, "VALID_TO", "VALID TO"))
	return valid_to.isna() | (valid_to < helper.today())


@register_operation(
	"IF COUNT(USTYP = 'A') > 1 per Personnel No. → FLAG",
	fields=_fields("USTYP", "PERSONNEL_NO", "PERNR", "PERSONNEL NUMBER"),
	description="Ensure each personnel number has at most one dialog user.",
)
def _op_multiple_dialog_users(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	ustyp = helper.string_series(helper.get_series(df, "USTYP"))
	personnel = helper.string_series(helper.get_series(df, "PERSONNEL_NO", "PERNR", "PERSONNEL NUMBER"))
	is_dialog = ustyp.str.upper() == "A"
	counts = is_dialog.groupby(personnel).transform("sum")
	return is_dialog & (counts > 1)


@register_operation(
	"IF Personnel_No repeated across BNAME → FLAG",
	fields=_fields("PERSONNEL_NO", "PERNR", "PERSONNEL NUMBER", "BNAME", "USERNAME", "USER"),
	description="Detect personnel numbers assigned to multiple SAP users.",
)
def _op_personnel_assigned_to_multiple_users(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	personnel = helper.string_series(helper.get_series(df, "PERSONNEL_NO", "PERNR", "PERSONNEL NUMBER"))
	bname = helper.string_series(helper.get_series(df, "BNAME", "USERNAME", "USER"))
	valid = personnel.ne("") & bname.ne("")
	unique_users = bname.groupby(personnel).transform("nunique")
	return valid & (unique_users > 1)


# --- Department alignment ----------------------------------------------------

@register_operation(
	"IF Dept(User) ≠ Dept(Role) → FLAG",
	fields=_fields(
		"DEPT(USER)",
		"USER DEPT",
		"USER_DEPT",
		"DEPT USER",
		"USER DEPARTMENT",
		"DEPT(ROLE)",
		"ROLE DEPT",
		"ROLE_DEPT",
		"DEPT ROLE",
		"ROLE DEPARTMENT",
	),
	description="Compare user department field with role department metadata.",
)
def _op_department_mismatch_role(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	user_dept = helper.string_series(
		helper.get_series(df, "DEPT(USER)", "USER DEPT", "USER_DEPT", "DEPT USER", "USER DEPARTMENT")
	)
	role_dept = helper.string_series(
		helper.get_series(df, "DEPT(ROLE)", "ROLE DEPT", "ROLE_DEPT", "DEPT ROLE", "ROLE DEPARTMENT")
	)
	valid = user_dept.ne("") & role_dept.ne("")
	return valid & user_dept.str.upper().ne(role_dept.str.upper())


@register_operation(
	"IF Dept(User) ≠ Role.Department → FLAG",
	fields=_fields("DEPT(USER)", "USER DEPT", "USER_DEPARTMENT", "DEPT USER", "ROLE.DEPARTMENT", "ROLE DEPARTMENT", "ROLE_DEPT"),
	description="Compare user department with role-level department attribute.",
)
def _op_department_mismatch_role_department(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	user_dept = helper.string_series(helper.get_series(df, "DEPT(USER)", "USER DEPT", "USER_DEPARTMENT", "DEPT USER"))
	role_dept = helper.string_series(helper.get_series(df, "ROLE.DEPARTMENT", "ROLE DEPARTMENT", "ROLE_DEPT"))
	valid = user_dept.ne("") & role_dept.ne("")
	return valid & user_dept.str.upper().ne(role_dept.str.upper())


# --- Company code & finance --------------------------------------------------

@register_operation(
	"IF BUKRS NOT IN Authorized_List → FLAG",
	fields=_fields("BUKRS", "FIELD BUKRS"),
	description="Flag company codes not present in the approved list.",
)
def _op_bukrs_not_authorized(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	authorized = helper.require_authorized_company_codes()
	bukrs = helper.string_series(helper.get_series(df, "BUKRS", "FIELD BUKRS"))
	non_empty = bukrs.ne("")
	return non_empty & ~bukrs.str.upper().isin(authorized)


@register_operation(
	"IF BUKRS = '*' → FLAG",
	fields=_fields("OBJCT", "BUKRS", "FIELD BUKRS"),
	description="Catch wildcard company code access.",
)
def _op_bukrs_wildcard(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	objct = helper.string_series(helper.get_series(df, "OBJCT"))
	bukrs = helper.string_series(helper.get_series(df, "BUKRS", "FIELD BUKRS"))
	return (objct.str.upper() == "F_BKPF_BUK") & (bukrs == "*")


@register_operation(
	"IF FIELD_VALUE = '*' → FLAG",
	fields=_fields("FIELD VALUE", "FIELD_VALUE"),
	description="Detect general wildcard authorization values.",
)
def _op_field_value_wildcard(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	field_value = helper.string_series(helper.get_series(df, "FIELD VALUE", "FIELD_VALUE"))
	return field_value == "*"


# --- Authorization object hygiene -------------------------------------------

@register_operation(
	"IF OBJCT IN ('S_TCODE', 'S_TABU_DIS', 'F_BKPF_BLA', 'S_USER_AGR') AND FIELD_VALUE = '*' → FLAG",
	fields=_fields("OBJCT", "FIELD VALUE", "FIELD_VALUE"),
	description="Detect sensitive auth objects with wildcard values.",
)
def _op_object_with_wildcard(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	objct = helper.string_series(helper.get_series(df, "OBJCT"))
	field_value = helper.string_series(helper.get_series(df, "FIELD VALUE", "FIELD_VALUE"))
	targets = {"S_TCODE", "S_TABU_DIS", "F_BKPF_BLA", "S_USER_AGR"}
	return objct.str.upper().isin(targets) & (field_value == "*")


@register_operation(
	"IF DICBERCLS = '*' AND ACTVT = '02' → FLAG",
	fields=_fields("OBJCT", "DICBERCLS", "ACTVT"),
	description="Detect wildcard table authorization classes.",
)
def _op_table_authorization_wildcard(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	objct = helper.string_series(helper.get_series(df, "OBJCT"))
	dicbercls = helper.string_series(helper.get_series(df, "DICBERCLS"))
	actvt = helper.string_series(helper.get_series(df, "ACTVT"))
	return (objct.str.upper() == "S_TABU_DIS") & (dicbercls == "*") & actvt.str.upper().eq("02")


@register_operation(
	"IF ACTVT IN ('02', '05') → FLAG",
	fields=_fields("OBJCT", "ACTVT"),
	description="Observe critical role maintenance activities.",
)
def _op_role_maintenance_activity(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	objct = helper.string_series(helper.get_series(df, "OBJCT"))
	actvt = helper.string_series(helper.get_series(df, "ACTVT"))
	return (objct.str.upper() == "S_USER_AGR") & actvt.str.upper().isin({"02", "05"})


@register_operation(
	"IF AGR_NAME IN ('SAP_ALL', 'SAP_NEW') → FLAG",
	fields=_fields("AGR_NAME"),
	description="Highlight powerful composite roles.",
)
def _op_powerful_roles(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	agr_name = helper.string_series(helper.get_series(df, "AGR_NAME"))
	return agr_name.str.upper().isin({"SAP_ALL", "SAP_NEW"})


# --- Sensitive access --------------------------------------------------------

@register_operation(
	"IF TCODE IN (FB01, F-02, SE16N, SU01, OB52, etc.) → FLAG",
	fields=_fields("TCODE", "S_TCODE"),
	description="Flag sensitive transaction access.",
)
def _op_sensitive_tcodes(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	defaults = ["FB01", "F-02", "SE16N", "SU01", "OB52"]
	targets = helper.sensitive_tcodes_with(defaults)
	tcode = helper.string_series(helper.get_series(df, "TCODE", "S_TCODE"))
	return tcode.str.upper().isin(targets)


@register_operation(
	"IF TCODE IN (SPRO, SE38, SE80) AND User ≠ Basis_Admin → FLAG",
	fields=_fields("TCODE", "S_TCODE", "USER", "USERNAME", "BNAME"),
	description="Ensure critical basis tcodes are limited to basis admins.",
)
def _op_basis_admin_check(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	targets = {"SPRO", "SE38", "SE80"}
	tcode = helper.string_series(helper.get_series(df, "TCODE", "S_TCODE"))
	user = helper.string_series(helper.get_series(df, "USER", "USERNAME", "BNAME"))
	basis_admins = helper.require_basis_admin_users()
	return tcode.str.upper().isin(targets) & ~user.str.upper().isin(basis_admins)


@register_operation(
	"IF USERID = Firefighter_ID AND No Log Entry → FLAG",
	fields=_fields(
		"USERID",
		"USER ID",
		"BNAME",
		"USERNAME",
		"NO_LOG_ENTRY",
		"NOLOGENTRY",
		"HAS_LOG_ENTRY",
		"HASLOGENTRY",
		"LOG_ENTRY_COUNT",
		"LOGCOUNT",
		"LOG_ENTRIES",
		"LOGENTRYCOUNT",
		"JUSTIFICATION",
	),
	description="Ensure firefighter activity has a log trail.",
)
def _op_firefighter_no_log(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	firefighter_ids = helper.require_firefighter_ids()
	userid = helper.string_series(helper.get_series(df, "USERID", "USER ID", "BNAME", "USERNAME"))
	no_log_mask = helper.resolve_no_log_entry_mask(df, rule)
	return userid.str.upper().isin(firefighter_ids) & no_log_mask


# --- Assignment governance ---------------------------------------------------

@register_operation(
	"IF CREATED_BY NOT IN ('GRC_SYSTEM', 'IDM_USER') → FLAG",
	fields=_fields("CREATED_BY", "CREATED BY"),
	description="Highlight manually created assignments.",
)
def _op_manual_role_assignment(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	created_by = helper.string_series(helper.get_series(df, "CREATED_BY", "CREATED BY"))
	return ~created_by.str.upper().isin({"GRC_SYSTEM", "IDM_USER"})


@register_operation(
	"IF DATE_TO - DATE_FROM > [Allowed Duration] → FLAG",
	fields=_fields("DATE_FROM", "DATE FROM", "DATE_TO", "DATE TO"),
	description="Ensure temporary assignments stay within the configured limit.",
)
def _op_assignment_duration(helper: OperationHelper, df: pd.DataFrame, rule: OperationRule) -> pd.Series:
	allowed = helper.require_allowed_assignment_duration()
	date_from = helper.datetime_series(helper.get_series(df, "DATE_FROM", "DATE FROM"))
	date_to = helper.datetime_series(helper.get_series(df, "DATE_TO", "DATE TO")).fillna(helper.today())
	duration = date_to - date_from
	return date_from.notna() & (duration > allowed)


OPERATION_DEFINITIONS: Sequence[OperationDefinition] = tuple(_REGISTRY)

