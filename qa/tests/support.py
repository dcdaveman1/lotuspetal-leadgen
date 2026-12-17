"""Shared builders for delivery-checker tests.

Every person, company, email, and phone here is synthetic. Nothing in this
module is a lead.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import tempfile
from pathlib import Path

QA_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QA_DIR))

import check_delivery  # noqa: E402

SPEC = check_delivery.load_spec(QA_DIR / "spec.json")
COLUMNS = check_delivery.column_names(SPEC)
LIST_ID = "2026-12-17_usaspending_list01"
FILENAME = LIST_ID + ".csv"
SCRIPT = QA_DIR / "check_delivery.py"


def base_lead(n: int = 1, **overrides: str) -> dict[str, str]:
    """One consistent tier-A proposal-manager lead. Score 100, confidence 4."""
    row = {name: "" for name in COLUMNS}
    row.update({
        "schema_version": "v3-unspecified",
        "lead_id": f"{LIST_ID}-{n:04d}",
        "lead_source_list": LIST_ID,
        "source_type": "usaspending",
        "source_name": "List 01",
        "data_source": "apollo",
        "company_id": "ABC123DEF456",
        "uei": "ABC123DEF456",
        "company_name": "Example Systems",
        "company_domain": "example.com",
        "company_state": "NC",
        "industry": "Custom Computer Programming Services",
        "naics_code": "541512",
        "employee_count": "32",
        "contract_awards_12mo": "2",
        "award_value_12mo": "150000",
        "primary_agency": "Department of Example",
        "first_name": "Test",
        "last_name": f"Person{n}",
        "job_title": "Proposal Manager",
        "job_title_source": "apollo",
        "seniority": "manager",
        "department": "proposals",
        "owns_proposals": "yes",
        "contact_state": "NC",
        "time_zone": "America/New_York",
        "email": f"test.person{n}@example.com",
        "email_type": "business",
        "email_status": "verified",
        "phone_direct": f"+1919555{n:04d}",
        "phone_type": "mobile",
        "enriched_at": "2026-12-17",
        "icp_model_version": "icp-v2",
        "icp_score": "100",
        "icp_result": "",
        "revenue_range": "$5M-$10M",
        "proposal_intensity": "High",
        "govcon_status": "Confirmed",
        "icp_tier": "A",
        "icp_industry_tier": "Tier 1",
        "icp_size_band": "11-50",
        "icp_contact_role": "Proposal owner",
        "icp_rfp_exposure": "Found",
        "icp_data_confidence": "4",
        "lead_cohort": "core",
        "icp_scoring_method": "script",
        "revenue_figure_usd": "7500000",
    })
    row.update(overrides)
    return row


def write_csv(directory: Path, rows: list[dict[str, str]], filename: str, columns: list[str]) -> Path:
    path = directory / filename
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})
    return path


def _write_dicts(path: Path, records: list[dict[str, str]]) -> None:
    fieldnames: list[str] = []
    for record in records:
        for key in record:
            if key not in fieldnames:
                fieldnames.append(key)
    if not fieldnames:
        fieldnames = ["id"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for record in records:
            writer.writerow(record)


def check_rows(
    rows: list[dict[str, str]] | None = None,
    *,
    filename: str = FILENAME,
    columns: list[str] | None = None,
    spec: dict | None = None,
    strict_order: bool = False,
    manifest: dict | None = None,
    masters: dict | None = None,
    raw_text: str | None = None,
    mutate_file=None,
):
    columns = columns if columns is not None else list(COLUMNS)
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        path = directory / filename
        if raw_text is not None:
            path.write_text(raw_text, encoding="utf-8")
        else:
            write_csv(directory, rows or [], filename, columns)
        if mutate_file is not None:
            mutate_file(path)
        manifest_path = None
        if manifest is not None:
            payload = dict(manifest)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if payload.get("checksum") == "AUTO":
                payload["checksum"] = digest
            elif payload.get("checksum") == "sha256:AUTO":
                payload["checksum"] = "sha256:" + digest
            if payload.get("file") == "AUTO":
                payload["file"] = path.name
            manifest_path = directory / f"{path.name}.manifest.json"
            manifest_path.write_text(json.dumps(payload), encoding="utf-8")
        masters_dir = None
        if masters is not None:
            masters_dir = directory / "masters"
            masters_dir.mkdir()
            names = {
                "contacts": "master_contacts_index.csv",
                "companies": "company_index_delivered.csv",
            }
            for key, master_name in names.items():
                if key in masters:
                    _write_dicts(masters_dir / master_name, masters[key])
        return check_delivery.check_path(
            path,
            spec=spec if spec is not None else SPEC,
            manifest_path=manifest_path,
            masters_dir=masters_dir,
            strict_order=strict_order,
        )
