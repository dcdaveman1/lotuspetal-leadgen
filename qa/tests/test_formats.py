"""Column formats, enums, and filler words. All values are synthetic."""

from __future__ import annotations

import json
import unittest

from support import COLUMNS, SPEC, base_lead, check_rows


def errors(report):
    return [issue.rule for issue in report.issues if issue.severity == "error"]


class FormatTest(unittest.TestCase):
    def test_valid_row_and_quoted_comma(self):
        self.assertEqual(check_rows([base_lead()]).issues, [])
        quoted = base_lead(
            company_name="Example, Systems",
            primary_agency="Department of Example, Office of Tests",
        )
        self.assertEqual(check_rows([quoted]).issues, [])

    def test_phone_only_sequence_gate_and_lowercase_email(self):
        self.assertEqual(check_rows([base_lead(email="", email_type="", email_status="")]).issues, [])
        self.assertEqual(check_rows([base_lead(email="", email_type="", email_status="catch_all")]).issues, [])
        retained = check_rows([base_lead(email="", email_type="business")])
        self.assertEqual(errors(retained), ["email_type_without_email"])

        self.assertEqual(check_rows([base_lead(email_status="catch_all")]).issues, [])
        self.assertEqual(
            check_rows([base_lead(email_status="catch_all", enriched_at="2026-11-30")]).issues,
            [],
        )
        other_domain = check_rows([base_lead(
            email_status="catch_all",
            email="test.person1@other.example",
        )])
        self.assertEqual(errors(other_domain), ["catch_all_domain"])
        early = check_rows([base_lead(email_status="catch_all", enriched_at="2026-11-29")])
        self.assertEqual(errors(early), ["catch_all_before_policy"])
        verified_other = check_rows([base_lead(email="test.person1@other.example")])
        self.assertEqual(verified_other.issues, [])
        unverified = check_rows([base_lead(email_status="unverified")])
        self.assertEqual(errors(unverified), ["sequence_email_gate"])
        blank_status = check_rows([base_lead(email_status="")])
        self.assertEqual(errors(blank_status), ["sequence_email_gate"])

        mixed = "Test.Person1@example.com"
        report = check_rows([base_lead(email=mixed)])
        self.assertEqual(errors(report), ["email_lowercase"])
        self.assertNotIn(mixed, json.dumps(report.to_dict()))

    def test_phone_rules_do_not_echo_the_number(self):
        bad = "+1 (919) 555-0100"
        report = check_rows([base_lead(phone_direct=bad)])
        self.assertEqual(errors(report), ["phone_e164"])
        self.assertNotIn(bad, json.dumps(report.to_dict()))
        self.assertNotIn("9195550100", json.dumps(report.to_dict()))
        for value in ("9195550100", "+1919555010", "+191955501000", "+441234567890", "+1 9195550100"):
            with self.subTest(value=value):
                self.assertIn("phone_e164", errors(check_rows([base_lead(phone_direct=value)])))
        missing = check_rows([base_lead(phone_direct="")])
        self.assertEqual(errors(missing), ["required"])
        filler = check_rows([base_lead(phone_direct="Unknown")])
        self.assertEqual(errors(filler), ["filler"])
        same = check_rows([base_lead(company_phone="+19195550001")])
        self.assertEqual(errors(same), ["company_phone_equals_direct"])

    def test_additional_phones(self):
        self.assertEqual(check_rows([base_lead(
            additional_phones="+19195550199",
            additional_phone_types="direct",
        )]).issues, [])
        self.assertEqual(check_rows([base_lead(
            additional_phones="+19195550199",
            additional_phone_types="company_main",
        )]).issues, [])
        repeat = check_rows([base_lead(
            additional_phones="+19195550001",
            additional_phone_types="mobile",
        )])
        self.assertEqual(repeat.error_count, 0)
        self.assertEqual([i.rule for i in repeat.issues], ["additional_phone_repeats_direct"])
        dupes = check_rows([base_lead(
            additional_phones="+19195550111,+19195550111",
            additional_phone_types="mobile,direct",
        )])
        self.assertIn("duplicate_phone", errors(dupes))
        fewer = check_rows([base_lead(
            additional_phones="+19195550111,+19195550112",
            additional_phone_types="mobile",
        )])
        self.assertEqual(fewer.error_count, 0)
        self.assertEqual([i.rule for i in fewer.issues], ["additional_phone_type_count"])
        more = check_rows([base_lead(
            additional_phones="+19195550111",
            additional_phone_types="mobile,direct",
        )])
        self.assertEqual(errors(more), ["additional_phone_type_count"])
        malformed = check_rows([base_lead(additional_phones="+19195550111,9195550112")])
        self.assertEqual(errors(malformed), ["additional_phone"])
        typed = check_rows([base_lead(additional_phone_types="mobile")])
        self.assertEqual(errors(typed), ["additional_phone_type"])
        fax = check_rows([base_lead(
            additional_phones="+19195550111",
            additional_phone_types="fax",
        )])
        self.assertEqual(errors(fax), ["additional_phone_type"])

    def test_allowed_enum_values_pass(self):
        safe = {
            "data_source": SPEC["enums"]["data_source"],
            "job_title_source": SPEC["enums"]["job_title_source"],
            "email_type": SPEC["enums"]["email_type"],
            "phone_type": SPEC["enums"]["phone_type"],
            "seniority": SPEC["enums"]["seniority"],
            "department": SPEC["enums"]["department"],
            "revenue_range": SPEC["enums"]["revenue_range"],
            "proposal_intensity": SPEC["enums"]["proposal_intensity"],
            "govcon_status": SPEC["enums"]["govcon_status"],
            "icp_scoring_method": SPEC["enums"]["icp_scoring_method"],
        }
        for column, values in safe.items():
            for value in values:
                with self.subTest(column=column, value=value):
                    report = check_rows([base_lead(**{column: value})])
                    self.assertEqual(report.issues, [], (column, value, errors(report)))
        for status in ("verified", "catch_all"):
            self.assertEqual(check_rows([base_lead(email_status=status)]).issues, [])

    def test_bad_enum_values_fail(self):
        columns = [
            "data_source", "job_title_source", "email_type", "email_status", "phone_type",
            "seniority", "department", "revenue_range", "proposal_intensity", "govcon_status",
            "icp_scoring_method", "owns_proposals", "source_type", "icp_tier",
            "icp_industry_tier", "icp_size_band", "icp_contact_role", "icp_rfp_exposure",
        ]
        for column in columns:
            with self.subTest(column=column):
                report = check_rows([base_lead(**{column: "nope"})])
                self.assertEqual(errors(report), ["enum"], (column, errors(report)))
        later = check_rows([base_lead(source_type="inbound_form")])
        self.assertEqual(errors(later), ["enum"])
        cohort = check_rows([base_lead(lead_cohort="nope")])
        self.assertEqual(errors(cohort), ["cohort"])

    def test_filler_words_and_the_five_real_values(self):
        for word in ("Unknown", "unknown", "Not found", "N/A", "n/a", "TBD", "none", "None", "-", "—", "–"):
            with self.subTest(word=word):
                report = check_rows([base_lead(source_name=word)])
                self.assertEqual(errors(report), ["filler"])
        self.assertEqual(errors(check_rows([base_lead(lead_cohort="Unknown")])), ["filler"])
        self.assertEqual(errors(check_rows([base_lead(icp_industry_tier="unknown")])), ["filler"])
        self.assertEqual(errors(check_rows([base_lead(company_name="Not found")])), ["filler"])

        industry = check_rows([base_lead(
            naics_code="",
            icp_industry_tier="Unknown",
            icp_score="80",
            icp_data_confidence="3",
        )])
        self.assertEqual(industry.issues, [])
        size = check_rows([base_lead(
            employee_count="",
            icp_size_band="Unknown",
            icp_score="87",
            icp_data_confidence="3",
        )])
        self.assertEqual(size.issues, [])
        role = check_rows([base_lead(
            job_title="",
            job_title_source="",
            seniority="",
            department="",
            owns_proposals="",
            icp_contact_role="Unknown",
            icp_score="85",
            icp_data_confidence="3",
        )])
        self.assertEqual(role.issues, [])
        rfp = check_rows([base_lead(
            govcon_status="Not Confirmed",
            proposal_intensity="Low",
            contract_awards_12mo="0",
            icp_rfp_exposure="Not found",
            icp_score="95",
        )])
        self.assertEqual(rfp.issues, [])
        cohort = check_rows([base_lead(
            naics_code="",
            industry="",
            employee_count="",
            icp_industry_tier="Unknown",
            icp_size_band="Unknown",
            job_title="",
            job_title_source="",
            seniority="",
            department="",
            owns_proposals="",
            icp_contact_role="Unknown",
            govcon_status="Not Confirmed",
            proposal_intensity="Low",
            contract_awards_12mo="0",
            icp_rfp_exposure="Not found",
            icp_score="47",
            icp_tier="C",
            icp_data_confidence="1",
            lead_cohort="unknown",
        )])
        self.assertEqual(cohort.issues, [])

    def test_cohort_spellings(self):
        self.assertEqual(check_rows([base_lead(lead_cohort="fill")]).issues, [])
        self.assertEqual(check_rows([base_lead(lead_cohort="exp-facilities-2026-12")]).issues, [])
        for value in ("exp-", "exp-Facilities", "Fill", "experiment", "core "):
            with self.subTest(value=value):
                report = check_rows([base_lead(lead_cohort=value)])
                self.assertTrue(errors(report), value)

    def test_dates_states_numbers_and_codes(self):
        self.assertEqual(check_rows([base_lead(enriched_at="2024-02-29")]).issues, [])
        for value in ("2026-02-31", "2026-02-29", "2026-13-01", "12/17/2026", "2026-12-17T00:00:00"):
            with self.subTest(date=value):
                self.assertEqual(errors(check_rows([base_lead(enriched_at=value)])), ["date"])
        self.assertEqual(check_rows([base_lead(company_state="PR", contact_state="DC")]).issues, [])
        for value in ("nc", "California", "ZZ", "N"):
            with self.subTest(state=value):
                self.assertEqual(errors(check_rows([base_lead(company_state=value)])), ["state"])
        for value in ("2500000", "2500000.5", "2500000.50", "0", "0.50"):
            with self.subTest(revenue=value):
                self.assertEqual(check_rows([base_lead(revenue_figure_usd=value)]).issues, [])
        for value in ("2500000.555", "$2500000", "2,500,000", "00.50", ".50"):
            with self.subTest(revenue=value):
                self.assertEqual(errors(check_rows([base_lead(revenue_figure_usd=value)])), ["revenue_figure"])
        for value in ("4.0", "04", "5", "4 "):
            with self.subTest(confidence=value):
                self.assertTrue(errors(check_rows([base_lead(icp_data_confidence=value)])))
        self.assertEqual(errors(check_rows([base_lead(icp_score="100.0")])), ["icp_score"])
        self.assertEqual(errors(check_rows([base_lead(employee_count="32.0")])), ["integer"])
        self.assertEqual(errors(check_rows([base_lead(naics_code="5415120")])), ["naics"])
        self.assertEqual(errors(check_rows([base_lead(uei="ABC123")])), ["uei"])
        self.assertEqual(
            errors(check_rows([base_lead(uei="ABC123DEF457")])),
            ["company_id_uei_mismatch"],
        )
        missing_uei = check_rows([base_lead(uei="")])
        self.assertEqual(missing_uei.error_count, 0)
        self.assertEqual([i.rule for i in missing_uei.issues], ["usaspending_uei_missing"])
        self.assertEqual(errors(check_rows([base_lead(source_name="List 01 ")])), ["whitespace"])
        self.assertEqual(errors(check_rows([base_lead(linkedin_url="http://linkedin.com/in/test")])), ["url"])
        self.assertEqual(check_rows([base_lead(
            linkedin_url="https://www.linkedin.com/in/test-person",
        )]).issues, [])
        self.assertEqual(errors(check_rows([base_lead(time_zone="Eastern")])), ["timezone"])
        self.assertEqual(errors(check_rows([base_lead(company_domain="gmail.com")])), ["free_mail_domain"])
        self.assertEqual(check_rows([base_lead(company_domain="mail.example.com")]).issues, [])
        self.assertIn("seniority_without_title", errors(check_rows([base_lead(seniority="manager", job_title="")])))
        self.assertIn(
            "owns_proposals",
            errors(check_rows([base_lead(job_title="CEO", seniority="c_suite", department="executive")])),
        )

    def test_every_active_column_is_on_the_valid_row(self):
        row = base_lead()
        self.assertEqual(list(row), COLUMNS)


if __name__ == "__main__":
    unittest.main()
