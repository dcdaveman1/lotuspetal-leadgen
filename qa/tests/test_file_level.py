"""File, manifest, and repeat-check behavior. Master rows are synthetic."""

from __future__ import annotations

import json
import unittest
from copy import deepcopy

from support import COLUMNS, LIST_ID, SPEC, base_lead, check_rows, write_csv


def errors(report):
    return [issue.rule for issue in report.issues if issue.severity == "error"]


def bulk(count):
    rows = []
    for number in range(1, count + 1):
        uei = f"{number:012d}"
        rows.append(base_lead(
            number,
            company_id=uei,
            uei=uei,
            company_name=f"Example Systems {number}",
        ))
    return rows


class FileLevelTest(unittest.TestCase):
    def test_filenames_and_ids(self):
        self.assertEqual(check_rows([base_lead()], filename=f"{LIST_ID}_v2.csv").issues, [])
        self.assertEqual(check_rows([base_lead()], filename=f"{LIST_ID}_v12.csv").issues, [])
        for name in (
            "2026-13-01_usaspending_list01.csv",
            "2026-12-17_clay_list01.csv",
            "2026-12-17_usaspending_List01.csv",
            "2026-12-17_usaspending_list01.CSV",
            "list01.csv",
            "2026-12-17_usaspending_list_01.csv",
        ):
            with self.subTest(filename=name):
                report = check_rows([base_lead()], filename=name)
                self.assertEqual(errors(report), ["filename"])

        portal_id = "2026-12-17_portal_list-01"
        portal = base_lead(
            lead_id=f"{portal_id}-0001",
            lead_source_list=portal_id,
            source_type="portal",
            source_name="Example Portal",
            data_source="portal",
            company_id="EXAMPLE SYSTEMS|NC",
            uei="",
        )
        self.assertEqual(check_rows([portal], filename=f"{portal_id}.csv").issues, [])
        lower = dict(portal)
        lower["company_id"] = "Example Systems|NC"
        self.assertEqual(errors(check_rows([lower], filename=f"{portal_id}.csv")), ["portal_company_id"])

        mismatched_source = base_lead(source_type="portal", company_id="EXAMPLE SYSTEMS|NC", uei="")
        self.assertEqual(errors(check_rows([mismatched_source])), ["source_type_filename"])
        self.assertEqual(errors(check_rows([base_lead(lead_source_list="other-list")])), ["lead_source_list"])
        for lead_id in (f"{LIST_ID}-001", f"{LIST_ID}-00001", f"{LIST_ID}-B0001"):
            with self.subTest(lead_id=lead_id):
                self.assertEqual(errors(check_rows([base_lead(lead_id=lead_id)])), ["lead_id"])

    def test_accounts_rows(self):
        account = base_lead(lead_id=f"{LIST_ID}-A0001")
        for column in (
            "first_name", "last_name", "job_title", "job_title_source", "seniority",
            "department", "linkedin_url", "apollo_person_id", "owns_proposals",
            "contact_state", "time_zone", "email", "email_type", "email_status",
            "phone_direct", "phone_type", "additional_phones", "additional_phone_types",
            "icp_model_version", "icp_score", "icp_tier", "icp_industry_tier",
            "icp_size_band", "icp_contact_role", "icp_rfp_exposure", "icp_data_confidence",
            "lead_cohort", "icp_scoring_method",
        ):
            account[column] = ""
        self.assertEqual(
            check_rows([account], filename=f"{LIST_ID}_accounts.csv").issues,
            [],
        )
        person_on_accounts = check_rows([base_lead()], filename=f"{LIST_ID}_accounts.csv")
        self.assertEqual(person_on_accounts.error_count, 0)
        self.assertEqual([i.rule for i in person_on_accounts.issues], ["person_id_in_accounts_file"])
        account_on_main = check_rows([base_lead(lead_id=f"{LIST_ID}-A0001")])
        self.assertEqual(account_on_main.error_count, 0)
        self.assertEqual([i.rule for i in account_on_main.issues], ["accounts_id_in_main_file"])

    def test_duplicates_do_not_print_contact_values(self):
        email = "test.person1@example.com"
        phone = "+19195550001"
        lead_id = f"{LIST_ID}-0001"
        duplicated_id = check_rows([
            base_lead(1),
            base_lead(2, lead_id=lead_id),
        ])
        self.assertEqual(errors(duplicated_id), ["duplicate_lead_id"])
        duplicated_email = check_rows([
            base_lead(1),
            base_lead(2, email=email),
        ])
        self.assertEqual(errors(duplicated_email), ["duplicate_email"])
        self.assertNotIn(email, json.dumps(duplicated_email.to_dict()))
        duplicated_phone = check_rows([
            base_lead(1),
            base_lead(2, phone_direct=phone),
        ])
        self.assertEqual(errors(duplicated_phone), ["duplicate_phone"])
        self.assertNotIn(phone, json.dumps(duplicated_phone.to_dict()))
        mixed_case = check_rows([
            base_lead(1),
            base_lead(2, email="TEST.PERSON1@example.com"),
        ])
        self.assertEqual(errors(mixed_case), ["email_lowercase", "duplicate_email"])

    def test_schema_version_and_column_set(self):
        self.assertEqual(errors(check_rows([base_lead(schema_version="")])), ["required"])
        mismatch = check_rows([base_lead(1), base_lead(2, schema_version="other-draft")])
        self.assertEqual(errors(mismatch), ["schema_version_mismatch"])

        spec = deepcopy(SPEC)
        spec["open_items"]["schema_version"]["expected"] = "delivery-v3"
        self.assertEqual(errors(check_rows([base_lead()], spec=spec)), ["schema_version_expected"])
        self.assertEqual(check_rows([base_lead(schema_version="delivery-v3")], spec=spec).issues, [])

        shuffled = COLUMNS[1:] + COLUMNS[:1]
        self.assertEqual(check_rows([base_lead()], columns=shuffled).issues, [])
        strict = check_rows([base_lead()], columns=shuffled, strict_order=True)
        self.assertEqual(errors(strict), ["column_order"])
        spec_order = deepcopy(SPEC)
        spec_order["open_items"]["enforce_column_order"] = True
        self.assertEqual(errors(check_rows([base_lead()], columns=shuffled, spec=spec_order)), ["column_order"])

        missing = [column for column in COLUMNS if column != "phone_direct"]
        self.assertEqual(errors(check_rows([base_lead()], columns=missing)), ["missing_column"])
        dropped = check_rows(
            [base_lead(operational_complexity="Low")],
            columns=COLUMNS + ["operational_complexity"],
        )
        self.assertEqual(errors(dropped), ["dropped_column"])
        not_added = check_rows(
            [base_lead(contact_search="x")],
            columns=COLUMNS + ["contact_search"],
        )
        self.assertEqual(errors(not_added), ["not_added_column"])
        unknown = check_rows([base_lead(notes="x")], columns=COLUMNS + ["notes"])
        self.assertEqual(errors(unknown), ["unknown_column"])

        excluded = deepcopy(SPEC)
        for column in excluded["columns"]:
            if column["name"] in {"seniority", "department"}:
                column["included"] = False
        kept = [column for column in COLUMNS if column not in {"seniority", "department"}]
        self.assertEqual(check_rows([base_lead()], columns=kept, spec=excluded).issues, [])
        present = check_rows([base_lead()], spec=excluded)
        self.assertEqual(errors(present), ["column_excluded", "column_excluded"])
        self.assertEqual(
            [issue.column for issue in present.issues],
            ["seniority", "department"],
        )

    def test_row_count_contacts_encoding_and_shape(self):
        self.assertEqual(check_rows(bulk(400)).issues, [])
        over = check_rows(bulk(401))
        self.assertEqual(over.error_count, 0)
        self.assertEqual([i.rule for i in over.issues], ["row_count_convention"])
        self.assertEqual(check_rows([base_lead(number) for number in range(1, 4)]).issues, [])
        crowded = check_rows([base_lead(number) for number in range(1, 5)])
        self.assertEqual(crowded.error_count, 0)
        self.assertEqual([i.rule for i in crowded.issues], ["contacts_per_company"])

        bom = check_rows([base_lead()], mutate_file=lambda path: path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes()))
        self.assertEqual(bom.error_count, 0)
        self.assertEqual([i.rule for i in bom.issues], ["utf8_bom"])
        trash = check_rows([base_lead()], mutate_file=lambda path: path.write_bytes(b"\xff\xfe"))
        self.assertEqual(errors(trash), ["utf8_decode"])
        blank = check_rows([base_lead()], mutate_file=lambda path: path.write_bytes(path.read_bytes() + b"\n"))
        self.assertEqual(blank.error_count, 0)
        self.assertEqual([i.rule for i in blank.issues], ["blank_row"])

        header_only = check_rows(raw_text=",".join(COLUMNS) + "\n")
        self.assertEqual(errors(header_only), ["no_data_rows"])
        empty = check_rows(raw_text="")
        self.assertEqual(errors(empty), ["no_header"])
        short = check_rows(raw_text=",".join(COLUMNS) + "\nonly,two\n")
        self.assertIn("row_width", errors(short))

        row = base_lead()
        header = COLUMNS + ["schema_version"]
        raw = ",".join(header) + "\n" + ",".join([row[column] for column in COLUMNS] + [row["schema_version"]]) + "\n"
        duplicated_header = check_rows(raw_text=raw)
        self.assertEqual(errors(duplicated_header), ["duplicate_header"])

    def test_manifest(self):
        good = {
            "row_count": 1,
            "checksum": "sha256:AUTO",
            "run_id": "run-2026-12-17-001",
            "rules_version": "abc123",
            "checker_result": "pending",
            "file": "AUTO",
        }
        self.assertEqual(check_rows([base_lead()], manifest=good).issues, [])
        plain = dict(good)
        plain["checksum"] = "AUTO"
        self.assertEqual(check_rows([base_lead()], manifest=plain).issues, [])
        omitted = {key: value for key, value in good.items() if key != "checker_result"}
        missing_result = check_rows([base_lead()], manifest=omitted)
        self.assertEqual(missing_result.error_count, 0)
        self.assertEqual([i.rule for i in missing_result.issues], ["manifest_checker_result"])
        self.assertIn("manifest_row_count", errors(check_rows([base_lead()], manifest={**good, "row_count": 9})))
        self.assertIn("manifest_checksum", errors(check_rows([base_lead()], manifest={**good, "checksum": "deadbeef"})))
        self.assertIn("manifest_field", errors(check_rows([base_lead()], manifest={
            "row_count": 1, "checksum": "AUTO", "rules_version": "abc123",
        })))
        self.assertIn(
            "manifest_checker_result",
            errors(check_rows([base_lead()], manifest={**good, "checker_result": "maybe"})),
        )
        self.assertIn(
            "manifest_field",
            errors(check_rows([base_lead()], manifest={**good, "file": "not-the-csv.csv"})),
        )

    def test_missing_manifest_file(self):
        import tempfile
        from pathlib import Path

        from check_delivery import check_path

        with tempfile.TemporaryDirectory() as tmp:
            written = write_csv(Path(tmp), [base_lead()], f"{LIST_ID}.csv", COLUMNS)
            missing = check_path(written, manifest_path=Path(tmp) / "missing.manifest.json")
        self.assertEqual(errors(missing), ["manifest_missing"])

    def test_repeat_check(self):
        unrelated = [{
            "uei": "ZZZZZZZZZZZZ",
            "company_name": "Unrelated Holdings",
            "state": "CA",
            "status": "delivered",
        }]
        email_hit = check_rows([base_lead()], masters={
            "contacts": [{"email": "test.person1@example.com", "phone": "", "status": "delivered"}],
            "companies": unrelated,
        })
        self.assertEqual(errors(email_hit), ["repeat_email"])
        self.assertNotIn("test.person1@example.com", json.dumps(email_hit.to_dict()))

        phone_hit = check_rows([base_lead()], masters={
            "contacts": [{"email": "", "phone": "9195550001", "status": "delivered"}],
            "companies": unrelated,
        })
        self.assertEqual(errors(phone_hit), ["repeat_phone"])
        self.assertNotIn("+19195550001", json.dumps(phone_hit.to_dict()))
        self.assertNotIn("9195550001", json.dumps(phone_hit.to_dict()))

        held = check_rows([base_lead()], masters={
            "contacts": [{"email": "test.person1@example.com", "phone": "9195550001", "status": "held"}],
            "companies": [{
                "uei": "ABC123DEF456",
                "company_name": "Example Systems",
                "state": "NC",
                "status": "backlog",
            }],
        })
        self.assertEqual(held.issues, [])

        by_uei = check_rows([base_lead()], masters={
            "contacts": [{"email": "", "phone": "", "status": "delivered"}],
            "companies": [{
                "uei": "ABC123DEF456",
                "company_name": "Other Holdings",
                "state": "CA",
                "status": "delivered",
            }],
        })
        self.assertEqual(errors(by_uei), ["repeat_company_uei"])

        by_name = check_rows([base_lead()], masters={
            "contacts": [{"email": "", "phone": ""}],
            "companies": [{
                "company_name": "Example Systems LLC",
                "state": "NC",
                "status": "delivered",
            }],
        })
        self.assertEqual(errors(by_name), ["repeat_company_name_state"])

        different_uei = check_rows([base_lead()], masters={
            "contacts": [{"email": "", "phone": ""}],
            "companies": [{
                "uei": "ZZZZZZZZZZZZ",
                "company_name": "Example Systems",
                "state": "NC",
                "status": "delivered",
            }],
        })
        self.assertEqual(different_uei.issues, [])

        other_state = check_rows([base_lead()], masters={
            "contacts": [{"email": "", "phone": ""}],
            "companies": [{"company_name": "Example Systems", "state": "CA", "status": "delivered"}],
        })
        self.assertEqual(other_state.issues, [])

        missing_state = check_rows([base_lead(company_state="")], masters={
            "contacts": [{"email": "", "phone": ""}],
            "companies": [{"company_name": "Example Systems", "state": "NC", "status": "delivered"}],
        })
        self.assertEqual(missing_state.error_count, 0)
        self.assertEqual([i.rule for i in missing_state.issues], ["repeat_company_unsure"])

        similar = check_rows([base_lead(
            company_name="Example Systemz",
            company_phone="+19195550999",
        )], masters={
            "contacts": [{"email": "", "phone": ""}],
            "companies": [{
                "company_name": "Example Systems",
                "state": "NC",
                "domain": "example.com",
                "phone": "+19195550999",
                "status": "delivered",
            }],
        })
        self.assertEqual(errors(similar), ["repeat_company_similar"])

        one_fact = check_rows([base_lead(company_name="Example Systemz")], masters={
            "contacts": [{"email": "", "phone": ""}],
            "companies": [{
                "company_name": "Example Systems",
                "state": "NC",
                "domain": "example.com",
                "status": "delivered",
            }],
        })
        self.assertEqual(one_fact.error_count, 0)
        self.assertEqual([i.rule for i in one_fact.issues], ["repeat_company_unsure"])

        domain_only = check_rows([base_lead(company_name="Totally Unrelated Holdings")], masters={
            "contacts": [{"email": "", "phone": ""}],
            "companies": [{
                "company_name": "Example Systems",
                "state": "NC",
                "domain": "example.com",
                "phone": "+19195550999",
                "status": "delivered",
            }],
        })
        self.assertEqual(domain_only.issues, [])

        absent = check_rows([base_lead()], masters={})
        self.assertEqual(errors(absent), ["masters_missing", "masters_missing"])


if __name__ == "__main__":
    unittest.main()
