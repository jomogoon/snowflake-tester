import unittest

from snowflake_tester.models import FailureCategory, Plan, Statement
from snowflake_tester.session import (
    ExecutionStatus,
    QueryOutcome,
    RecordingSession,
    run_plan,
)


class RecordingSessionTest(unittest.TestCase):
    def test_records_plan_without_connecting_to_snowflake(self) -> None:
        statements = (
            Statement(
                statement_id="first",
                sql="SELECT 1",
                failure_category=FailureCategory.INFRA_FAILURE,
            ),
            Statement(
                statement_id="second",
                sql="SELECT 2",
                failure_category=FailureCategory.LOGIC_FAILURE,
            ),
        )
        plan = Plan(statements=statements)
        session = RecordingSession()

        outcomes = run_plan(plan, session)

        self.assertEqual(session.statements, statements)
        self.assertTrue(
            all(
                outcome.execution_status is ExecutionStatus.NOT_RUN
                for outcome in outcomes
            )
        )
        self.assertTrue(all(outcome.query_id is None for outcome in outcomes))
        self.assertTrue(all(outcome.row_count is None for outcome in outcomes))

    def test_not_run_cannot_contain_success_like_query_evidence(self) -> None:
        with self.assertRaises(ValueError):
            QueryOutcome(
                execution_status=ExecutionStatus.NOT_RUN,
                query_id="not-a-real-query",
                row_count=0,
            )


if __name__ == "__main__":
    unittest.main()
