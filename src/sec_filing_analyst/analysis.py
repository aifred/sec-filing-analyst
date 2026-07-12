import math
import re
from typing import Any, Dict, List, Optional

from . import sec_client
from .models import (
    AnalysisResponse,
    CompanyInfo,
    FilingSummary,
    FinancialMetrics,
    RatioMetrics,
    ResearchReport,
    RiskFactor,
    RiskSummary,
    SectionSummary,
    Trend,
)


FINANCIAL_CONCEPTS: Dict[str, str] = {
    "revenue": "revenue",
    "cost_of_revenue": "cost_of_revenue",
    "gross_profit": "gross_profit",
    "operating_income": "operating_income",
    "net_income": "net_income",
    "research_and_development": "research_and_development",
    "sga_expense": "sga_expense",
    "operating_expenses": "operating_expenses",
    "income_tax_expense": "income_tax_expense",
    "income_before_tax": "income_before_tax",
    "earnings_per_share_diluted": "earnings_per_share_diluted",
    "earnings_per_share_basic": "earnings_per_share_basic",
    "cash_and_equivalents": "cash_and_equivalents",
    "short_term_investments": "short_term_investments",
    "total_current_assets": "total_current_assets",
    "total_assets": "total_assets",
    "accounts_receivable": "accounts_receivable",
    "inventory": "inventory",
    "property_plant_equipment": "property_plant_equipment",
    "total_current_liabilities": "total_current_liabilities",
    "total_liabilities": "total_liabilities",
    "stockholders_equity": "stockholders_equity",
    "short_term_debt": "short_term_debt",
    "long_term_debt": "long_term_debt",
    "accounts_payable": "accounts_payable",
    "operating_cash_flow": "operating_cash_flow",
    "investing_cash_flow": "investing_cash_flow",
    "financing_cash_flow": "financing_cash_flow",
    "capex": "capex",
    "depreciation_and_amortization": "depreciation_and_amortization",
    "dividends_paid": "dividends_paid",
    "share_repurchases": "share_repurchases",
    "common_shares_outstanding": "common_shares_outstanding",
}


def _to_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        f = float(value)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except (TypeError, ValueError):
        return None


def _safe_get_concept(facts: Any, concept: str, period: str) -> Optional[float]:
    try:
        value = facts.get_concept(concept, period=period)
    except Exception:
        value = None
    return _to_float(value)


def _safe_div(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None or b == 0:
        return None
    return a / b


def _safe_abs(a: Optional[float]) -> Optional[float]:
    return abs(a) if a is not None else None


def _cagr(start: Optional[float], end: Optional[float], years: int) -> Optional[float]:
    if start is None or end is None or start <= 0 or end <= 0 or years <= 0:
        return None
    return (end / start) ** (1 / years) - 1


def _yoy(current: Optional[float], previous: Optional[float]) -> Optional[float]:
    if current is None or previous is None or previous == 0:
        return None
    return (current - previous) / previous


def _format_number(value: Optional[float], unit: str = "") -> str:
    if value is None:
        return "n/a"
    abs_val = abs(value)
    if abs_val >= 1e12:
        scaled = value / 1e12
        return f"{unit}{scaled:,.1f}T"
    if abs_val >= 1e9:
        scaled = value / 1e9
        return f"{unit}{scaled:,.1f}B"
    if abs_val >= 1e6:
        scaled = value / 1e6
        return f"{unit}{scaled:,.1f}M"
    if abs_val >= 1e3:
        scaled = value / 1e3
        return f"{unit}{scaled:,.1f}K"
    return f"{unit}{value:,.0f}"


def _format_ratio(value: Optional[float]) -> str:
    if value is None:
        return "n/a"
    return f"{value * 100:.1f}%"


def _format_multiple(value: Optional[float]) -> str:
    if value is None:
        return "n/a"
    return f"{value:.2f}x"


def _fetch_financial_metrics(facts: Any, periods: List[str]) -> Dict[str, FinancialMetrics]:
    metrics: Dict[str, FinancialMetrics] = {}
    for period in periods:
        raw: Dict[str, Optional[float]] = {}
        for field, concept in FINANCIAL_CONCEPTS.items():
            raw[field] = _safe_get_concept(facts, concept, period)

        # Derived values
        raw["total_debt"] = _to_float(
            (raw.get("short_term_debt") or 0) + (raw.get("long_term_debt") or 0)
        ) or None
        if raw["total_debt"] == 0:
            raw["total_debt"] = None

        dna = raw.get("depreciation_and_amortization")
        op = raw.get("operating_income")
        raw["ebitda"] = None
        if op is not None and dna is not None:
            raw["ebitda"] = op + dna

        op_cf = raw.get("operating_cash_flow")
        capex = raw.get("capex")
        raw["free_cash_flow"] = None
        if op_cf is not None:
            if capex is not None:
                raw["free_cash_flow"] = op_cf - abs(capex)
            else:
                raw["free_cash_flow"] = op_cf

        metrics[period] = FinancialMetrics(**raw)
    return metrics


def _compute_ratios(metrics: Dict[str, FinancialMetrics]) -> List[RatioMetrics]:
    ratios: List[RatioMetrics] = []
    for period, m in metrics.items():
        revenue = m.revenue
        cogs = m.cost_of_revenue
        ebitda = m.ebitda
        oi = m.operating_income
        ni = m.net_income
        tax = m.income_tax_expense
        ibt = m.income_before_tax
        total_assets = m.total_assets
        total_equity = m.stockholders_equity
        total_debt = m.total_debt
        total_current_liabilities = m.total_current_liabilities
        total_current_assets = m.total_current_assets
        cash = m.cash_and_equivalents
        short_inv = m.short_term_investments
        ar = m.accounts_receivable
        inv = m.inventory
        ap = m.accounts_payable
        fcf = m.free_cash_flow
        div = m.dividends_paid
        buybacks = m.share_repurchases
        shares = m.common_shares_outstanding

        total_invested_capital = None
        if total_assets is not None and total_current_liabilities is not None:
            total_invested_capital = total_assets - total_current_liabilities

        ratios.append(
            RatioMetrics(
                period=period,
                gross_margin=_safe_div(m.gross_profit, revenue),
                operating_margin=_safe_div(oi, revenue),
                net_margin=_safe_div(ni, revenue),
                ebitda_margin=_safe_div(ebitda, revenue),
                rd_to_revenue=_safe_div(m.research_and_development, revenue),
                sga_to_revenue=_safe_div(m.sga_expense, revenue),
                tax_rate=_safe_div(tax, ibt),
                roa=_safe_div(ni, total_assets),
                roe=_safe_div(ni, total_equity),
                roic=_safe_div(oi, total_invested_capital),
                asset_turnover=_safe_div(revenue, total_assets),
                current_ratio=_safe_div(total_current_assets, total_current_liabilities),
                quick_ratio=_safe_div(
                    (cash or 0) + (short_inv or 0) + (ar or 0),
                    total_current_liabilities,
                )
                if total_current_liabilities
                else None,
                cash_ratio=_safe_div(cash, total_current_liabilities),
                debt_to_equity=_safe_div(total_debt, total_equity),
                debt_to_assets=_safe_div(total_debt, total_assets),
                net_debt=_to_float(
                    (total_debt or 0) - (cash or 0) - (short_inv or 0)
                ),
                net_debt_to_ebitda=_safe_div(
                    (total_debt or 0) - (cash or 0) - (short_inv or 0), ebitda
                ),
                interest_coverage=None,  # interest expense not available as a standard concept
                inventory_turnover=_safe_div(cogs, inv),
                receivables_turnover=_safe_div(revenue, ar),
                payables_turnover=_safe_div(cogs, ap),
                cash_conversion_cycle=None,
                fcf_margin=_safe_div(fcf, revenue),
                fcf_conversion=_safe_div(fcf, ni),
                dividend_payout=_safe_div(div, ni),
                buyback_payout=_safe_div(buybacks, ni),
                total_cash_return=_safe_div(
                    (div or 0) + (buybacks or 0), ni
                ),
                book_value_per_share=_safe_div(total_equity, shares),
            )
        )

    # Cash conversion cycle depends on the three turnover ratios, which were
    # computed independently. Calculate after the initial pass.
    if ratios:
        r = ratios[0]
        if r.inventory_turnover and r.receivables_turnover and r.payables_turnover:
            r.cash_conversion_cycle = (
                365 / r.inventory_turnover
                + 365 / r.receivables_turnover
                - 365 / r.payables_turnover
            )

    return ratios


def _compute_trends(
    metrics: Dict[str, FinancialMetrics], periods: List[str]
) -> List[Trend]:
    trends: List[Trend] = []
    if len(periods) < 2:
        return trends

    ordered = periods[::-1]
    pairs = [
        ("revenue", "Revenue"),
        ("gross_profit", "Gross Profit"),
        ("operating_income", "Operating Income"),
        ("net_income", "Net Income"),
        ("free_cash_flow", "Free Cash Flow"),
        ("earnings_per_share_diluted", "EPS (Diluted)"),
    ]

    for field, label in pairs:
        start = getattr(metrics.get(ordered[0]), field, None)
        end = getattr(metrics.get(ordered[-1]), field, None)
        yoy = _yoy(
            getattr(metrics.get(ordered[-1]), field, None),
            getattr(metrics.get(ordered[-2]), field, None),
        )
        years = len(ordered) - 1
        cagr = _cagr(start, end, years)
        trends.append(
            Trend(
                metric=label,
                start_period=ordered[0],
                end_period=ordered[-1],
                start_value=start,
                end_value=end,
                cagr=cagr,
                yoy=yoy,
                latest_change=yoy,
            )
        )

    # Gross margin change
    first = metrics.get(ordered[0])
    last = metrics.get(ordered[-1])
    if first and last:
        first_gm = _safe_div(first.gross_profit, first.revenue)
        last_gm = _safe_div(last.gross_profit, last.revenue)
        change = (last_gm - first_gm) if first_gm is not None else None
        trends.append(
            Trend(
                metric="Gross Margin",
                start_period=ordered[0],
                end_period=ordered[-1],
                start_value=first_gm,
                end_value=last_gm,
                cagr=None,
                yoy=change,
                latest_change=None,
            )
        )

    return trends


def _clean_section_text(text: str, max_length: int = 6000) -> str:
    # Remove page headers and collapse whitespace
    lines = []
    page_header = re.compile(r"\w+\s+\|\s+\d{4}\s+Form\s+10\-K\s+\|\s+\d+")
    for line in text.split("\n"):
        line = line.strip()
        if not line or page_header.match(line):
            continue
        lines.append(line)
    joined = "\n".join(lines)
    if len(joined) > max_length:
        return joined[:max_length].rstrip() + "\n[...]"
    return joined


_ITEM_TITLES = {
    "1": "Business",
    "1A": "Risk Factors",
    "1B": "Unresolved Staff Comments",
    "1C": "Cybersecurity",
    "7": "Management's Discussion and Analysis",
    "7A": "Market Risk Disclosures",
    "8": "Financial Statements",
}


def _extract_sections(filing: Any) -> List[SectionSummary]:
    items = sec_client.extract_item_sections(filing)
    sections = []
    for item in ["1", "1A", "7", "7A", "8"]:
        text = items.get(item)
        if not text:
            continue
        title = _ITEM_TITLES.get(item, f"Item {item}")
        # Word count of cleaned text
        cleaned = _clean_section_text(text, max_length=12000)
        word_count = len(cleaned.split())
        sections.append(
            SectionSummary(item=item, title=title, text=cleaned, word_count=word_count)
        )
    return sections


def _extract_risks(item1a_text: str) -> RiskSummary:
    # Remove item header and page headers. Use a larger cap so all risk categories are scanned.
    cleaned = _clean_section_text(item1a_text, max_length=100000)
    lines = cleaned.split("\n")
    # First non-empty line is the item header; remove it
    if lines and lines[0].lower().startswith("item 1a"):
        lines = lines[1:]

    # Identify top-level category headings and associated text
    category_pattern = re.compile(r"^[A-Z][A-Za-z0-9\s&\-/]{4,80}$")
    top_risks: List[RiskFactor] = []
    current_title = ""
    current_parts: List[str] = []

    for line in lines:
        if category_pattern.match(line) and not line.lower().startswith("item"):
            if current_title and current_parts:
                body = " ".join(current_parts)[:800]
                top_risks.append(
                    RiskFactor(title=current_title, text=body)
                )
            current_title = line
            current_parts = []
        elif current_title:
            current_parts.append(line)

    if current_title and current_parts:
        body = " ".join(current_parts)[:800]
        top_risks.append(RiskFactor(title=current_title, text=body))

    # Risk theme keyword scan
    themes = {
        "competition": 0,
        "supply chain": 0,
        "regulation": 0,
        "cybersecurity": 0,
        "litigation": 0,
        "tariff": 0,
        "geopolitical": 0,
        "macroeconomic": 0,
        "reputation": 0,
        "intellectual property": 0,
    }
    lower = cleaned.lower()
    for keyword in themes:
        themes[keyword] = len(re.findall(re.escape(keyword), lower))

    return RiskSummary(
        total=len(top_risks),
        themes=themes,
        top_risks=top_risks[:8],
    )


def _generate_report(
    company: Dict[str, Any],
    filing: Dict[str, Any],
    metrics: Dict[str, FinancialMetrics],
    ratios: List[RatioMetrics],
    trends: List[Trend],
    risks: RiskSummary,
) -> ResearchReport:
    periods = sorted(metrics.keys(), reverse=True)
    latest_period = periods[0]
    prior_period = periods[1] if len(periods) > 1 else None
    m = metrics[latest_period]
    r = ratios[0]
    prev = metrics[prior_period] if prior_period else None

    rev_change = _yoy(m.revenue, prev.revenue if prev else None)
    eps_change = _yoy(
        m.earnings_per_share_diluted,
        prev.earnings_per_share_diluted if prev else None,
    )

    rev_cagr = next(
        (t.cagr for t in trends if t.metric == "Revenue"), None
    )
    eps_cagr = next(
        (t.cagr for t in trends if t.metric == "EPS (Diluted)"), None
    )
    fcf_cagr = next(
        (t.cagr for t in trends if t.metric == "Free Cash Flow"), None
    )

    # Executive summary
    executive = (
        f"{company['name']} ({company['ticker']}) is a {company.get('industry') or 'U.S. public'} company. "
        f"The fiscal year ended {filing['report_date']} is summarized in the {filing['form']} filed on {filing['filing_date']}. "
        f"Revenue was {_format_number(m.revenue, '$')} in {latest_period}, "
        f"{'up' if (rev_change or 0) >= 0 else 'down'} {_format_ratio(rev_change)} year-over-year. "
        f"Net income was {_format_number(m.net_income, '$')} with a {_format_ratio(r.net_margin)} net margin, "
        f"while free cash flow was {_format_number(m.free_cash_flow, '$')}. "
        f"ROE was {_format_ratio(r.roe)} and ROA was {_format_ratio(r.roa)}. "
        f"The balance sheet carries {_format_number(m.total_debt, '$')} of total debt and {_format_number(r.net_debt, '$')} of net debt."
    )

    income = (
        f"Revenue: {_format_number(m.revenue, '$')} ({_format_ratio(rev_change)} YoY). "
        f"Gross margin: {_format_ratio(r.gross_margin)}; operating margin: {_format_ratio(r.operating_margin)}; net margin: {_format_ratio(r.net_margin)}. "
        f"R&D was {_format_number(m.research_and_development, '$')} ({_format_ratio(r.rd_to_revenue)} of revenue) and SG&A was {_format_number(m.sga_expense, '$')} ({_format_ratio(r.sga_to_revenue)} of revenue). "
        f"EPS (diluted) was {_format_number(m.earnings_per_share_diluted, '$')}{f' ({_format_ratio(eps_change)} YoY)' if eps_change else ''}. "
        f"The effective tax rate was {_format_ratio(r.tax_rate)}."
    )

    balance = (
        f"Total assets: {_format_number(m.total_assets, '$')}. Stockholders' equity: {_format_number(m.stockholders_equity, '$')}. "
        f"Current ratio: {_format_multiple(r.current_ratio)}; quick ratio: {_format_multiple(r.quick_ratio)}. "
        f"Debt-to-equity: {_format_multiple(r.debt_to_equity)}; debt-to-assets: {_format_multiple(r.debt_to_assets)}. "
        f"Net debt: {_format_number(r.net_debt, '$')}. "
        f"Book value per share: {_format_number(r.book_value_per_share, '$')}."
    )

    cashflow = (
        f"Operating cash flow: {_format_number(m.operating_cash_flow, '$')}; capex: {_format_number(m.capex, '$')}; "
        f"free cash flow: {_format_number(m.free_cash_flow, '$')} ({_format_ratio(r.fcf_margin)} margin, {_format_ratio(r.fcf_conversion)} conversion). "
        f"Capital returned to shareholders: {_format_number(m.dividends_paid, '$')} of dividends and {_format_number(m.share_repurchases, '$')} of buybacks, "
        f"totaling {_format_ratio(r.total_cash_return)} of net income."
    )

    # Risk assessment
    top_themes = sorted(
        ((k, v) for k, v in risks.themes.items() if v > 0),
        key=lambda x: x[1],
        reverse=True,
    )[:5]
    theme_str = ", ".join(f"{k} ({v})" for k, v in top_themes) if top_themes else "no dominant themes"
    risk_assessment = (
        f"The filing identifies {risks.total} major risk categories. "
        f"Most prominent themes: {theme_str}. "
        f"Key categories include {', '.join(r.title for r in risks.top_risks[:3])}"
    )

    # Investment thesis
    strengths = []
    concerns = []
    if r.gross_margin and r.gross_margin > 0.35:
        strengths.append("strong gross margin")
    if r.fcf_margin and r.fcf_margin > 0.15:
        strengths.append("robust free cash flow generation")
    if r.roe and r.roe > 0.20:
        strengths.append("high returns on equity")
    if r.net_debt and r.net_debt > 0:
        concerns.append("net debt position")
    elif r.net_debt is not None and r.net_debt <= 0:
        strengths.append("net cash position")
    if r.debt_to_equity and r.debt_to_equity > 2.0:
        concerns.append("elevated leverage")
    if (rev_change or 0) < 0:
        concerns.append("recent revenue decline")
    if (rev_change or 0) > 0.05:
        strengths.append("revenue growth")

    thesis = (
        f"Strengths: {', '.join(strengths) if strengths else 'none highlighted'}; "
        f"Concerns: {', '.join(concerns) if concerns else 'none highlighted'}. "
        f"Over a {len(periods)}-year period, revenue grew at {_format_ratio(rev_cagr)} CAGR and EPS at {_format_ratio(eps_cagr)} CAGR. "
        f"Free cash flow grew at {_format_ratio(fcf_cagr)} CAGR. "
        f"Overall, the company demonstrates {'solid' if strengths and not concerns else 'mixed'} fundamental quality."
    )

    return ResearchReport(
        executive_summary=executive,
        income_statement_summary=income,
        balance_sheet_summary=balance,
        cash_flow_summary=cashflow,
        risk_assessment=risk_assessment,
        investment_thesis=thesis,
    )


def analyze(
    ticker: str,
    accession_number: Optional[str] = None,
    periods_count: int = 5,
) -> AnalysisResponse:
    company = sec_client.get_company_info(ticker)
    filing_obj = sec_client.get_filing(ticker, accession_number)
    filing = sec_client.get_filing_summary(filing_obj)
    facts = sec_client.get_facts(ticker)
    periods = sec_client.get_financial_periods(filing_obj, facts, periods_count)
    if not periods:
        raise sec_client.SECError("No annual periods available for analysis")

    metrics = _fetch_financial_metrics(facts, periods)
    ratios = _compute_ratios(metrics)
    trends = _compute_trends(metrics, periods)
    sections = _extract_sections(filing_obj)
    risks = RiskSummary(total=0, themes={}, top_risks=[])
    for sec in sections:
        if sec.item == "1A":
            risks = _extract_risks(sec.text)
            break

    report = _generate_report(company, filing, metrics, ratios, trends, risks)

    return AnalysisResponse(
        company=CompanyInfo(**company),
        filing=FilingSummary(**filing),
        periods=periods,
        financial_metrics=metrics,
        ratios=ratios,
        trends=trends,
        sections=sections,
        risks=risks,
        report=report,
    )
