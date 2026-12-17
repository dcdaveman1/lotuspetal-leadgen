#!/usr/bin/env python3
"""Check a LotusPetal delivery v3 CSV against qa/spec.json.

Stdlib only. Exit 0 when there are no errors (warnings are allowed). Exit 1
when any check fails. Person and phone values are not printed; issues name
the row, lead_id, column, and rule.

Examples:
  python3 qa/check_delivery.py path/to/2026-12-17_usaspending_list01.csv
  python3 qa/check_delivery.py path/to/file.csv --spec qa/spec.json --json
  python3 qa/check_delivery.py path/to/file.csv --manifest path/to/file.csv.manifest.json
  python3 qa/check_delivery.py path/to/file.csv --masters-dir /secure/masters
  python3 qa/check_delivery.py path/to/file.csv --strict-order
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterable


@dataclass
class Issue:
    severity: str
    rule: str
    message: str
    row: int | None = None
    line: int | None = None
    lead_id: str | None = None
    column: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Report:
    path: str
    spec_id: str
    row_count: int = 0
    strict_order: bool = False
    issues: list[Issue] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for item in self.issues if item.severity == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for item in self.issues if item.severity == "warning")

    @property
    def ok(self) -> bool:
        return self.error_count == 0

    def add(self, issue: Issue) -> None:
        self.issues.append(issue)

    def to_dict(self) -> dict[str, Any]:
        return {
            "result": "pass" if self.ok else "fail",
            "file": self.path,
            "spec_id": self.spec_id,
            "row_count": self.row_count,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "strict_order": self.strict_order,
            "issues": [item.to_dict() for item in self.issues],
        }


def default_spec_path() -> Path:
    return Path(__file__).resolve().parent / "spec.json"


def load_spec(path: str | Path) -> dict[str, Any]:
    spec_path = Path(path)
    try:
        data = json.loads(spec_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read spec {spec_path}: {exc}") from exc
    if not isinstance(data, dict) or "columns" not in data:
        raise ValueError(f"spec {spec_path} has no columns array")
    names = [column["name"] for column in data["columns"]]
    if len(names) != len(set(names)):
        raise ValueError(f"spec {spec_path} repeats a column name")
    return data


def active_columns(spec: dict[str, Any]) -> list[dict[str, Any]]:
    return [column for column in spec["columns"] if column.get("included", True)]


def column_names(spec: dict[str, Any]) -> list[str]:
    return [column["name"] for column in active_columns(spec)]


def _compile(spec: dict[str, Any], key: str) -> re.Pattern[str]:
    return re.compile(spec["patterns"][key])


def industry_tier_from_naics(code: str, spec: dict[str, Any]) -> str:
    """Map a NAICS code to Tier 1, Tier 2, Tier 3, or Unknown."""
    digits = (code or "").strip()
    if not digits:
        return "Unknown"
    scoring = spec["scoring"]
    for prefix in sorted(scoring["tier3_prefixes"], key=len, reverse=True):
        if digits.startswith(prefix):
            return "Tier 3"
    for prefix in sorted(scoring["tier1_prefixes"], key=len, reverse=True):
        if digits.startswith(prefix):
            return "Tier 1"
    return "Tier 2"


def size_band_from_count(count: int, spec: dict[str, Any]) -> str | None:
    for band in spec["scoring"]["size_bands_by_headcount"]:
        low = band["min"]
        high = band["max"]
        if count >= low and (high is None or count <= high):
            return band["band"]
    return None


def tier_for_score(score: int, spec: dict[str, Any]) -> str | None:
    for band in spec["scoring"]["tiers"]:
        if band["min"] <= score <= band["max"]:
            return band["tier"]
    return None


def _is_filler(column: str, value: str, spec: dict[str, Any]) -> bool:
    exceptions = spec.get("filler_exceptions", {}).get(column, [])
    if value in exceptions:
        return False
    folded = value.casefold()
    return any(word.casefold() == folded for word in spec.get("filler_words", []))


def _parse_date(value: str) -> datetime | None:
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return None


def _parse_filename(name: str, spec: dict[str, Any]) -> re.Match[str] | None:
    match = re.fullmatch(spec["file"]["filename_regex"], name)
    if not match:
        return None
    if _parse_date(match.group("date")) is None:
        return None
    return match


def list_id_from_filename(name: str, spec: dict[str, Any]) -> str | None:
    match = _parse_filename(name, spec)
    if not match:
        return None
    return spec["file"]["list_id_template"].format(
        date=match.group("date"),
        source=match.group("source"),
        list_name=match.group("list_name"),
    )


def _filename_parts(name: str, spec: dict[str, Any]) -> dict[str, str] | None:
    match = _parse_filename(name, spec)
    if not match:
        return None
    return {
        "date": match.group("date"),
        "source": match.group("source"),
        "list_name": match.group("list_name"),
        "accounts": "1" if "_accounts" in name else "",
        "list_id": list_id_from_filename(name, spec) or "",
    }


def _lead_kind(lead_id: str, list_id: str) -> str:
    if list_id and re.fullmatch(re.escape(list_id) + r"-A\d{4}", lead_id):
        return "account"
    return "lead"


def _norm_phone(value: str) -> str | None:
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10:
        return "+1" + digits
    return None


def _norm_name(value: str, suffixes: Iterable[str]) -> str:
    text = (value or "").casefold().replace("&", " and ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    skip = {item.casefold() for item in suffixes}
    parts = [part for part in text.split() if part and part not in skip]
    return " ".join(parts)


def _domain_matches(email_domain: str, company_domain: str) -> bool:
    email_domain = email_domain.lower().rstrip(".")
    company_domain = company_domain.lower().rstrip(".")
    return email_domain == company_domain or email_domain.endswith("." + company_domain)


def _free_mail(domain: str, spec: dict[str, Any]) -> bool:
    labels = domain.lower().rstrip(".").split(".")
    if len(labels) < 2:
        return False
    roots = {item.casefold() for item in spec.get("free_mail_roots", [])}
    return labels[-2].casefold() in roots


def _first_present(row: dict[str, str], names: Iterable[str]) -> str:
    lowered = {key.casefold(): value for key, value in row.items()}
    for name in names:
        value = lowered.get(name.casefold(), "")
        if value.strip():
            return value.strip()
    return ""


def _row_is_skipped(row: dict[str, str], spec: dict[str, Any]) -> bool:
    masters = spec["masters"]
    status = _first_present(row, masters["status_columns"]).casefold()
    if status in {item.casefold() for item in masters["skip_status_values"]}:
        return True
    delivered = _first_present(row, masters["delivered_columns"]).casefold()
    return delivered in {item.casefold() for item in masters["false_delivered_values"]}


class Checker:
    def __init__(self, spec: dict[str, Any], strict_order: bool = False) -> None:
        self.spec = spec
        self.strict_order = strict_order or bool(spec["open_items"].get("enforce_column_order"))
        self.columns = {column["name"]: column for column in spec["columns"]}
        self.active = active_columns(spec)
        self.active_names = [column["name"] for column in self.active]
        self.excluded = {
            column["name"]
            for column in spec["columns"]
            if not column.get("included", True)
        }
        self.pii = set(spec.get("pii_columns", []))
        self.patterns = {key: re.compile(value) for key, value in spec["patterns"].items()}
        scoring = spec["scoring"]
        self.proposal_re = re.compile(scoring["proposal_owner_title_regex"])
        self.owns_re = re.compile(scoring["owns_proposals_title_regex"])
        self.exec_re = re.compile(scoring["executive_title_regex"])

    def check_path(
        self,
        csv_path: str | Path,
        manifest_path: str | Path | None = None,
        masters_dir: str | Path | None = None,
    ) -> Report:
        path = Path(csv_path)
        report = Report(
            path=path.name,
            spec_id=str(self.spec.get("spec_id", "")),
            strict_order=self.strict_order,
        )
        if not path.is_file():
            report.add(Issue("error", "file_missing", f"CSV not found: {path.name}"))
            return report

        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeError:
            report.add(Issue("error", "utf8_decode", "File is not valid UTF-8."))
            return report
        if text.startswith("\ufeff"):
            report.add(Issue(
                "warning",
                "utf8_bom",
                "UTF-8 BOM was removed before reading. Export CSV as UTF-8 without a BOM.",
            ))
            text = text.lstrip("\ufeff")

        parts = _filename_parts(path.name, self.spec)
        if parts is None:
            report.add(Issue(
                "error",
                "filename",
                "Filename must be YYYY-MM-DD_<usaspending|portal>_<list-name>(_vN)?.csv "
                "with a real date and a lowercase list name.",
            ))
            list_id = ""
            source = ""
            accounts_file = False
        else:
            list_id = parts["list_id"]
            source = parts["source"]
            accounts_file = bool(parts["accounts"])

        reader = csv.reader(io.StringIO(text))
        try:
            header = next(reader)
        except StopIteration:
            report.add(Issue("error", "no_header", "CSV has no header row."))
            return report
        header = [cell.strip() for cell in header]
        self._check_header(report, header)

        rows: list[dict[str, Any]] = []
        seen_header = Counter(header)
        if any(count > 1 for count in seen_header.values()):
            # Still parse so later checks can run, but duplicate names collide.
            pass

        for record_index, cells in enumerate(reader, start=2):
            if not cells or all(not cell.strip() for cell in cells):
                report.add(Issue(
                    "warning",
                    "blank_row",
                    "Blank row was skipped.",
                    line=record_index,
                ))
                continue
            if len(cells) != len(header):
                report.add(Issue(
                    "error",
                    "row_width",
                    f"Row has {len(cells)} cells and the header has {len(header)}.",
                    line=record_index,
                    row=len(rows) + 1,
                ))
            padded = list(cells) + [""] * max(0, len(header) - len(cells))
            raw_row = dict(zip(header, padded))
            lead_id = raw_row.get("lead_id", "").strip()
            parsed = self._check_row(
                report,
                raw_row,
                data_row=len(rows) + 1,
                line=record_index,
                list_id=list_id,
                source=source,
                accounts_file=accounts_file,
            )
            parsed["lead_id"] = lead_id
            parsed["line"] = record_index
            parsed["data_row"] = len(rows) + 1
            rows.append(parsed)

        report.row_count = len(rows)
        if report.row_count == 0:
            report.add(Issue("error", "no_data_rows", "CSV has no data rows."))
        self._check_file_level(report, rows)
        limit = self.spec["open_items"].get("row_count_warning_above", 400)
        if report.row_count > limit:
            report.add(Issue(
                "warning",
                "row_count_convention",
                f"{report.row_count} data rows is over the {limit}-row convention. "
                "This is a warning, not a cap.",
            ))
        if manifest_path:
            self._check_manifest(report, Path(manifest_path), raw, path.name)
        if masters_dir:
            self._check_masters(report, rows, Path(masters_dir))
        return report

    def _check_header(self, report: Report, header: list[str]) -> None:
        counts = Counter(header)
        for name, count in counts.items():
            if name and count > 1:
                report.add(Issue(
                    "error",
                    "duplicate_header",
                    f"Header {name} appears {count} times.",
                    column=name,
                ))
        dropped = set(self.spec["file"]["dropped_columns"])
        not_added = set(self.spec["file"]["not_added_columns"])
        seen = set()
        for name in header:
            if not name:
                report.add(Issue("error", "blank_header", "Header has an empty column name."))
                continue
            seen.add(name)
            if name in dropped:
                report.add(Issue(
                    "error",
                    "dropped_column",
                    f"{name} was dropped in v3 and must not be on the file.",
                    column=name,
                ))
            elif name in not_added:
                report.add(Issue(
                    "error",
                    "not_added_column",
                    f"{name} is not a v3 column.",
                    column=name,
                ))
            elif name in self.excluded:
                report.add(Issue(
                    "error",
                    "column_excluded",
                    f"{name} is configured out of this spec (included is false).",
                    column=name,
                ))
            elif name not in self.columns:
                report.add(Issue(
                    "error",
                    "unknown_column",
                    f"{name} is not in the delivery v3 spec.",
                    column=name,
                ))
        for name in self.active_names:
            if name not in seen:
                report.add(Issue(
                    "error",
                    "missing_column",
                    f"Required header {name} is missing.",
                    column=name,
                ))
        if self.strict_order and header != self.active_names and set(header) == set(self.active_names):
            mismatch = next(
                (index for index, (got, want) in enumerate(zip(header, self.active_names)) if got != want),
                None,
            )
            if mismatch is None and len(header) != len(self.active_names):
                mismatch = min(len(header), len(self.active_names))
            got = header[mismatch] if mismatch is not None and mismatch < len(header) else ""
            want = self.active_names[mismatch] if mismatch is not None and mismatch < len(self.active_names) else ""
            report.add(Issue(
                "error",
                "column_order",
                f"Column order differs at position {mismatch + 1 if mismatch is not None else '?'}: "
                f"found {got or '(end)'}, expected {want or '(end)'}. "
                "Order is enforced because --strict-order was set or enforce_column_order is true.",
            ))

    def _check_row(
        self,
        report: Report,
        raw_row: dict[str, str],
        data_row: int,
        line: int,
        list_id: str,
        source: str,
        accounts_file: bool,
    ) -> dict[str, Any]:
        cleaned: dict[str, str] = {}
        bad: set[str] = set()
        lead_id = raw_row.get("lead_id", "").strip()
        kind = _lead_kind(lead_id, list_id) if list_id else "lead"

        def add(severity: str, rule: str, message: str, column: str | None = None) -> None:
            report.add(Issue(
                severity,
                rule,
                message,
                row=data_row,
                line=line,
                lead_id=lead_id or None,
                column=column,
            ))

        for column in self.active:
            name = column["name"]
            if name not in raw_row:
                cleaned[name] = ""
                bad.add(name)
                continue
            original = raw_row[name]
            if original.strip() == "":
                value = ""
            elif original != original.strip():
                add("error", "whitespace", "Value has leading or trailing whitespace.", name)
                value = original.strip()
                bad.add(name)
            else:
                value = original
            if value and _is_filler(name, value, self.spec):
                add(
                    "error",
                    "filler",
                    "Filler word is not allowed here. Leave the cell empty, "
                    "unless this column's spec lists that exact spelling as a real value.",
                    name,
                )
                bad.add(name)
                cleaned[name] = value
                continue
            cleaned[name] = value
            if not self._format_ok(column, value, add):
                bad.add(name)

        self._required(cleaned, bad, kind, add)
        if list_id and "lead_source_list" not in bad:
            if cleaned.get("lead_source_list") != list_id:
                add(
                    "error",
                    "lead_source_list",
                    "lead_source_list must be the filename list id without .csv, _accounts, or _vN.",
                    "lead_source_list",
                )
                bad.add("lead_source_list")
        if list_id and "lead_id" not in bad and cleaned.get("lead_id"):
            pattern = "^" + re.escape(list_id) + r"-(?:A)?\d{4}$"
            if not re.fullmatch(pattern, cleaned["lead_id"]):
                add(
                    "error",
                    "lead_id",
                    "lead_id must be <list id>-NNNN or <list id>-ANNNN using this file's list id.",
                    "lead_id",
                )
                bad.add("lead_id")
        if source and cleaned.get("source_type") and "source_type" not in bad:
            if cleaned["source_type"] != source:
                add(
                    "error",
                    "source_type_filename",
                    "source_type must match the source in the filename.",
                    "source_type",
                )
        if accounts_file and kind == "lead" and cleaned.get("lead_id"):
            add(
                "warning",
                "person_id_in_accounts_file",
                "Accounts file lead_id values use the A row number.",
                "lead_id",
            )
        if not accounts_file and kind == "account":
            add(
                "warning",
                "accounts_id_in_main_file",
                "An A lead_id belongs on the accounts companion file.",
                "lead_id",
            )

        self._cross_checks(cleaned, bad, kind, add)
        phones = self._phones(cleaned, bad, add)
        return {
            "values": cleaned,
            "bad": bad,
            "kind": kind,
            "phones": phones,
            "email": cleaned.get("email", "").lower() if cleaned.get("email") else "",
        }

    def _format_ok(self, column: dict[str, Any], value: str, add) -> bool:
        name = column["name"]
        fmt = column["format"]
        if value == "":
            return True
        if fmt in {"text", "lead_id", "lead_source_list", "company_id"}:
            return True
        if fmt == "empty":
            add("error", "icp_result_empty", "icp_result must be empty on an icp-v2 row.", name)
            return False
        if fmt == "enum":
            allowed = self.spec["enums"][column["enum"]]
            if value not in allowed:
                shown = "" if name in self.pii else f" Found {value!r}."
                add("error", "enum", f"Value is not one of the allowed {name} labels.{shown}", name)
                return False
            return True
        if fmt == "phone":
            if not self.patterns["phone_e164"].fullmatch(value):
                add("error", "phone_e164", "Phone must be +1 followed by 10 digits, with no spaces or punctuation.", name)
                return False
            return True
        if fmt == "email":
            ok = True
            if value != value.lower():
                add("error", "email_lowercase", "Email must be lowercase.", name)
                ok = False
            if not self.patterns["email"].fullmatch(value.lower()):
                add("error", "email_format", "Email is not a lowercase address.", name)
                ok = False
            return ok
        if fmt == "date":
            if self.patterns["date"].fullmatch(value) and _parse_date(value):
                return True
            add("error", "date", "Date must be a real YYYY-MM-DD day.", name)
            return False
        if fmt == "state":
            if value in self.spec["states"]:
                return True
            add("error", "state", "State must be a two-letter USPS code.", name)
            return False
        if fmt == "integer":
            if self.patterns["integer"].fullmatch(value):
                return True
            add("error", "integer", "Value must be a plain integer with no leading zeros, $, or commas.", name)
            return False
        if fmt == "employee_count":
            if self.patterns["employee_count"].fullmatch(value):
                return True
            add("error", "integer", "employee_count must be a positive integer.", name)
            return False
        if fmt == "decimal":
            if self.patterns["decimal"].fullmatch(value):
                return True
            add("error", "decimal", "Value must be a plain number with up to 2 decimal places.", name)
            return False
        if fmt == "revenue_figure":
            if self.patterns["revenue_figure_usd"].fullmatch(value):
                return True
            add(
                "error",
                "revenue_figure",
                "revenue_figure_usd must be a plain number with up to 2 decimal places, without $ or commas.",
                name,
            )
            return False
        if fmt == "confidence":
            if self.patterns["icp_data_confidence"].fullmatch(value):
                return True
            add("error", "confidence_digit", "icp_data_confidence must be a single digit 0 through 4.", name)
            return False
        if fmt == "naics":
            if self.patterns["naics"].fullmatch(value):
                return True
            add("error", "naics", "naics_code must be 2 to 6 digits, as delivered, with no padding.", name)
            return False
        if fmt == "uei":
            if self.patterns["uei"].fullmatch(value):
                return True
            add("error", "uei", "uei must be 12 letters or digits.", name)
            return False
        if fmt == "domain":
            ok = True
            if not self.patterns["domain"].fullmatch(value):
                add("error", "domain", "company_domain must be a lowercase domain such as example.com.", name)
                ok = False
            elif _free_mail(value, self.spec):
                add("error", "free_mail_domain", "company_domain must not be a free-mail domain.", name)
                ok = False
            return ok
        if fmt == "linkedin_url":
            if self.patterns["linkedin_url"].fullmatch(value):
                return True
            add("error", "url", "linkedin_url must be an https LinkedIn URL.", name)
            return False
        if fmt == "time_zone":
            if self.patterns["time_zone"].fullmatch(value):
                return True
            add("error", "timezone", "time_zone must be an IANA name such as America/New_York.", name)
            return False
        if fmt == "score":
            if self.patterns["icp_score"].fullmatch(value):
                return True
            add("error", "icp_score", "icp_score must be an integer from 0 to 100.", name)
            return False
        if fmt == "model_version":
            expected = self.spec["scoring"]["model_version"]
            if value == expected:
                return True
            add("error", "model_version", f"icp_model_version must be {expected}.", name)
            return False
        if fmt == "cohort":
            if self.patterns["lead_cohort"].fullmatch(value):
                return True
            add(
                "error",
                "cohort",
                "lead_cohort must be core, unknown, fill, or exp- followed by lowercase letters, digits, and hyphens.",
                name,
            )
            return False
        if fmt == "phones":
            return self._phone_list_ok(value, add, name)
        if fmt == "phone_types":
            return True
        add("error", "spec_invalid", f"Checker has no format {fmt} for {name}.", name)
        return False

    def _phone_list_ok(self, value: str, add, column: str) -> bool:
        ok = True
        parts = [part.strip() for part in value.split(",")]
        if any(part == "" for part in parts):
            add("error", "additional_phone", "additional_phones has an empty entry.", column)
            return False
        for part in parts:
            if not self.patterns["phone_e164"].fullmatch(part):
                add(
                    "error",
                    "additional_phone",
                    "Each additional phone must be +1 followed by 10 digits.",
                    column,
                )
                ok = False
        return ok

    def _required(self, cleaned: dict[str, str], bad: set[str], kind: str, add) -> None:
        for column in self.active:
            name = column["name"]
            if name in bad and name not in cleaned:
                continue
            scope = column.get("required_on", "never")
            needed = scope == "always" or (scope == "lead" and kind == "lead")
            if needed and cleaned.get(name, "") == "" and name not in bad:
                add("error", "required", f"{name} is required on this row.", name)
                bad.add(name)

    def _cross_checks(self, cleaned: dict[str, str], bad: set[str], kind: str, add) -> None:
        def ok(name: str) -> bool:
            return name not in bad

        source_type = cleaned.get("source_type", "")
        company_id = cleaned.get("company_id", "")
        if ok("company_id") and company_id and ok("source_type"):
            if source_type == "usaspending":
                if not self.patterns["uei"].fullmatch(company_id):
                    add(
                        "error",
                        "usaspending_company_id",
                        "On a USAspending row, company_id is the 12-character UEI.",
                        "company_id",
                    )
                uei = cleaned.get("uei", "")
                if ok("uei") and uei and uei != company_id:
                    add(
                        "error",
                        "company_id_uei_mismatch",
                        "company_id and uei must be the same UEI on a USAspending row.",
                        "company_id",
                    )
                if ok("uei") and not uei:
                    add(
                        "warning",
                        "usaspending_uei_missing",
                        "USAspending row has an empty uei. company_id should still be that UEI.",
                        "uei",
                    )
            elif source_type == "portal":
                if not self.patterns["portal_company_id"].fullmatch(company_id):
                    add(
                        "error",
                        "portal_company_id",
                        "On a portal row, company_id is the name in capitals, a pipe, and the state.",
                        "company_id",
                    )
                else:
                    name_part, _, state = company_id.rpartition("|")
                    if name_part != name_part.upper() or state not in self.spec["states"]:
                        add(
                            "error",
                            "portal_company_id",
                            "Portal company_id must be an uppercase name, a pipe, and a USPS state.",
                            "company_id",
                        )

        title = cleaned.get("job_title", "") if ok("job_title") else ""
        if ok("job_title_source") and cleaned.get("job_title_source") and not title:
            add("error", "job_title_source_without_title", "job_title_source is set and job_title is empty.", "job_title_source")
        for extra in ("seniority", "department"):
            if ok(extra) and cleaned.get(extra) and not title:
                add("error", f"{extra}_without_title", f"{extra} is set and job_title is empty.", extra)
        if ok("email_type") and cleaned.get("email_type") and not cleaned.get("email"):
            add("error", "email_type_without_email", "email_type is set and email is empty.", "email_type")
        if ok("time_zone") and cleaned.get("time_zone") and ok("contact_state") and not cleaned.get("contact_state"):
            add(
                "warning",
                "timezone_without_contact_state",
                "time_zone is set and contact_state is empty.",
                "time_zone",
            )

        self._check_owns_and_role(cleaned, bad, add)
        self._check_score(cleaned, bad, kind, add)
        self._check_email_gate(cleaned, bad, add)
        self._check_cohort(cleaned, bad, add)

    def _size_class(self, cleaned: dict[str, str], bad: set[str]) -> str:
        if "employee_count" not in bad and cleaned.get("employee_count"):
            count = int(cleaned["employee_count"])
            return "small" if count <= 50 else "large"
        band = cleaned.get("icp_size_band", "")
        if band in self.spec["scoring"]["owner_exec_size_bands"]:
            return "small"
        if band in self.spec["scoring"]["executive_size_bands"]:
            return "large"
        return "unknown"

    def _expected_role(self, title: str, size_class: str) -> str:
        if not title:
            return "Unknown"
        if self.proposal_re.search(title):
            return "Proposal owner"
        if self.exec_re.search(title):
            if size_class == "small":
                return "Owner/exec"
            if size_class == "large":
                return "Executive"
            return "OPEN"
        return "Other"

    def _check_owns_and_role(self, cleaned: dict[str, str], bad: set[str], add) -> None:
        title = cleaned.get("job_title", "") if "job_title" not in bad else ""
        owns = cleaned.get("owns_proposals", "") if "owns_proposals" not in bad else None
        if owns is not None:
            if not title and owns:
                add("error", "owns_proposals", "owns_proposals must be empty when there is no title.", "owns_proposals")
            elif title:
                expect = "yes" if self.owns_re.search(title) else "no"
                if owns != expect:
                    add(
                        "error",
                        "owns_proposals",
                        f"owns_proposals must be {expect} for this title. "
                        "yes is proposal, capture, bid, and contracts. RFP and grants stay no.",
                        "owns_proposals",
                    )

    def _open_exec_case(self, cleaned: dict[str, str], bad: set[str]) -> bool:
        if "icp_size_band" in bad or cleaned.get("icp_size_band") != "Unknown":
            return False
        role = cleaned.get("icp_contact_role", "")
        if role in {"Owner/exec", "Executive"}:
            return True
        title = cleaned.get("job_title", "") if "job_title" not in bad else ""
        return bool(title) and not self.proposal_re.search(title) and bool(self.exec_re.search(title))

    def _check_score(self, cleaned: dict[str, str], bad: set[str], kind: str, add) -> None:
        scoring = self.spec["scoring"]
        if kind != "lead":
            filled = [
                name for name in (
                    "icp_score", "icp_tier", "icp_industry_tier", "icp_size_band",
                    "icp_contact_role", "icp_rfp_exposure", "icp_data_confidence",
                )
                if cleaned.get(name)
            ]
            if not filled:
                return

        components = ("icp_industry_tier", "icp_size_band", "icp_contact_role", "icp_rfp_exposure")
        components_ready = all(name not in bad and cleaned.get(name) for name in components)

        if "naics_code" not in bad and "icp_industry_tier" not in bad and cleaned.get("icp_industry_tier"):
            expected_tier = industry_tier_from_naics(cleaned.get("naics_code", ""), self.spec)
            if cleaned["icp_industry_tier"] != expected_tier:
                add(
                    "error",
                    "industry_tier_naics",
                    f"icp_industry_tier does not match naics_code. Expected {expected_tier}.",
                    "icp_industry_tier",
                )
        if (
            "employee_count" not in bad
            and cleaned.get("employee_count")
            and "icp_size_band" not in bad
            and cleaned.get("icp_size_band")
        ):
            expected_band = size_band_from_count(int(cleaned["employee_count"]), self.spec)
            if expected_band and cleaned["icp_size_band"] != expected_band:
                add(
                    "error",
                    "size_band_headcount",
                    f"icp_size_band does not match employee_count. Expected {expected_band}.",
                    "icp_size_band",
                )

        title = cleaned.get("job_title", "") if "job_title" not in bad else ""
        size_class = self._size_class(cleaned, bad)
        if "icp_contact_role" not in bad and cleaned.get("icp_contact_role") and "job_title" not in bad:
            expected_role = self._expected_role(title, size_class)
            actual_role = cleaned["icp_contact_role"]
            if expected_role == "OPEN":
                pass
            elif actual_role != expected_role:
                add(
                    "error",
                    "role_title_mismatch",
                    f"icp_contact_role does not match the title and size. Expected {expected_role}.",
                    "icp_contact_role",
                )
        if "icp_contact_role" not in bad and "icp_size_band" not in bad:
            role = cleaned.get("icp_contact_role", "")
            band = cleaned.get("icp_size_band", "")
            if role == "Owner/exec" and band and band not in scoring["owner_exec_size_bands"] + ["Unknown"]:
                add(
                    "error",
                    "role_size_mismatch",
                    "Owner/exec is the row for 50 employees or fewer.",
                    "icp_contact_role",
                )
            if role == "Executive" and band and band not in scoring["executive_size_bands"] + ["Unknown"]:
                add(
                    "error",
                    "role_size_mismatch",
                    "Executive is the row for 51 or more employees.",
                    "icp_contact_role",
                )

        self._check_rfp_signals(cleaned, bad, add)

        if not components_ready:
            self._check_tier_against_written_score(cleaned, bad, add)
            return

        industry = cleaned["icp_industry_tier"]
        size = cleaned["icp_size_band"]
        role = cleaned["icp_contact_role"]
        rfp = cleaned["icp_rfp_exposure"]
        industry_points = scoring["industry_points"].get(industry)
        size_points = scoring["size_points"].get(size)
        rfp_points = scoring["rfp_points"].get(rfp)
        contact_points = scoring["contact_points"].get(role)
        if None in (industry_points, size_points, rfp_points, contact_points):
            self._check_tier_against_written_score(cleaned, bad, add)
            return

        open_case = self._open_exec_case(cleaned, bad)
        if open_case:
            owner_points = scoring["contact_points"]["Owner/exec"]
            exec_points = scoring["contact_points"]["Executive"]
            base = industry_points + size_points + rfp_points
            add(
                "warning",
                "open_exec_unknown_headcount",
                "Open case: an executive with unknown headcount has no approved contact points. "
                f"The published rows are {owner_points} at 50 or fewer and {exec_points} at 51 or more, "
                f"which would total {base + owner_points} or {base + exec_points}. "
                "The score total on this row was not failed. Ask Dave before using either number.",
                "icp_contact_role",
            )
        elif "icp_score" not in bad and cleaned.get("icp_score"):
            total = industry_points + size_points + contact_points + rfp_points
            written = int(cleaned["icp_score"])
            if written != total:
                add(
                    "error",
                    "score_total",
                    f"icp_score {written} does not equal industry {industry_points} + "
                    f"size {size_points} + contact {contact_points} + rfp {rfp_points} = {total}.",
                    "icp_score",
                )

        confidence = 0
        if industry in scoring["industry_counts_toward_confidence"]:
            confidence += 1
        if size in scoring["size_counts_toward_confidence"]:
            confidence += 1
        if role in scoring["contact_counts_toward_confidence"]:
            confidence += 1
        if rfp in scoring["rfp_counts_toward_confidence"]:
            confidence += 1
        if "icp_data_confidence" not in bad and cleaned.get("icp_data_confidence"):
            written_confidence = int(cleaned["icp_data_confidence"])
            if written_confidence != confidence:
                add(
                    "error",
                    "confidence_mismatch",
                    f"icp_data_confidence {written_confidence} does not equal {confidence} known checks.",
                    "icp_data_confidence",
                )
        self._check_tier_against_written_score(cleaned, bad, add)

    def _check_tier_against_written_score(self, cleaned: dict[str, str], bad: set[str], add) -> None:
        if "icp_score" in bad or "icp_tier" in bad:
            return
        if not cleaned.get("icp_score") or not cleaned.get("icp_tier"):
            return
        expected = tier_for_score(int(cleaned["icp_score"]), self.spec)
        if expected and cleaned["icp_tier"] != expected:
            add(
                "error",
                "tier_mismatch",
                f"icp_tier {cleaned['icp_tier']} does not match icp_score {cleaned['icp_score']} "
                f"(A is 75-100, B is 60-74, C is under 60). Expected {expected}.",
                "icp_tier",
            )

    def _check_rfp_signals(self, cleaned: dict[str, str], bad: set[str], add) -> None:
        if "icp_rfp_exposure" in bad or not cleaned.get("icp_rfp_exposure"):
            return
        rules = self.spec["scoring"]["rfp_found_when"]
        found = False
        govcon = cleaned.get("govcon_status", "") if "govcon_status" not in bad else ""
        intensity = cleaned.get("proposal_intensity", "") if "proposal_intensity" not in bad else ""
        awards_raw = cleaned.get("contract_awards_12mo", "") if "contract_awards_12mo" not in bad else ""
        if govcon in rules["govcon_status"] or intensity in rules["proposal_intensity"]:
            found = True
        awards = int(awards_raw) if awards_raw else None
        if awards is not None and awards > rules["contract_awards_12mo_gt"]:
            found = True
        exposure = cleaned["icp_rfp_exposure"]
        if found and exposure != "Found":
            add(
                "error",
                "rfp_exposure_mismatch",
                "A GovCon Confirmed/Possible signal, proposal intensity Medium/High, "
                "or a federal award in the last 12 months means icp_rfp_exposure is Found.",
                "icp_rfp_exposure",
            )
        explicit_negative = (
            govcon == "Not Confirmed"
            and intensity == "Low"
            and awards is not None
            and awards == 0
        )
        if explicit_negative and exposure == "Found":
            add(
                "error",
                "rfp_exposure_mismatch",
                "GovCon, proposal intensity, and 12-month awards are all negative, "
                "so icp_rfp_exposure is Not found.",
                "icp_rfp_exposure",
            )

    def _check_email_gate(self, cleaned: dict[str, str], bad: set[str], add) -> None:
        if "email" in bad:
            return
        email = cleaned.get("email", "")
        if not email:
            return
        if "email_status" in bad:
            return
        status = cleaned.get("email_status", "")
        gate = self.spec["sequence_email"]
        if status not in gate["allowed_status"]:
            add(
                "error",
                "sequence_email_gate",
                "A lead with an email needs email_status verified or catch_all. "
                "Phone-only rows leave email empty.",
                "email_status",
            )
            return
        if status != "catch_all":
            return
        enriched = cleaned.get("enriched_at", "") if "enriched_at" not in bad else ""
        policy = gate["catchall_allowed_on_or_after"]
        if enriched and enriched < policy:
            add(
                "error",
                "catch_all_before_policy",
                f"Catch-all email is allowed on or after {policy}.",
                "email_status",
            )
        domain = cleaned.get("company_domain", "") if "company_domain" not in bad else ""
        if not gate.get("catchall_domain_must_match_company_domain"):
            return
        if not domain:
            add(
                "warning",
                "catch_all_domain_unchecked",
                "Catch-all email has no company_domain to check.",
                "email",
            )
            return
        email_domain = email.lower().split("@", 1)[1]
        if not _domain_matches(email_domain, domain):
            add(
                "error",
                "catch_all_domain",
                "Catch-all email domain must match company_domain. Verified email is accepted on any domain.",
                "email",
            )

    def _check_cohort(self, cleaned: dict[str, str], bad: set[str], add) -> None:
        if "lead_cohort" in bad or not cleaned.get("lead_cohort"):
            return
        cohort = cleaned["lead_cohort"]
        guidance = self.spec.get("cohort_guidance", {})
        if cohort == "core":
            tier = cleaned.get("icp_tier", "") if "icp_tier" not in bad else ""
            confidence = cleaned.get("icp_data_confidence", "") if "icp_data_confidence" not in bad else ""
            reasons = []
            if tier and tier not in guidance.get("core_requires_tiers", []):
                reasons.append(f"tier {tier}")
            if confidence and int(confidence) < guidance.get("core_confidence_min", 2):
                reasons.append(f"confidence {confidence}")
            if reasons:
                add(
                    "warning",
                    "cohort_core",
                    "core is for tier A or B with confidence 2-4. This row has " + " and ".join(reasons) + ".",
                    "lead_cohort",
                )
        elif cohort == "unknown":
            confidence = cleaned.get("icp_data_confidence", "") if "icp_data_confidence" not in bad else ""
            if confidence and int(confidence) > guidance.get("unknown_confidence_max", 1):
                add(
                    "warning",
                    "cohort_unknown",
                    "unknown is the confidence 0-1 cohort. This row has higher confidence.",
                    "lead_cohort",
                )

    def _phones(self, cleaned: dict[str, str], bad: set[str], add) -> list[str]:
        phones: list[str] = []
        direct = cleaned.get("phone_direct", "") if "phone_direct" not in bad else ""
        company = cleaned.get("company_phone", "") if "company_phone" not in bad else ""
        if direct and company and direct == company:
            add(
                "error",
                "company_phone_equals_direct",
                "company_phone is the switchboard and must differ from phone_direct.",
                "company_phone",
            )
        if direct:
            phones.append(direct)
        extra_raw = cleaned.get("additional_phones", "") if "additional_phones" not in bad else ""
        extras = [part.strip() for part in extra_raw.split(",") if part.strip()] if extra_raw else []
        kept: list[str] = []
        for extra in extras:
            if direct and extra == direct:
                add(
                    "warning",
                    "additional_phone_repeats_direct",
                    "An additional phone repeats phone_direct and is ignored.",
                    "additional_phones",
                )
                continue
            if not self.patterns["phone_e164"].fullmatch(extra):
                continue
            kept.append(extra)
        if len(kept) != len(set(kept)):
            add("error", "duplicate_phone", "additional_phones repeats a number on this row.", "additional_phones")
        phones.extend(kept)
        types_raw = cleaned.get("additional_phone_types", "") if "additional_phone_types" not in bad else ""
        types = [part.strip() for part in types_raw.split(",") if part.strip()] if types_raw else []
        allowed = set(self.spec["enums"]["phone_type"])
        if any(part not in allowed for part in types):
            add(
                "error",
                "additional_phone_type",
                "additional_phone_types must use the phone_type labels, comma-separated.",
                "additional_phone_types",
            )
        elif extras and len(types) > len(extras):
            add(
                "error",
                "additional_phone_type_count",
                "additional_phone_types has more entries than additional_phones.",
                "additional_phone_types",
            )
        elif extras and len(types) < len(extras):
            add(
                "warning",
                "additional_phone_type_count",
                "additional_phone_types has fewer entries than additional_phones. Untyped numbers are allowed.",
                "additional_phone_types",
            )
        if types and not extras:
            add(
                "error",
                "additional_phone_type",
                "additional_phone_types is set and additional_phones is empty.",
                "additional_phone_types",
            )
        return phones

    def _check_file_level(self, report: Report, rows: list[dict[str, Any]]) -> None:
        lead_ids: dict[str, int] = {}
        emails: dict[str, int] = {}
        phones: dict[str, int] = {}
        companies: Counter[str] = Counter()
        versions: dict[str, int] = {}
        for row in rows:
            data_row = row["data_row"]
            line = row["line"]
            lead_id = row["lead_id"]
            values = row["values"]
            if lead_id:
                if lead_id in lead_ids:
                    report.add(Issue(
                        "error",
                        "duplicate_lead_id",
                        f"lead_id repeats row {lead_ids[lead_id]}.",
                        row=data_row,
                        line=line,
                        lead_id=lead_id,
                        column="lead_id",
                    ))
                else:
                    lead_ids[lead_id] = data_row
            email = row["email"]
            if email:
                if email in emails:
                    report.add(Issue(
                        "error",
                        "duplicate_email",
                        f"email repeats row {emails[email]}.",
                        row=data_row,
                        line=line,
                        lead_id=lead_id or None,
                        column="email",
                    ))
                else:
                    emails[email] = data_row
            for phone in row["phones"]:
                if phone in phones:
                    report.add(Issue(
                        "error",
                        "duplicate_phone",
                        f"phone repeats row {phones[phone]}.",
                        row=data_row,
                        line=line,
                        lead_id=lead_id or None,
                        column="phone_direct",
                    ))
                else:
                    phones[phone] = data_row
            company_id = values.get("company_id", "")
            if company_id and row["kind"] == "lead":
                companies[company_id] += 1
            version = values.get("schema_version", "")
            if version:
                versions.setdefault(version, data_row)
        if len(versions) > 1:
            report.add(Issue(
                "error",
                "schema_version_mismatch",
                "schema_version must be identical on every row.",
                column="schema_version",
            ))
        expected = self.spec["open_items"]["schema_version"].get("expected")
        if expected:
            for version in versions:
                if version != expected:
                    report.add(Issue(
                        "error",
                        "schema_version_expected",
                        "schema_version does not match the value Dave set in the spec.",
                        column="schema_version",
                    ))
                    break
        cap = self.spec["file"].get("max_contacts_per_company", 3)
        for company_id, count in companies.items():
            if count > cap:
                report.add(Issue(
                    "warning",
                    "contacts_per_company",
                    f"company_id {company_id} has {count} contacts. The target is {cap}.",
                    column="company_id",
                ))

    def _check_manifest(self, report: Report, path: Path, raw: bytes, csv_name: str) -> None:
        if not path.is_file():
            report.add(Issue("error", "manifest_missing", f"Manifest not found: {path.name}"))
            return
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            report.add(Issue("error", "manifest_json", "Manifest is not UTF-8 JSON."))
            return
        if not isinstance(payload, dict):
            report.add(Issue("error", "manifest_json", "Manifest must be a JSON object."))
            return
        for key in self.spec["manifest"]["required_fields"]:
            if key not in payload or payload[key] in ("", None):
                report.add(Issue(
                    "error",
                    "manifest_field",
                    f"Manifest is missing {key}.",
                    column=key,
                ))
        row_count = payload.get("row_count")
        if isinstance(row_count, bool) or not isinstance(row_count, int) or row_count != report.row_count:
            report.add(Issue(
                "error",
                "manifest_row_count",
                f"Manifest row_count does not equal {report.row_count} data rows.",
                column="row_count",
            ))
        digest = hashlib.sha256(raw).hexdigest()
        checksum = str(payload.get("checksum", "")).strip().lower()
        if checksum.startswith("sha256:"):
            checksum = checksum.split(":", 1)[1]
        if checksum != digest:
            report.add(Issue(
                "error",
                "manifest_checksum",
                "Manifest checksum is not the SHA-256 of the CSV bytes.",
                column="checksum",
            ))
        if "checker_result" in payload:
            allowed = self.spec["manifest"]["checker_result_values"]
            result = payload.get("checker_result")
            if result not in allowed:
                report.add(Issue(
                    "error",
                    "manifest_checker_result",
                    "checker_result must be pass, fail, pending, or empty.",
                    column="checker_result",
                ))
            elif result in ("", None):
                report.add(Issue(
                    "warning",
                    "manifest_checker_result",
                    "checker_result is empty. Fill it after this run if the manifest is kept.",
                    column="checker_result",
                ))
        else:
            report.add(Issue(
                "warning",
                "manifest_checker_result",
                "Manifest has no checker_result. The loader does not read it; write it after this run.",
                column="checker_result",
            ))
        file_field = payload.get("file")
        if file_field and file_field != csv_name:
            report.add(Issue(
                "error",
                "manifest_field",
                "Manifest file name does not match the CSV file name.",
                column="file",
            ))

    def _check_masters(self, report: Report, rows: list[dict[str, Any]], directory: Path) -> None:
        masters = self.spec["masters"]
        contacts_path = directory / masters["contacts_file"]
        companies_path = directory / masters["companies_file"]
        if not contacts_path.is_file():
            report.add(Issue(
                "error",
                "masters_missing",
                f"Missing {masters['contacts_file']} in the masters directory.",
            ))
            contact_rows: list[dict[str, str]] = []
        else:
            contact_rows = _read_master_csv(contacts_path, report)
        if not companies_path.is_file():
            report.add(Issue(
                "error",
                "masters_missing",
                f"Missing {masters['companies_file']} in the masters directory.",
            ))
            company_rows: list[dict[str, str]] = []
        else:
            company_rows = _read_master_csv(companies_path, report)

        emails: set[str] = set()
        phones: set[str] = set()
        for master in contact_rows:
            if _row_is_skipped(master, self.spec):
                continue
            email = _first_present(master, masters["contact_email_columns"]).lower()
            if email:
                emails.add(email)
            phone = _norm_phone(_first_present(master, masters["contact_phone_columns"]))
            if phone:
                phones.add(phone)

        companies = []
        for master in company_rows:
            if _row_is_skipped(master, self.spec):
                continue
            companies.append(master)

        for row in rows:
            if row["kind"] != "lead":
                continue
            values = row["values"]
            lead_id = row["lead_id"] or None
            email = row["email"]
            if email and email in emails:
                report.add(Issue(
                    "error",
                    "repeat_email",
                    "Email matches a delivered contact in master_contacts_index.csv.",
                    row=row["data_row"],
                    line=row["line"],
                    lead_id=lead_id,
                    column="email",
                ))
            for phone in row["phones"]:
                if phone in phones:
                    report.add(Issue(
                        "error",
                        "repeat_phone",
                        "Phone matches a delivered contact in master_contacts_index.csv.",
                        row=row["data_row"],
                        line=row["line"],
                        lead_id=lead_id,
                        column="phone_direct",
                    ))
                    break
            self._match_company(report, row, companies)

    def _match_company(self, report: Report, row: dict[str, Any], companies: list[dict[str, str]]) -> None:
        hard = None
        soft = None
        for master in companies:
            kind = self._company_match(row, master)
            if kind is None:
                continue
            if kind[0] == "error":
                hard = kind
                break
            if soft is None:
                soft = kind
        chosen = hard or soft
        if chosen:
            self._repeat_company(report, row, chosen[1], chosen[2], severity=chosen[0])

    def _company_match(self, row: dict[str, Any], master: dict[str, str]) -> tuple[str, str, str] | None:
        """Return (severity, rule, message) for one master company, or None."""
        masters = self.spec["masters"]
        values = row["values"]
        suffixes = masters["name_suffixes"]
        delivery_uei = re.sub(r"[^A-Za-z0-9]", "", values.get("uei") or values.get("company_id") or "").upper()
        if values.get("source_type") != "usaspending":
            delivery_uei = re.sub(r"[^A-Za-z0-9]", "", values.get("uei") or "").upper()
        master_uei = re.sub(
            r"[^A-Za-z0-9]",
            "",
            _first_present(master, masters["company_uei_columns"]),
        ).upper()
        if delivery_uei and master_uei:
            if delivery_uei == master_uei:
                return ("error", "repeat_company_uei", "UEI matches a delivered company.")
            return None
        delivery_cage = ""
        master_cage = re.sub(
            r"[^A-Za-z0-9]",
            "",
            _first_present(master, masters["company_cage_columns"]),
        ).upper()
        if delivery_cage and master_cage and delivery_cage == master_cage:
            return ("error", "repeat_company_cage", "CAGE matches a delivered company.")
        delivery_name = _norm_name(values.get("company_name", ""), suffixes)
        master_name = _norm_name(_first_present(master, masters["company_name_columns"]), suffixes)
        delivery_state = values.get("company_state", "").strip().upper()
        master_state = _first_present(master, masters["company_state_columns"]).upper()
        if delivery_name and master_name and delivery_name == master_name:
            if delivery_state and master_state:
                if delivery_state == master_state:
                    return (
                        "error",
                        "repeat_company_name_state",
                        "Company name and state match a delivered company.",
                    )
                return None
            return (
                "warning",
                "repeat_company_unsure",
                "Company name matches a delivered company and one state is empty. "
                "Kept, because the match is not certain.",
            )
        if not delivery_name or not master_name:
            return None
        ratio = SequenceMatcher(None, delivery_name, master_name).ratio()
        if ratio < masters["name_similarity_min"]:
            return None
        facts = 0
        delivery_domain = values.get("company_domain", "").strip().lower()
        master_domain = _first_present(master, masters["company_domain_columns"]).lower()
        delivery_phone = _norm_phone(values.get("company_phone", ""))
        master_phone = _norm_phone(_first_present(master, masters["company_phone_columns"]))
        if delivery_domain and master_domain and delivery_domain == master_domain:
            facts += 1
        if delivery_phone and master_phone and delivery_phone == master_phone:
            facts += 1
        if facts >= masters["similar_name_error_min_facts"]:
            return (
                "error",
                "repeat_company_similar",
                "Similar company name plus two agreeing facts match a delivered company.",
            )
        if facts == 1:
            return (
                "warning",
                "repeat_company_unsure",
                "Similar company name plus one agreeing fact. Kept, because one fact is not a match.",
            )
        return None

    def _repeat_company(
        self,
        report: Report,
        row: dict[str, Any],
        rule: str,
        message: str,
        severity: str = "error",
    ) -> None:
        report.add(Issue(
            severity,
            rule,
            message,
            row=row["data_row"],
            line=row["line"],
            lead_id=row["lead_id"] or None,
            column="company_id",
        ))


def _read_master_csv(path: Path, report: Report) -> list[dict[str, str]]:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        report.add(Issue("error", "masters_read", f"Cannot read {path.name} as UTF-8."))
        return []
    try:
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            return []
        return [dict(row) for row in reader]
    except csv.Error:
        report.add(Issue("error", "masters_read", f"Cannot parse {path.name} as CSV."))
        return []


def render_text(report: Report) -> str:
    lines = [f"{'PASS' if report.ok else 'FAIL'} {report.path}"]
    for issue in report.issues:
        where = [issue.severity.upper(), f"rule={issue.rule}"]
        if issue.line is not None:
            where.append(f"line={issue.line}")
        if issue.row is not None:
            where.append(f"row={issue.row}")
        if issue.lead_id:
            where.append(f"lead_id={issue.lead_id}")
        if issue.column:
            where.append(f"column={issue.column}")
        lines.append("  " + " ".join(where))
        lines.append(f"    {issue.message}")
    lines.append(
        f"{report.error_count} error(s), {report.warning_count} warning(s), {report.row_count} data row(s)"
    )
    return "\n".join(lines)


def check_path(
    csv_path: str | Path,
    spec_path: str | Path | None = None,
    manifest_path: str | Path | None = None,
    masters_dir: str | Path | None = None,
    strict_order: bool = False,
    spec: dict[str, Any] | None = None,
) -> Report:
    loaded = spec if spec is not None else load_spec(spec_path or default_spec_path())
    checker = Checker(loaded, strict_order=strict_order)
    return checker.check_path(csv_path, manifest_path=manifest_path, masters_dir=masters_dir)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check a delivery v3 CSV against qa/spec.json. Warnings do not fail the run.",
    )
    parser.add_argument("csv_path", help="Delivery CSV to check")
    parser.add_argument("--spec", default=str(default_spec_path()), help="Path to spec.json")
    parser.add_argument("--manifest", default=None, help="Optional <file>.manifest.json to validate")
    parser.add_argument(
        "--masters-dir",
        default=None,
        help="Optional directory with master_contacts_index.csv and company_index_delivered.csv",
    )
    parser.add_argument("--json", action="store_true", help="Print a machine-readable report")
    parser.add_argument(
        "--strict-order",
        action="store_true",
        help="Enforce the proposed column order for this run",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        report = check_path(
            args.csv_path,
            spec_path=args.spec,
            manifest_path=args.manifest,
            masters_dir=args.masters_dir,
            strict_order=args.strict_order,
        )
    except ValueError as exc:
        print(f"ERROR rule=spec_invalid\n  {exc}", file=sys.stderr)
        return 1
    if args.json:
        json.dump(report.to_dict(), sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        print(render_text(report))
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
