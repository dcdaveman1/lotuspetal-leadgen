"""The spec is the contract Dave reviews. These tests lock the v3 shape."""

from __future__ import annotations

import json
import unittest

from support import COLUMNS, QA_DIR, SPEC

V2_HEADER = (
    "schema_version,lead_id,lead_source_list,source_type,source_name,data_source,"
    "company_id,uei,company_name,company_domain,company_phone,company_state,industry,"
    "naics_code,employee_count,contract_awards_12mo,award_value_12mo,primary_agency,"
    "first_name,last_name,job_title,job_title_source,seniority,department,linkedin_url,"
    "apollo_person_id,owns_proposals,contact_state,time_zone,email,email_type,email_status,"
    "phone_direct,phone_type,additional_phones,additional_phone_types,enriched_at,"
    "icp_model_version,icp_score,icp_result,revenue_range,proposal_intensity,govcon_status,"
    "operational_complexity"
).split(",")

V3_ADDED = [
    "icp_tier",
    "icp_industry_tier",
    "icp_size_band",
    "icp_contact_role",
    "icp_rfp_exposure",
    "icp_data_confidence",
    "lead_cohort",
    "icp_scoring_method",
    "revenue_figure_usd",
]


class SpecContractTest(unittest.TestCase):
    def test_column_list_starts_from_v2_and_adds_v3(self):
        expected = [name for name in V2_HEADER if name != "operational_complexity"] + V3_ADDED
        self.assertEqual(COLUMNS, expected)
        self.assertEqual(len(COLUMNS), 52)
        self.assertNotIn("operational_complexity", COLUMNS)
        self.assertEqual(SPEC["file"]["dropped_columns"], ["operational_complexity"])
        self.assertEqual(
            SPEC["file"]["not_added_columns"],
            ["contact_search", "contact_rank", "revenue_figure_source"],
        )

    def test_open_items_stay_configurable(self):
        opened = SPEC["open_items"]
        self.assertIsNone(opened["schema_version"]["expected"])
        self.assertTrue(opened["schema_version"]["require_non_empty"])
        self.assertFalse(opened["enforce_column_order"])
        self.assertEqual(opened["row_count_warning_above"], 400)
        self.assertFalse(opened["row_count_hard_cap"])
        self.assertEqual(opened["fill_cohort_tag"]["status"], "open")
        self.assertEqual(opened["fill_cohort_tag"]["proposed_value"], "fill")
        by_name = {column["name"]: column for column in SPEC["columns"]}
        for name in ("seniority", "department"):
            self.assertTrue(by_name[name]["included"])
            self.assertTrue(by_name[name]["open"])
            self.assertEqual(by_name[name]["required_on"], "never")

    def test_enums(self):
        enums = SPEC["enums"]
        self.assertEqual(enums["data_source"], ["apollo", "clay", "portal", "research", "other"])
        self.assertEqual(enums["job_title_source"], ["portal", "apollo", "clay", "research", "both"])
        self.assertEqual(enums["icp_tier"], ["A", "B", "C"])
        self.assertEqual(enums["icp_industry_tier"], ["Tier 1", "Tier 2", "Tier 3", "Unknown"])
        self.assertEqual(enums["icp_size_band"], ["1-10", "11-50", "51-1000", "1000+", "Unknown"])
        self.assertEqual(
            enums["icp_contact_role"],
            ["Proposal owner", "Owner/exec", "Executive", "Other", "Unknown"],
        )
        self.assertEqual(enums["icp_rfp_exposure"], ["Found", "Not found"])
        self.assertEqual(enums["icp_scoring_method"], ["research", "script"])
        self.assertEqual(enums["lead_cohort_exact"], ["core", "unknown", "fill"])
        self.assertEqual(
            enums["revenue_range"],
            ["Below $2M", "$2M-$5M", "$5M-$10M", "$10M-$25M", "$25M-$50M", "$50M-$100M", "Above $100M"],
        )
        self.assertEqual(enums["proposal_intensity"], ["High", "Medium", "Low"])
        self.assertEqual(enums["govcon_status"], ["Confirmed", "Possible", "Not Confirmed"])
        self.assertEqual(enums["email_type"], ["business", "generic", "personal"])
        self.assertEqual(enums["email_status"], ["verified", "catch_all", "unverified"])
        self.assertEqual(enums["phone_type"], ["mobile", "direct", "company_main", "shared_office", "toll_free"])
        self.assertEqual(enums["seniority"], ["owner", "c_suite", "vp", "director", "manager", "individual"])
        self.assertEqual(
            enums["department"],
            ["executive", "operations", "sales", "business_development", "proposals", "other"],
        )
        self.assertEqual(enums["source_type"], ["usaspending", "portal"])
        self.assertEqual(enums["owns_proposals"], ["yes", "no"])
        self.assertEqual(SPEC["patterns"]["lead_cohort"], r"^(?:core|unknown|fill|exp-[a-z0-9-]+)$")
        self.assertEqual(SPEC["patterns"]["phone_e164"], r"^\+1\d{10}$")
        self.assertEqual(SPEC["patterns"]["icp_data_confidence"], r"^[0-4]$")

    def test_filler_exceptions_are_exact(self):
        self.assertEqual(
            SPEC["filler_exceptions"],
            {
                "icp_industry_tier": ["Unknown"],
                "icp_size_band": ["Unknown"],
                "icp_contact_role": ["Unknown"],
                "icp_rfp_exposure": ["Not found"],
                "lead_cohort": ["unknown"],
            },
        )
        for word in ("Unknown", "unknown", "Not found", "N/A", "TBD", "none", "-"):
            self.assertIn(word, SPEC["filler_words"])

    def test_spec_file_is_json(self):
        parsed = json.loads((QA_DIR / "spec.json").read_text(encoding="utf-8"))
        self.assertEqual(parsed["spec_id"], "delivery-v3")
        self.assertEqual(parsed["base_spec"], "2026-11-v2")


if __name__ == "__main__":
    unittest.main()
