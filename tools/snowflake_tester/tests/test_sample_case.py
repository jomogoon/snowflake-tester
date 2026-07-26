import csv
import json
import os
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
EXAMPLE_ROOT = REPOSITORY_ROOT / "examples" / "position_as_of"
CASE_ROOT = EXAMPLE_ROOT / "cases" / "cancelled_trade_is_excluded"
MANIFEST_PATH = CASE_ROOT / "test.json"


def _read_csv(path: Path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class SampleCaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    def test_manifest_is_explicitly_draft_and_offline(self) -> None:
        self.assertEqual(self.manifest["status"], "DRAFT")
        self.assertEqual(self.manifest["mode"], "fixture")
        self.assertEqual(self.manifest["context"]["timezone"], "UTC")
        self.assertEqual(
            self.manifest["snowflake_validation"]["status"],
            "NOT_RUN",
        )

    def test_manifest_paths_stay_inside_example_and_exist(self) -> None:
        relative_paths = (
            self.manifest["object"]["ddl"],
            self.manifest["inputs"]["trades"]["contract"],
            self.manifest["inputs"]["trades"]["file"],
            self.manifest["expect"]["file"],
        )
        example_root = EXAMPLE_ROOT.resolve()

        for relative_path in relative_paths:
            with self.subTest(path=relative_path):
                resolved = (CASE_ROOT / relative_path).resolve()
                self.assertEqual(
                    example_root,
                    Path(os.path.commonpath((str(example_root), str(resolved)))),
                )
                self.assertTrue(resolved.is_file())

    def test_fixture_and_expected_rows_are_small_and_explicit(self) -> None:
        fixture_rows = _read_csv(CASE_ROOT / "input" / "trades.csv")
        expected_rows = _read_csv(CASE_ROOT / "expected" / "result.csv")

        self.assertEqual(len(fixture_rows), 3)
        self.assertEqual(
            Counter(row["STATUS"] for row in fixture_rows),
            Counter({"ACTIVE": 2, "CANCELLED": 1}),
        )
        self.assertEqual(
            Counter(
                (
                    row["ACCOUNT_ID"],
                    row["INSTRUMENT_ID"],
                    row["AS_OF_DATE"],
                    row["QUANTITY"],
                )
                for row in expected_rows
            ),
            Counter(
                {
                    ("ACCOUNT_A", "SEC_A", "2026-06-30", "100.000000"): 1,
                    ("ACCOUNT_B", "SEC_B", "2026-06-30", "20.000000"): 1,
                }
            ),
        )

    def test_contract_and_result_headers_match_manifest(self) -> None:
        contract_path = (
            CASE_ROOT / self.manifest["inputs"]["trades"]["contract"]
        ).resolve()
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        fixture_rows = _read_csv(CASE_ROOT / "input" / "trades.csv")
        expected_rows = _read_csv(CASE_ROOT / "expected" / "result.csv")

        self.assertEqual(
            list(fixture_rows[0]),
            [column["name"] for column in contract["columns"]],
        )
        self.assertEqual(
            list(expected_rows[0]),
            [
                column["name"]
                for column in self.manifest["object"]["output"]["columns"]
            ],
        )
        self.assertEqual(
            self.manifest["expect"]["columns"],
            list(expected_rows[0]),
        )
        self.assertEqual(
            contract["logical_name"],
            next(iter(self.manifest["inputs"])),
        )
        as_of_date = self.manifest["invoke"]["arguments"]["P_AS_OF_DATE"][
            "value"
        ]
        self.assertTrue(
            all(row["AS_OF_DATE"] == as_of_date for row in expected_rows)
        )
        self.assertEqual(
            Decimal(self.manifest["expect"]["tolerances"]["QUANTITY"]),
            Decimal("0.000000"),
        )

    def test_ddl_uses_logical_source_without_environment_names(self) -> None:
        ddl_path = (CASE_ROOT / self.manifest["object"]["ddl"]).resolve()
        ddl = ddl_path.read_text(encoding="utf-8")

        self.assertIn('{{ source("trades") }}', ddl)
        self.assertIn('{{ target("position_as_of") }}', ddl)
        normalized_ddl = ddl.upper()
        self.assertNotIn("PROD_", normalized_ddl)
        self.assertNotIn("UAT_", normalized_ddl)
        self.assertEqual(ddl.count('{{ source("trades") }}'), 1)


if __name__ == "__main__":
    unittest.main()
