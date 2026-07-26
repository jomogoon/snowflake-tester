import unittest
from pathlib import Path

from snowflake_tester.comparison import exact_multiset_assertion
from snowflake_tester.identifiers import UnsafeIdentifierError
from snowflake_tester.models import FailureCategory


class ExactMultisetAssertionTest(unittest.TestCase):
    def test_generates_duplicate_preserving_null_safe_sql(self) -> None:
        statement = exact_multiset_assertion(
            statement_id="cancelled_trade_result",
            actual_relation="CI_TEST_DB.RUN_123.ACTUAL",
            expected_relation="CI_TEST_DB.RUN_123.EXPECTED",
            columns=("ACCOUNT_ID", "INSTRUMENT_ID", "QUANTITY"),
        )

        self.assertEqual(statement.statement_id, "cancelled_trade_result")
        self.assertEqual(
            statement.failure_category,
            FailureCategory.LOGIC_FAILURE,
        )
        self.assertEqual(
            statement.sql.count("COUNT(*) AS _SFTEST_ROW_MULTIPLICITY"),
            2,
        )
        self.assertIn("FULL OUTER JOIN EXPECTED_COUNTS AS E", statement.sql)
        self.assertIn(
            'A."ACCOUNT_ID" IS NOT DISTINCT FROM E."ACCOUNT_ID"',
            statement.sql,
        )
        self.assertIn("SUM(ROW_OCCURRENCE_DELTA)", statement.sql)
        self.assertNotIn("EXCEPT", statement.sql)

    def test_generation_is_deterministic(self) -> None:
        arguments = {
            "statement_id": "deterministic_result",
            "actual_relation": "CI_TEST_DB.RUN_123.ACTUAL",
            "expected_relation": "CI_TEST_DB.RUN_123.EXPECTED",
            "columns": ("ACCOUNT_ID", "QUANTITY"),
        }

        first = exact_multiset_assertion(**arguments)
        second = exact_multiset_assertion(**arguments)

        self.assertEqual(first, second)

    def test_matches_reviewable_golden_sql(self) -> None:
        statement = exact_multiset_assertion(
            statement_id="golden",
            actual_relation="CI_TEST_DB.RUN_123.ACTUAL",
            expected_relation="CI_TEST_DB.RUN_123.EXPECTED",
            columns=("ACCOUNT_ID", "QUANTITY"),
        )
        golden_path = (
            Path(__file__).with_name("golden") / "exact_multiset.sql"
        )

        self.assertEqual(
            statement.sql,
            golden_path.read_text(encoding="utf-8"),
        )

    def test_rejects_empty_or_duplicate_columns(self) -> None:
        with self.assertRaises(ValueError):
            exact_multiset_assertion("empty", "ACTUAL", "EXPECTED", ())

        with self.assertRaises(ValueError):
            exact_multiset_assertion(
                "duplicate",
                "ACTUAL",
                "EXPECTED",
                ("ACCOUNT_ID", "ACCOUNT_ID"),
            )

    def test_internal_alias_cannot_collide_with_compared_column(self) -> None:
        statement = exact_multiset_assertion(
            "multiplicity_column",
            "ACTUAL",
            "EXPECTED",
            ("ROW_MULTIPLICITY",),
        )

        self.assertIn('"ROW_MULTIPLICITY"', statement.sql)
        self.assertEqual(
            statement.sql.count("COUNT(*) AS _SFTEST_ROW_MULTIPLICITY"),
            2,
        )

    def test_rejects_unsafe_comparison_column(self) -> None:
        with self.assertRaises(UnsafeIdentifierError):
            exact_multiset_assertion(
                "unsafe_column",
                "ACTUAL",
                "EXPECTED",
                ("ACCOUNT_ID) OR 1=1",),
            )


if __name__ == "__main__":
    unittest.main()
