from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, Iterable, List

import pandas as pd

from ..operations import (
	DictOperationDataProvider,
	OperationExecutionContext,
	OperationExecutionError,
	OperationExecutor,
	OperationResult,
	OperationRule,
)
from ..parsers.operation_excel import OperationExcelParser
from .excel_export import ExcelExporter


def build_arg_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		description="Execute user access review operation rules against provided table data."
	)
	parser.add_argument(
		"--excel",
		default="Copy of User_Access_Review_SAP.xlsx",
		help="Path to the workbook containing the operation definitions (default: %(default)s).",
	)
	parser.add_argument(
		"--sheet",
		default="FI",
		help="Worksheet name containing the control definitions (default: %(default)s).",
	)
	parser.add_argument(
		"--table",
		action="append",
		metavar="TABLE=PATH",
		required=True,
		help="Mapping between a table label (e.g. 'USR02') and a CSV/XLSX file providing the data. "
		"Repeat for each required table.",
	)
	parser.add_argument(
		"--authorized-code",
		action="append",
		default=[],
		help="Authorized company code (BUKRS) for the relevant control. Repeat to provide multiple values.",
	)
	parser.add_argument(
		"--sensitive-tcode",
		action="append",
		default=[],
		help="Additional sensitive TCODE to include when evaluating sensitive transaction rules.",
	)
	parser.add_argument(
		"--basis-admin",
		action="append",
		default=[],
		help="Username that is considered part of the Basis administrator group.",
	)
	parser.add_argument(
		"--firefighter-id",
		action="append",
		default=[],
		help="Firefighter ID subject to log monitoring controls.",
	)
	parser.add_argument(
		"--allowed-duration-days",
		type=float,
		default=None,
		help="Allowed assignment duration in days (used for temporary role assignments).",
	)
	parser.add_argument(
		"--today",
		type=str,
		default=None,
		help="Override 'today' when evaluating date-based rules (format: YYYY-MM-DD).",
	)
	parser.add_argument(
		"--show-empty",
		action="store_true",
		help="Print a message for controls that did not flag any rows.",
	)
	parser.add_argument(
		"--output-dir",
		default="flagged_results",
		help="Directory where Excel files with flagged rows will be saved (default: %(default)s).",
	)
	parser.add_argument(
		"--no-excel",
		action="store_true",
		help="Disable Excel export and print results to terminal instead.",
	)
	return parser


def _load_table_dataframe(path: Path) -> pd.DataFrame:
	import time
	import shutil
	import tempfile
	
	if not path.exists():
		raise FileNotFoundError(f"Table data not found: {path}")
	if path.suffix.lower() in {".xlsx", ".xls"}:
		# Try direct read first
		try:
			return pd.read_excel(path, engine='openpyxl')
		except PermissionError:
			# File is locked - try copying to temp file and reading that
			try:
				with tempfile.NamedTemporaryFile(suffix=path.suffix, delete=False) as tmp:
					tmp_path = tmp.name
				shutil.copy2(str(path), tmp_path)
				df = pd.read_excel(tmp_path, engine='openpyxl')
				# Clean up temp file
				try:
					Path(tmp_path).unlink()
				except:
					pass
				return df
			except Exception as e:
				raise PermissionError(f"Cannot read Excel file {path}: {e}")
	if path.suffix.lower() in {".csv", ".txt"}:
		return pd.read_csv(path)
	raise ValueError(f"Unsupported table file format: {path.suffix}")


def _parse_table_mappings(entries: Iterable[str]) -> Dict[str, pd.DataFrame]:
	result: Dict[str, pd.DataFrame] = {}
	for entry in entries:
		if "=" not in entry:
			raise ValueError(f"Invalid --table entry '{entry}'. Expected format TABLE=PATH")
		table_name, raw_path = entry.split("=", 1)
		table_name = table_name.strip()
		if not table_name:
			raise ValueError(f"Invalid table name in entry '{entry}'")
		df = _load_table_dataframe(Path(raw_path).expanduser().resolve())
		result[table_name] = df
	return result


def _build_context(args: argparse.Namespace) -> OperationExecutionContext:
	today = pd.Timestamp(args.today).normalize() if args.today else None
	allowed_duration = args.allowed_duration_days if args.allowed_duration_days is not None else None
	return OperationExecutionContext(
		today=today,
		authorized_company_codes=args.authorized_code,
		sensitive_tcodes=args.sensitive_tcode,
		basis_admin_users=args.basis_admin,
		firefighter_ids=args.firefighter_id,
		allowed_assignment_duration=allowed_duration,
	)


def _print_result(result: OperationResult, *, show_empty: bool) -> None:
	count = len(result.flagged_rows)
	def _ascii(text: str) -> str:
		return (
			text.replace("\u2192", "->")
			.replace("\u2018", "'")
			.replace("\u2019", "'")
			.replace("\u201c", '"')
			.replace("\u201d", '"')
		)

	header = f"[{result.rule.rule_id()}] {result.rule.control_title} :: {_ascii(result.rule.operation)}"
	if count == 0 and not show_empty:
		return
	print(header)
	print(f"  Table: {_ascii(result.rule.table)}")
	print(f"  Column: {_ascii(result.rule.column)}")
	print(f"  Flagged rows: {count}")
	if count:
		print(result.flagged_rows.head().to_string(index=False))
	print()


def main() -> None:
	parser = build_arg_parser()
	args = parser.parse_args()

	parser_excel = OperationExcelParser()
	rules = parser_excel.parse(args.excel, sheet_name=args.sheet)

	table_map = _parse_table_mappings(args.table)
	context = _build_context(args)

	provider = DictOperationDataProvider(table_map)
	executor = OperationExecutor(provider, context=context)

	results: List[OperationResult] = []
	for rule in rules:
		try:
			result = executor.execute_rule(rule)
			results.append(result)
		except OperationExecutionError as exc:
			print(f"[{rule.rule_id()}] Skipped: {exc}")
			continue

	# Export results to Excel or print to terminal
	if args.no_excel:
		# Print to terminal (original behavior)
		for result in results:
			_print_result(result, show_empty=args.show_empty)
	else:
		# Export to Excel
		exporter = ExcelExporter()
		exporter.export_results(results, args.output_dir)


if __name__ == "__main__":
	main()

