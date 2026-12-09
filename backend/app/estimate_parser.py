"""Extract a final euro total and issue date from a repair estimate."""

import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from typing import Optional


TOTAL_LINE = re.compile(
    r"^(?:montant total ttc|total ttc|total à payer|grand total|total due|amount due)"
    r"(?:\s*[:\-]\s*|\s+)(?P<value>.+)$",
    re.IGNORECASE,
)
DATE_LINE = re.compile(
    r"^(?:date du devis|émis le|issued on|issue date|estimate date)"
    r"(?:\s*[:\-]\s*|\s+)(?P<value>.+)$",
    re.IGNORECASE,
)
REPAIR_AREA_LINE = re.compile(
    r"^(?:zone|zone réparée|zone endommagée|repair area|damage area|repair description)"
    r"\s*[:\-]\s*(?P<value>.+)$",
    re.IGNORECASE,
)
EURO_AMOUNT = re.compile(
    r"^(?:€\s*|EUR\s+)?"
    r"(?P<number>(?:\d{1,3}(?: \d{3})+|\d{1,3}(?:,\d{3})+|\d+)(?:[.,]\d{2})?)"
    r"\s*(?:€|EUR)?$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Estimate:
    amount_eur: Optional[Decimal] = None
    estimate_date: Optional[date] = None
    amount_source: Optional[str] = None
    date_source: Optional[str] = None
    issues: tuple[str, ...] = ()
    repair_area: Optional[str] = None
    repair_area_source: Optional[str] = None


def _parse_amount(value: str) -> Decimal:
    value = " ".join(value.split())
    match = EURO_AMOUNT.fullmatch(value)
    if match is None or ("€" not in value and "EUR" not in value.upper()):
        raise ValueError("Expected a euro amount")
    number = match["number"].replace(" ", "")
    if "." in number:
        number = number.replace(",", "")
    elif "," in number and len(number.rsplit(",", 1)[1]) == 2:
        number = number.replace(",", ".")
    else:
        number = number.replace(",", "")
    return Decimal(number)


def _parse_date(value: str) -> date:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date.fromisoformat(value)
    return datetime.strptime(value, "%d/%m/%Y").date()


def parse_estimate(filename: str, content: bytes) -> Estimate:
    """Extract supported fields and keep the source line for each value."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".txt":
        try:
            pages = [content.decode("utf-8-sig")]
        except UnicodeDecodeError:
            return Estimate(issues=("unreadable_estimate",))
    elif suffix == ".pdf":
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError

        try:
            pages = [page.extract_text() or "" for page in PdfReader(BytesIO(content)).pages]
        except (PyPdfError, OSError, ValueError):
            return Estimate(issues=("unreadable_estimate",))
    else:
        raise ValueError("Repair estimate must use .txt or .pdf")

    if not any(page.strip() for page in pages):
        return Estimate(issues=("unreadable_estimate",))

    amounts: dict[Decimal, str] = {}
    dates: dict[date, str] = {}
    repair_areas: dict[str, str] = {}
    issues = []
    for page_number, page in enumerate(pages, start=1):
        for line_number, raw_line in enumerate(page.splitlines(), start=1):
            line = raw_line.strip()
            source = f"{filename}#page={page_number}&line={line_number}: {line}"
            total = TOTAL_LINE.fullmatch(line)
            issued = DATE_LINE.fullmatch(line)
            area = REPAIR_AREA_LINE.fullmatch(line)
            if area and area["value"].strip():
                repair_areas.setdefault(area["value"].strip(), source)
            try:
                if total:
                    amounts.setdefault(_parse_amount(total["value"]), source)
                if issued:
                    dates.setdefault(_parse_date(issued["value"]), source)
            except ValueError:
                issues.append("invalid_estimate_amount" if total else "invalid_estimate_date")

    if len(amounts) != 1:
        issues.append("ambiguous_estimate_amount" if amounts else "missing_estimate_amount")
    if len(dates) != 1:
        issues.append("ambiguous_estimate_date" if dates else "missing_estimate_date")

    amount = next(iter(amounts)) if len(amounts) == 1 else None
    issued_on = next(iter(dates)) if len(dates) == 1 else None
    repair_area = "; ".join(repair_areas) or None
    return Estimate(
        amount_eur=amount,
        estimate_date=issued_on,
        amount_source=amounts.get(amount),
        date_source=dates.get(issued_on),
        issues=tuple(dict.fromkeys(issues)),
        repair_area=repair_area,
        repair_area_source="\n".join(repair_areas.values()) or None,
    )
