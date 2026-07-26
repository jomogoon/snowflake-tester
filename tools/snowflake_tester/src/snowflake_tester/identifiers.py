"""Conservative validation for identifiers interpolated into generated SQL."""

import re


class UnsafeIdentifierError(ValueError):
    """Raised when an identifier falls outside the deliberately narrow subset."""


_COMPONENT = re.compile(r"^[A-Z][A-Z0-9_]{0,127}$")


def _validate(value: str, *, minimum_parts: int, maximum_parts: int) -> str:
    if not isinstance(value, str) or not value:
        raise UnsafeIdentifierError("identifier must be a non-empty string")

    parts = value.split(".")
    if not minimum_parts <= len(parts) <= maximum_parts:
        raise UnsafeIdentifierError(
            f"identifier must contain {minimum_parts} to {maximum_parts} part(s)"
        )

    for part in parts:
        if not _COMPONENT.fullmatch(part):
            raise UnsafeIdentifierError(
                f"unsafe unquoted identifier component: {part!r}"
            )

    return value


def validate_relation(value: str) -> str:
    """Validate an uppercase one-, two-, or three-part relation identifier."""

    return _validate(value, minimum_parts=1, maximum_parts=3)


def validate_column(value: str) -> str:
    """Validate an uppercase unqualified column identifier."""

    return _validate(value, minimum_parts=1, maximum_parts=1)


def quote_relation(value: str) -> str:
    """Validate and quote every component of a relation identifier."""

    validated = validate_relation(value)
    return ".".join(f'"{part}"' for part in validated.split("."))


def quote_column(value: str) -> str:
    """Validate and quote a column identifier."""

    return f'"{validate_column(value)}"'
