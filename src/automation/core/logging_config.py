from __future__ import annotations

import logging
import os
from logging import Logger


class ColoredFormatter(logging.Formatter):

	RESET = "\033[0m"
	COLORS = {
		"DEBUG": "\033[36m",    # Cyan
		"INFO": "\033[32m",     # Green
		"WARNING": "\033[33m",  # Yellow
		"ERROR": "\033[31m",    # Red
		"CRITICAL": "\033[1;31m",  # Bold Red
	}
	DIM = "\033[90m"
	BLUE = "\033[34m"

	def __init__(self, fmt: str, datefmt: str | None = None, use_color: bool = True) -> None:
		super().__init__(fmt=fmt, datefmt=datefmt)
		self.use_color = use_color

	def format(self, record: logging.LogRecord) -> str:
		if self.use_color:
			# Padded colored level
			lvl = record.levelname
			color = self.COLORS.get(lvl, "")
			record.levelname = f"{color}{lvl:<8}{self.RESET}"
			# Dim timestamp (asctime is added by base formatter)
			if not hasattr(record, "asctime"):
				record.asctime = ""
			# Color logger name
			record.name = f"{self.BLUE}{record.name}{self.RESET}"
		return super().format(record)


def _supports_color() -> bool:
	# Modern Windows terminals support ANSI; also respect NO_COLOR
	if os.environ.get("NO_COLOR") is not None:
		return False
	term = os.environ.get("TERM", "")
	return os.name != "nt" or "ANSICON" in os.environ or term == "xterm-color" or term == "xterm-256color" or True


def get_logger(name: str = "sap_control_automation", level: int = logging.INFO) -> Logger:

	logger = logging.getLogger(name)
	if logger.handlers:
		return logger

	logger.setLevel(level)

	console_handler = logging.StreamHandler()
	console_handler.setLevel(level)

	formatter = ColoredFormatter(
		fmt=f"{ColoredFormatter.DIM}%(asctime)s{ColoredFormatter.RESET} | %(levelname)s | %(name)s | %(message)s",
		datefmt="%Y-%m-%d %H:%M:%S",
		use_color=_supports_color(),
	)
	console_handler.setFormatter(formatter)

	logger.addHandler(console_handler)
	logger.propagate = False
	return logger
