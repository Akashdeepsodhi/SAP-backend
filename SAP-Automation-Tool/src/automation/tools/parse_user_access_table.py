from __future__ import annotations

import argparse
from pathlib import Path
from typing import Union

from ..parsers.table_excel import TableExcelParser


def _resolve_sheet_name(raw_value: str) -> Union[int, str]:
	try:
		return int(raw_value)
	except ValueError:
		return raw_value


def build_arg_parser() -> argparse.ArgumentParser:
	script_path = Path(__file__).resolve()
	project_root = script_path.parents[3]
	default_excel = project_root.joinpath("Copy of User_Access_Review_SAP.xlsx")
	if not default_excel.exists():
		# Fallback to the previous behaviour in case the workbook lives alongside src/
		alt_excel = project_root.joinpath("src", "Copy of User_Access_Review_SAP.xlsx")
		if alt_excel.exists():
			default_excel = alt_excel

	parser = argparse.ArgumentParser(
		description="Parse headers and column data from an SAP user access review workbook."
	)
	parser.add_argument(
		"excel_path",
		nargs="?",
		default=str(default_excel),
		help=f"Path to the Excel workbook (default: {default_excel})",
	)
	parser.add_argument(
		"--sheet",
		default="0",
		help="Sheet index (0-based) or sheet name to parse (default: 0).",
	)
	parser.add_argument(
		"--header-row",
		type=int,
		default=0,
		help="Row index (0-based) that contains the table header (default: 0).",
	)
	parser.add_argument(
		"--keep-whitespace",
		action="store_true",
		help="Preserve header whitespace instead of stripping it.",
	)
	parser.add_argument(
		"--preview",
		type=int,
		default=5,
		help="Number of sample rows to display for each column (default: 5).",
	)
	return parser


def main() -> None:
	arg_parser = build_arg_parser()
	args = arg_parser.parse_args()

	excel_path = Path(args.excel_path).expanduser().resolve()
	if not excel_path.exists():
		raise FileNotFoundError(f"Excel file not found: {excel_path}")

	sheet_name = _resolve_sheet_name(args.sheet)

	parser = TableExcelParser()
	headers, columns = parser.parse_table(
		str(excel_path),
		sheet_name=sheet_name,
		header_row=args.header_row,
		strip_headers=not args.keep_whitespace,
	)

	print("Headers:")
	for index, header in enumerate(headers, start=1):
		print(f"{index:>3}: {header!r}")

	print("\nColumns:")
	preview_count = max(0, args.preview)
	for header, values in columns.items():
		row_count = len(values)
		print(f"- {header!r}: {row_count} rows")
		if preview_count and row_count:
			sample = values[:preview_count]
			print(f"    sample: {sample}")


if __name__ == "__main__":
	main()

