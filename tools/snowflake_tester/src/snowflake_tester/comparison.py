"""Snowflake assertion SQL planners.

These functions generate SQL text. Only execution in an approved Snowflake
environment can validate Snowflake semantics.
"""

from typing import Iterable, Tuple

from .identifiers import quote_column, quote_relation, validate_column
from .models import FailureCategory, Statement


_MULTIPLICITY_ALIAS = "_SFTEST_ROW_MULTIPLICITY"


def _validated_columns(columns: Iterable[str]) -> Tuple[str, ...]:
    result = tuple(validate_column(column) for column in columns)
    if not result:
        raise ValueError("at least one comparison column is required")
    if len(set(result)) != len(result):
        raise ValueError("comparison columns must be unique")
    return result


def exact_multiset_assertion(
    statement_id: str,
    actual_relation: str,
    expected_relation: str,
    columns: Iterable[str],
) -> Statement:
    """Build an unordered comparison that preserves duplicate multiplicity.

    A passing assertion returns zero rows. A failure returns only aggregate
    diagnostics; it does not expose raw business keys or source rows.
    """

    actual = quote_relation(actual_relation)
    expected = quote_relation(expected_relation)
    checked_columns = _validated_columns(columns)

    select_columns = ",\n        ".join(
        quote_column(column) for column in checked_columns
    )
    group_columns = ",\n        ".join(
        quote_column(column) for column in checked_columns
    )
    join_conditions = "\n       AND ".join(
        f"A.{quote_column(column)} IS NOT DISTINCT FROM E.{quote_column(column)}"
        for column in checked_columns
    )

    sql = f"""WITH ACTUAL_COUNTS AS (
    SELECT
        {select_columns},
        COUNT(*) AS {_MULTIPLICITY_ALIAS}
    FROM {actual}
    GROUP BY
        {group_columns}
),
EXPECTED_COUNTS AS (
    SELECT
        {select_columns},
        COUNT(*) AS {_MULTIPLICITY_ALIAS}
    FROM {expected}
    GROUP BY
        {group_columns}
),
DIFFERENCES AS (
    SELECT
        'MULTISET_MISMATCH' AS FAILURE_CODE,
        ABS(
            COALESCE(A.{_MULTIPLICITY_ALIAS}, 0)
            - COALESCE(E.{_MULTIPLICITY_ALIAS}, 0)
        ) AS ROW_OCCURRENCE_DELTA
    FROM ACTUAL_COUNTS AS A
    FULL OUTER JOIN EXPECTED_COUNTS AS E
        ON {join_conditions}
    WHERE COALESCE(A.{_MULTIPLICITY_ALIAS}, 0)
        <> COALESCE(E.{_MULTIPLICITY_ALIAS}, 0)
)
SELECT
    FAILURE_CODE,
    COUNT(*) AS DIFFERING_GROUP_COUNT,
    SUM(ROW_OCCURRENCE_DELTA) AS ROW_OCCURRENCE_DELTA
FROM DIFFERENCES
GROUP BY FAILURE_CODE
"""

    return Statement(
        statement_id=statement_id,
        sql=sql,
        failure_category=FailureCategory.LOGIC_FAILURE,
    )
