import re
from datetime import datetime, date
from typing import Any, Dict, List, Optional

from edgar import Company, set_identity

from . import config

set_identity(config.EDGAR_IDENTITY)


class CompanyNotFoundError(Exception):
    pass


class FilingNotFoundError(Exception):
    pass


class SECError(Exception):
    pass


def get_company(ticker: str) -> Company:
    """Return an edgar Company object for a ticker or CIK."""
    try:
        company = Company(ticker.upper())
    except Exception as exc:
        raise CompanyNotFoundError(f"Company not found for ticker '{ticker}'") from exc
    if getattr(company, "not_found", False):
        raise CompanyNotFoundError(f"Company not found for ticker '{ticker}'")
    return company


def get_company_info(ticker: str) -> Dict[str, Any]:
    company = get_company(ticker)
    return {
        "ticker": ticker.upper(),
        "name": company.name,
        "cik": company.cik,
        "cik_str": str(company.cik).zfill(10),
        "industry": getattr(company, "industry", None) or None,
        "sic": str(getattr(company, "sic", None)) if getattr(company, "sic", None) else None,
        "fiscal_year_end": getattr(company, "fiscal_year_end", None),
        "tickers": list(getattr(company, "tickers", []) or []),
    }


def _filing_url(cik: int, accession_number: str, primary_document: str) -> str:
    accn_no_dash = accession_number.replace("-", "")
    return (
        f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn_no_dash}/{primary_document}"
    )


def get_annual_filings(ticker: str) -> List[Dict[str, Any]]:
    """Return the 10-K filing history for a ticker."""
    company = get_company(ticker)
    filings = company.get_filings(form="10-K")
    if getattr(filings, "empty", False):
        return []

    data = filings.to_dict()
    out = []
    for row in data:
        try:
            report_date = datetime.fromisoformat(row["reportDate"]).date()
        except Exception:
            report_date = None
        filing_date = row.get("filing_date")
        if isinstance(filing_date, datetime):
            filing_date = filing_date.date()
        fiscal_year = report_date.year if report_date else None
        out.append(
            {
                "accession_number": row["accession_number"],
                "filing_date": filing_date,
                "report_date": report_date,
                "form": row["form"],
                "primary_document": row["primaryDocument"],
                "fiscal_year": fiscal_year,
                "filing_url": _filing_url(
                    company.cik, row["accession_number"], row["primaryDocument"]
                ),
            }
        )
    return out


def get_filing(ticker: str, accession_number: Optional[str] = None) -> Any:
    """Return a specific 10-K filing object."""
    company = get_company(ticker)
    filings = company.get_filings(form="10-K")
    if getattr(filings, "empty", False):
        raise FilingNotFoundError(f"No 10-K filings found for {ticker}")

    if accession_number:
        try:
            filing = filings.get(accession_number)
        except Exception as exc:
            raise FilingNotFoundError(
                f"Filing {accession_number} not found for {ticker}"
            ) from exc
    else:
        filing = filings.latest()

    if filing is None:
        raise FilingNotFoundError(f"Could not retrieve a 10-K filing for {ticker}")
    return filing


def get_facts(ticker: str) -> Any:
    """Return standardized XBRL facts for a ticker."""
    company = get_company(ticker)
    return company.get_facts()


def get_annual_periods(facts: Any) -> List[str]:
    """Return available annual periods, most recent first."""
    try:
        df = facts.available_periods().to_dataframe()
    except Exception as exc:
        raise SECError("Could not read available periods from SEC data") from exc
    annual = df[df["fiscal_period"] == "FY"]
    periods = annual["period"].tolist()
    # Period strings like "2025-FY"; sorting descending is chronological descending.
    try:
        periods = sorted(periods, reverse=True)
    except Exception:
        pass
    return periods


def get_financial_periods(
    filing: Any, facts: Any, max_periods: int = config.DEFAULT_PERIODS
) -> List[str]:
    """Select annual periods matching the target filing year."""
    all_periods = get_annual_periods(facts)
    if not all_periods:
        return []

    report_date = _to_date(getattr(filing, "report_date", None))
    target_year = getattr(report_date, "year", None)
    target_period = f"{target_year}-FY" if target_year else None

    if target_period and target_period in all_periods:
        idx = all_periods.index(target_period)
    else:
        idx = 0

    return all_periods[idx : idx + max_periods]


def extract_item_sections(filing: Any) -> Dict[str, str]:
    """Extract 10-K item sections from a filing object."""
    try:
        sections = filing.sections()
    except Exception as exc:
        raise SECError("Could not parse filing sections") from exc

    item_pattern = re.compile(r"^\s*Item\s+(\d+[A-Z]?)\s*\.\s*(.+)$", re.IGNORECASE)
    items: Dict[str, str] = {}
    current_item: Optional[str] = None
    current_text: List[str] = []

    for sec in sections:
        first = ""
        for line in sec.split("\n"):
            if line.strip():
                first = line.strip()
                break
        match = item_pattern.match(first)
        if match:
            if current_item:
                items[current_item] = "\n".join(current_text)
            current_item = match.group(1).upper()
            current_text = [sec]
        elif current_item:
            current_text.append(sec)

    if current_item:
        items[current_item] = "\n".join(current_text)

    return items


def _to_date(value: Any) -> Optional[date]:
    if isinstance(value, date):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value).date()
        except Exception:
            return None
    return None


def get_filing_summary(filing: Any) -> Dict[str, Any]:
    """Convert a filing object to a summary dictionary."""
    cik = filing.cik
    filing_date = _to_date(filing.filing_date)
    report_date = _to_date(filing.report_date)
    return {
        "accession_number": filing.accession_number,
        "filing_date": filing_date,
        "report_date": report_date,
        "form": filing.form,
        "primary_document": filing.primary_document,
        "fiscal_year": report_date.year if report_date else None,
        "filing_url": _filing_url(cik, filing.accession_number, filing.primary_document),
    }
