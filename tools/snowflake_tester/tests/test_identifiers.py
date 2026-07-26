import unittest

from snowflake_tester.identifiers import (
    UnsafeIdentifierError,
    quote_column,
    quote_relation,
    validate_column,
    validate_relation,
)


class IdentifierValidationTest(unittest.TestCase):
    def test_accepts_conservative_uppercase_identifiers(self) -> None:
        self.assertEqual(
            validate_relation("CI_TEST_DB.RUN_123.ACTUAL"),
            "CI_TEST_DB.RUN_123.ACTUAL",
        )
        self.assertEqual(validate_column("ACCOUNT_ID"), "ACCOUNT_ID")
        self.assertEqual(
            quote_relation("CI_TEST_DB.RUN_123.ACTUAL"),
            '"CI_TEST_DB"."RUN_123"."ACTUAL"',
        )
        self.assertEqual(quote_column("SELECT"), '"SELECT"')

    def test_rejects_injection_and_quoted_identifiers(self) -> None:
        invalid_values = (
            "PROD.TABLE; SELECT 1",
            'DB.SCHEMA."Mixed Case"',
            "DB..TABLE",
            "lowercase",
            "DB.SCHEMA.TABLE.EXTRA",
        )

        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaises(UnsafeIdentifierError):
                    validate_relation(value)


if __name__ == "__main__":
    unittest.main()
