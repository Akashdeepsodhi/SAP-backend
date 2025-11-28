from __future__ import annotations


class MappingParseError(Exception):

	pass


class TableFileNotFoundError(FileNotFoundError):

	pass


class MandatoryFieldMissingError(ValueError):

	pass


class MandatoryFieldEmptyError(ValueError):

	pass