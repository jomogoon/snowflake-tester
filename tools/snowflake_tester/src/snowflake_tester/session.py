"""Connection boundary and an offline recording implementation."""

from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Protocol, Tuple

from .models import Plan, Statement


class ExecutionStatus(str, Enum):
    """Whether a statement actually ran in Snowflake."""

    EXECUTED = "EXECUTED"
    NOT_RUN = "NOT_RUN"


@dataclass(frozen=True)
class QueryOutcome:
    """Minimal non-sensitive query evidence returned by a session."""

    execution_status: ExecutionStatus
    query_id: Optional[str]
    row_count: Optional[int]

    def __post_init__(self) -> None:
        if self.execution_status is ExecutionStatus.NOT_RUN:
            if self.query_id is not None or self.row_count is not None:
                raise ValueError("NOT_RUN outcomes cannot contain query evidence")
        elif not self.query_id:
            raise ValueError("EXECUTED outcomes require a query_id")


class SnowflakeSession(Protocol):
    """Protocol implemented later by the approved Snowflake connector."""

    def execute(self, statement: Statement) -> QueryOutcome:
        """Execute one planned statement and return non-sensitive evidence."""


class RecordingSession:
    """In-memory fake used only for offline runner unit tests."""

    def __init__(self) -> None:
        self._statements: List[Statement] = []

    @property
    def statements(self) -> Tuple[Statement, ...]:
        return tuple(self._statements)

    def execute(self, statement: Statement) -> QueryOutcome:
        self._statements.append(statement)
        return QueryOutcome(
            execution_status=ExecutionStatus.NOT_RUN,
            query_id=None,
            row_count=None,
        )


def run_plan(
    plan: Plan,
    session: SnowflakeSession,
) -> Tuple[QueryOutcome, ...]:
    """Send a deterministic plan through the supplied session boundary."""

    return tuple(session.execute(statement) for statement in plan.statements)
