"""icp-v2 arithmetic. Companies and people here are synthetic."""

from __future__ import annotations

import unittest

from support import SPEC, base_lead, check_rows
import check_delivery


def lead(**overrides):
    return base_lead(1, **overrides)


class ScoringMathTest(unittest.TestCase):
    def test_naics_prefixes(self):
        tier = check_delivery.industry_tier_from_naics
        cases = {
            "": "Unknown",
            "541512": "Tier 1",
            "541611": "Tier 1",
            "511210": "Tier 1",
            "518210": "Tier 1",
            "5616": "Tier 1",
            "5617": "Tier 2",
            "541330": "Tier 2",
            "541": "Tier 2",
            "237310": "Tier 3",
            "23": "Tier 3",
            "31": "Tier 3",
            "42": "Tier 3",
            "44": "Tier 3",
            "45": "Tier 3",
        }
        for code, expected in cases.items():
            with self.subTest(code=code or "(empty)"):
                self.assertEqual(tier(code, SPEC), expected)

    def test_headcount_edges_and_tier_bounds(self):
        band = check_delivery.size_band_from_count
        self.assertEqual(band(1, SPEC), "1-10")
        self.assertEqual(band(10, SPEC), "1-10")
        self.assertEqual(band(11, SPEC), "11-50")
        self.assertEqual(band(50, SPEC), "11-50")
        self.assertEqual(band(51, SPEC), "51-1000")
        self.assertEqual(band(1000, SPEC), "51-1000")
        self.assertEqual(band(1001, SPEC), "1000+")
        tier = check_delivery.tier_for_score
        self.assertEqual(tier(100, SPEC), "A")
        self.assertEqual(tier(75, SPEC), "A")
        self.assertEqual(tier(74, SPEC), "B")
        self.assertEqual(tier(60, SPEC), "B")
        self.assertEqual(tier(59, SPEC), "C")
        self.assertEqual(tier(0, SPEC), "C")

    def test_worked_examples_pass_clean(self):
        examples = {
            "proposal manager at 11-50 IT": {},
            "ceo at 1-10 construction": dict(
                naics_code="237310",
                industry="Construction",
                employee_count="6",
                icp_size_band="1-10",
                job_title="CEO",
                seniority="c_suite",
                department="executive",
                owns_proposals="no",
                contract_awards_12mo="4",
                govcon_status="Not Confirmed",
                proposal_intensity="Low",
                icp_industry_tier="Tier 3",
                icp_contact_role="Owner/exec",
                icp_rfp_exposure="Found",
                icp_score="48",
                icp_tier="C",
                icp_data_confidence="4",
                lead_cohort="fill",
            ),
            "unknown naics and size, contracts manager": dict(
                naics_code="",
                industry="",
                employee_count="",
                icp_industry_tier="Unknown",
                icp_size_band="Unknown",
                job_title="Contracts Manager",
                govcon_status="Not Confirmed",
                proposal_intensity="Low",
                contract_awards_12mo="0",
                icp_rfp_exposure="Not found",
                icp_score="62",
                icp_tier="B",
                icp_data_confidence="2",
            ),
            "ceo at 220": dict(
                naics_code="541611",
                employee_count="220",
                icp_size_band="51-1000",
                job_title="CEO",
                seniority="c_suite",
                department="executive",
                owns_proposals="no",
                govcon_status="Not Confirmed",
                proposal_intensity="High",
                contract_awards_12mo="0",
                icp_contact_role="Executive",
                icp_score="88",
            ),
            "sales manager at 1000+": dict(
                naics_code="541330",
                industry="Engineering Services",
                employee_count="2500",
                icp_size_band="1000+",
                icp_industry_tier="Tier 2",
                job_title="Sales Manager",
                department="sales",
                owns_proposals="no",
                icp_contact_role="Other",
                govcon_status="Not Confirmed",
                proposal_intensity="Low",
                contract_awards_12mo="0",
                icp_rfp_exposure="Not found",
                icp_score="55",
                icp_tier="C",
                lead_cohort="fill",
            ),
            "no title": dict(
                job_title="",
                job_title_source="",
                seniority="",
                department="",
                owns_proposals="",
                icp_contact_role="Unknown",
                employee_count="20",
                naics_code="511210",
                govcon_status="Possible",
                proposal_intensity="Low",
                contract_awards_12mo="0",
                icp_score="85",
                icp_data_confidence="3",
            ),
            "all unknown inputs": dict(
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
            ),
        }
        for name, overrides in examples.items():
            with self.subTest(name=name):
                report = check_rows([lead(**overrides)])
                self.assertEqual(report.issues, [], [(i.rule, i.message) for i in report.issues])

    def test_headcount_role_boundaries(self):
        cases = {
            10: ("1-10", "Owner/exec", "78"),
            11: ("11-50", "Owner/exec", "95"),
            50: ("11-50", "Owner/exec", "95"),
            51: ("51-1000", "Executive", "88"),
            1000: ("51-1000", "Executive", "88"),
            1001: ("1000+", "Executive", "83"),
        }
        for count, (band, role, score) in cases.items():
            with self.subTest(count=count):
                report = check_rows([lead(
                    employee_count=str(count),
                    icp_size_band=band,
                    job_title="CEO",
                    seniority="c_suite",
                    department="executive",
                    owns_proposals="no",
                    icp_contact_role=role,
                    icp_score=score,
                )])
                self.assertEqual(report.issues, [], [(i.rule, i.message) for i in report.issues])

    def test_proposal_owner_outranks_an_executive_title(self):
        report = check_rows([lead(
            employee_count="220",
            icp_size_band="51-1000",
            job_title="VP of Contracts",
            seniority="vp",
            icp_contact_role="Proposal owner",
            icp_score="95",
        )])
        self.assertEqual(report.issues, [])

    def test_grants_and_rfp_titles_do_not_set_owns_proposals(self):
        for title in ("Grants Manager", "RFP Manager"):
            with self.subTest(title=title):
                report = check_rows([lead(job_title=title, owns_proposals="no", department="other")])
                self.assertEqual(report.issues, [], [(i.rule, i.message) for i in report.issues])

    def test_known_range_without_exact_headcount(self):
        report = check_rows([lead(employee_count="")])
        self.assertEqual(report.issues, [])

    def test_score_tier_and_confidence_mismatches(self):
        score = check_rows([lead(icp_score="99")])
        self.assertEqual([i.rule for i in score.issues], ["score_total"])
        tier = check_rows([lead(icp_tier="B")])
        self.assertEqual([i.rule for i in tier.issues], ["tier_mismatch"])
        confidence = check_rows([lead(icp_data_confidence="3")])
        self.assertEqual([i.rule for i in confidence.issues], ["confidence_mismatch"])

    def test_consistent_tier_boundaries(self):
        tier_a = lead(
            employee_count="51",
            icp_size_band="51-1000",
            job_title="Sales Manager",
            department="sales",
            owns_proposals="no",
            icp_contact_role="Other",
            govcon_status="Not Confirmed",
            proposal_intensity="Low",
            contract_awards_12mo="0",
            icp_rfp_exposure="Not found",
            icp_score="75",
        )
        self.assertEqual(check_rows([tier_a]).issues, [])
        mismatch = dict(tier_a)
        mismatch["icp_tier"] = "B"
        self.assertEqual([i.rule for i in check_rows([mismatch]).issues], ["tier_mismatch"])

        tier_b = lead(
            naics_code="237310",
            icp_industry_tier="Tier 3",
            employee_count="20",
            job_title="CEO",
            seniority="c_suite",
            department="executive",
            owns_proposals="no",
            icp_contact_role="Owner/exec",
            govcon_status="Not Confirmed",
            proposal_intensity="Low",
            contract_awards_12mo="0",
            icp_rfp_exposure="Not found",
            icp_score="60",
            icp_tier="B",
        )
        self.assertEqual(check_rows([tier_b]).issues, [])
        low = dict(tier_b)
        low["icp_tier"] = "C"
        low["lead_cohort"] = "fill"
        self.assertEqual([i.rule for i in check_rows([low]).issues], ["tier_mismatch"])

    def test_open_exec_unknown_headcount_warns_and_does_not_pick_a_score(self):
        def row(score, tier, cohort):
            return lead(
                employee_count="",
                icp_size_band="Unknown",
                job_title="CEO",
                seniority="c_suite",
                department="executive",
                owns_proposals="no",
                icp_contact_role="Executive",
                govcon_status="Not Confirmed",
                proposal_intensity="Low",
                contract_awards_12mo="0",
                icp_rfp_exposure="Not found",
                icp_score=score,
                icp_tier=tier,
                icp_data_confidence="3",
                lead_cohort=cohort,
            )

        for score, tier, cohort in (
            ("80", "A", "core"),
            ("77", "A", "core"),
            ("75", "A", "core"),
            ("74", "B", "core"),
            ("60", "B", "core"),
            ("59", "C", "fill"),
            ("50", "C", "fill"),
        ):
            with self.subTest(score=score, tier=tier):
                report = check_rows([row(score, tier, cohort)])
                self.assertEqual(report.error_count, 0, [(i.rule, i.message) for i in report.issues])
                self.assertEqual([i.rule for i in report.issues], ["open_exec_unknown_headcount"])
                self.assertIn("20", report.issues[0].message)
                self.assertIn("18", report.issues[0].message)

        high = check_rows([row("74", "A", "core")])
        self.assertIn("tier_mismatch", [i.rule for i in high.issues])
        low = check_rows([row("60", "C", "fill")])
        self.assertIn("tier_mismatch", [i.rule for i in low.issues])
        under = check_rows([row("59", "B", "core")])
        self.assertIn("tier_mismatch", [i.rule for i in under.issues])

    def test_proposal_owner_with_unknown_headcount_is_not_the_open_case(self):
        report = check_rows([lead(
            employee_count="",
            icp_size_band="Unknown",
            icp_score="87",
            icp_data_confidence="3",
        )])
        self.assertEqual(report.issues, [])

    def test_role_must_match_title_and_size(self):
        labeled_exec = check_rows([lead(
            job_title="CEO",
            seniority="c_suite",
            department="executive",
            owns_proposals="no",
            icp_contact_role="Executive",
            icp_score="93",
        )])
        self.assertCountEqual(
            [i.rule for i in labeled_exec.issues],
            ["role_title_mismatch", "role_size_mismatch"],
        )
        labeled_owner = check_rows([lead(
            employee_count="220",
            icp_size_band="51-1000",
            job_title="CEO",
            seniority="c_suite",
            department="executive",
            owns_proposals="no",
            icp_contact_role="Owner/exec",
            icp_score="90",
        )])
        self.assertCountEqual(
            [i.rule for i in labeled_owner.issues],
            ["role_title_mismatch", "role_size_mismatch"],
        )

    def test_naics_and_headcount_must_match_the_score_columns(self):
        naics = check_rows([lead(naics_code="541330")])
        self.assertEqual([i.rule for i in naics.issues], ["industry_tier_naics"])
        fixed = check_rows([lead(
            naics_code="541330",
            icp_industry_tier="Tier 2",
            icp_score="85",
        )])
        self.assertEqual(fixed.issues, [])
        short = check_rows([lead(naics_code="541", icp_industry_tier="Tier 2", icp_score="85")])
        self.assertEqual(short.issues, [])
        band = check_rows([lead(icp_size_band="1-10", icp_score="83")])
        self.assertEqual([i.rule for i in band.issues], ["size_band_headcount"])

    def test_rfp_signals(self):
        missed = check_rows([lead(icp_rfp_exposure="Not found", icp_score="95")])
        self.assertIn("rfp_exposure_mismatch", [i.rule for i in missed.issues])
        invented = check_rows([lead(
            govcon_status="Not Confirmed",
            proposal_intensity="Low",
            contract_awards_12mo="0",
            icp_score="95",
        )])
        self.assertIn("rfp_exposure_mismatch", [i.rule for i in invented.issues])
        awards = check_rows([lead(
            govcon_status="Not Confirmed",
            proposal_intensity="Low",
            contract_awards_12mo="3",
        )])
        self.assertEqual(awards.issues, [])

    def test_cohort_guidance_is_a_warning(self):
        unknown_as_core = check_rows([lead(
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
            lead_cohort="core",
        )])
        self.assertEqual(unknown_as_core.error_count, 0)
        self.assertEqual([i.rule for i in unknown_as_core.issues], ["cohort_core"])
        researched_as_unknown = check_rows([lead(lead_cohort="unknown")])
        self.assertEqual(researched_as_unknown.error_count, 0)
        self.assertEqual([i.rule for i in researched_as_unknown.issues], ["cohort_unknown"])

    def test_model_version_and_empty_result(self):
        version = check_rows([lead(icp_model_version="icp-v1")])
        self.assertEqual([i.rule for i in version.issues], ["model_version"])
        result = check_rows([lead(icp_result="Qualified - Likely")])
        self.assertEqual([i.rule for i in result.issues], ["icp_result_empty"])


if __name__ == "__main__":
    unittest.main()
