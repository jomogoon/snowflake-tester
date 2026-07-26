"""Dependency-free local skeleton for the Snowflake DDL test runner."""

from .comparison import exact_multiset_assertion
from .identifiers import (
    UnsafeIdentifierError,
    quote_column,
    quote_relation,
    validate_column,
    validate_relation,
)
from .models import FailureCategory, Plan, Statement
from .session import (
    ExecutionStatus,
    QueryOutcome,
    RecordingSession,
    SnowflakeSession,
    run_plan,
)

__all__ = [
    "ExecutionStatus",
    "FailureCategory",
    "Plan",
    "QueryOutcome",
    "RecordingSession",
    "SnowflakeSession",
    "Statement",
    "UnsafeIdentifierError",
    "exact_multiset_assertion",
    "quote_column",
    "quote_relation",
    "run_plan",
    "validate_column",
    "validate_relation",
]
