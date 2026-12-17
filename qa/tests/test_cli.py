"""CLI exit codes and the JSON report. Rows are synthetic."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import COLUMNS, FILENAME, SCRIPT, base_lead, write_csv


class CliTest(unittest.TestCase):
    def test_pass_fail_json_and_strict_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = write_csv(directory, [base_lead()], FILENAME, COLUMNS)
            passed = subprocess.run(
                [sys.executable, str(SCRIPT), str(path)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
            self.assertIn("PASS", passed.stdout)
            self.assertNotIn("test.person1@example.com", passed.stdout)
            self.assertNotIn("+19195550001", passed.stdout)

            as_json = subprocess.run(
                [sys.executable, str(SCRIPT), str(path), "--json"],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(as_json.returncode, 0, as_json.stderr)
            payload = json.loads(as_json.stdout)
            self.assertEqual(payload["result"], "pass")
            self.assertEqual(payload["error_count"], 0)
            self.assertEqual(payload["row_count"], 1)
            self.assertEqual(payload["issues"], [])
            self.assertNotIn("test.person1@example.com", as_json.stdout)

            list_two = "2026-12-17_usaspending_list02"
            broken = write_csv(
                directory,
                [base_lead(
                    phone_direct="555-0100",
                    lead_id=f"{list_two}-0001",
                    lead_source_list=list_two,
                )],
                list_two + ".csv",
                COLUMNS,
            )
            failed = subprocess.run(
                [sys.executable, str(SCRIPT), str(broken), "--json"],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(failed.returncode, 1)
            body = json.loads(failed.stdout)
            self.assertEqual(body["result"], "fail")
            self.assertEqual([issue["rule"] for issue in body["issues"]], ["phone_e164"])
            self.assertNotIn("555-0100", failed.stdout)
            self.assertTrue(all(issue["rule"] for issue in body["issues"]))

            shuffled = COLUMNS[1:] + COLUMNS[:1]
            list_three = "2026-12-17_usaspending_list03"
            ordered = write_csv(
                directory,
                [base_lead(
                    lead_id=f"{list_three}-0001",
                    lead_source_list=list_three,
                )],
                list_three + ".csv",
                shuffled,
            )
            loose = subprocess.run(
                [sys.executable, str(SCRIPT), str(ordered)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(loose.returncode, 0, loose.stdout)
            strict = subprocess.run(
                [sys.executable, str(SCRIPT), str(ordered), "--strict-order"],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(strict.returncode, 1)
            self.assertIn("column_order", strict.stdout)

            missing = subprocess.run(
                [sys.executable, str(SCRIPT), str(directory / "missing.csv")],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(missing.returncode, 1)
            self.assertIn("file_missing", missing.stdout)

    def test_help(self):
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertIn("--masters-dir", completed.stdout)
        self.assertIn("--strict-order", completed.stdout)
        self.assertIn("--manifest", completed.stdout)


if __name__ == "__main__":
    unittest.main()
