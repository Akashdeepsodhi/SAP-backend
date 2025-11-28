from __future__ import annotations

import argparse

from ..services.control_automation import ControlAutomationService


def main() -> None:
	parser = argparse.ArgumentParser(description="Validate SAP table Excels against YAML mapping config")
	parser.add_argument("config", help="Path to YAML mapping config")
	parser.add_argument("tables_folder", help="Folder containing <TABLE>.xlsx files")
	parser.add_argument("--workers", type=int, default=6, help="Number of parallel worker threads")
	parser.add_argument("--fail-fast", action="store_true", help="Stop on first validation error")
	args = parser.parse_args()

	service = ControlAutomationService()
	service.validate_tables(args.config, args.tables_folder, workers=args.workers, fail_fast=bool(args.fail_fast))


if __name__ == "__main__":
	main()
