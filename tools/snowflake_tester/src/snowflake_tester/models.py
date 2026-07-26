"""Small immutable models shared by planning and execution adapters."""

from dataclasses import dataclass
from enum import Enum
from typing import Tuple


class FailureCategory(str, Enum):
    """Stable result categories required by the architecture."""

    LOGIC_FAILURE = "LOGIC_FAILURE"
    SOURCE_CONTRACT_FAILURE = "SOURCE_CONTRACT_FAILURE"
    INFRA_FAILURE = "INFRA_FAILURE"
    SECURITY_FAILURE = "SECURITY_FAILURE"
    PERFORMANCE_FAILURE = "PERFORMANCE_FAILURE"


@dataclass(frozen=True)
class Statement:
    """One planned Snowflake statement.

    The model holds SQL but does not decide how credentials or connections are
    obtained.
    """

    statement_id: str
    sql: str
    failure_category: FailureCategory

    def __post_init__(self) -> None:
        if not self.statement_id.strip():
            raise ValueError("statement_id must not be blank")
        if not self.sql.strip():
            raise ValueError("sql must not be blank")


@dataclass(frozen=True)
class Plan:
    """An ordered and deterministic collection of statements."""

    statements: Tuple[Statement, ...]
