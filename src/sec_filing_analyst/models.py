from datetime import date
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class FilingSummary(BaseModel):
    accession_number: str
    filing_date: date
    report_date: date
    form: str
    primary_document: str
    fiscal_year: int
    filing_url: str


class CompanyInfo(BaseModel):
    ticker: str
    name: str
    cik: int
    cik_str: str
    industry: Optional[str] = None
    sic: Optional[str] = None
    fiscal_year_end: Optional[str] = None
    tickers: List[str] = Field(default_factory=list)


class PeriodValue(BaseModel):
    period: str
    value: Optional[float] = None


class TimeSeries(BaseModel):
    concept: str
    values: List[PeriodValue]


class FinancialMetrics(BaseModel):
    revenue: Optional[float] = None
    cost_of_revenue: Optional[float] = None
    gross_profit: Optional[float] = None
    operating_income: Optional[float] = None
    net_income: Optional[float] = None
    ebitda: Optional[float] = None
    research_and_development: Optional[float] = None
    sga_expense: Optional[float] = None
    operating_expenses: Optional[float] = None
    income_tax_expense: Optional[float] = None
    income_before_tax: Optional[float] = None
    earnings_per_share_diluted: Optional[float] = None
    earnings_per_share_basic: Optional[float] = None

    cash_and_equivalents: Optional[float] = None
    short_term_investments: Optional[float] = None
    total_current_assets: Optional[float] = None
    total_assets: Optional[float] = None
    accounts_receivable: Optional[float] = None
    inventory: Optional[float] = None
    property_plant_equipment: Optional[float] = None

    total_current_liabilities: Optional[float] = None
    total_liabilities: Optional[float] = None
    stockholders_equity: Optional[float] = None
    short_term_debt: Optional[float] = None
    long_term_debt: Optional[float] = None
    total_debt: Optional[float] = None
    accounts_payable: Optional[float] = None

    operating_cash_flow: Optional[float] = None
    investing_cash_flow: Optional[float] = None
    financing_cash_flow: Optional[float] = None
    capex: Optional[float] = None
    free_cash_flow: Optional[float] = None
    depreciation_and_amortization: Optional[float] = None
    dividends_paid: Optional[float] = None
    share_repurchases: Optional[float] = None
    common_shares_outstanding: Optional[float] = None


class RatioMetrics(BaseModel):
    period: str
    gross_margin: Optional[float] = None
    operating_margin: Optional[float] = None
    net_margin: Optional[float] = None
    ebitda_margin: Optional[float] = None
    rd_to_revenue: Optional[float] = None
    sga_to_revenue: Optional[float] = None
    tax_rate: Optional[float] = None

    roa: Optional[float] = None
    roe: Optional[float] = None
    roic: Optional[float] = None
    asset_turnover: Optional[float] = None

    current_ratio: Optional[float] = None
    quick_ratio: Optional[float] = None
    cash_ratio: Optional[float] = None
    debt_to_equity: Optional[float] = None
    debt_to_assets: Optional[float] = None
    net_debt: Optional[float] = None
    net_debt_to_ebitda: Optional[float] = None
    interest_coverage: Optional[float] = None

    inventory_turnover: Optional[float] = None
    receivables_turnover: Optional[float] = None
    payables_turnover: Optional[float] = None
    cash_conversion_cycle: Optional[float] = None

    fcf_margin: Optional[float] = None
    fcf_conversion: Optional[float] = None
    dividend_payout: Optional[float] = None
    buyback_payout: Optional[float] = None
    total_cash_return: Optional[float] = None

    book_value_per_share: Optional[float] = None


class Trend(BaseModel):
    metric: str
    start_period: str
    end_period: str
    start_value: Optional[float] = None
    end_value: Optional[float] = None
    cagr: Optional[float] = None
    yoy: Optional[float] = None
    latest_change: Optional[float] = None


class SectionSummary(BaseModel):
    item: str
    title: str
    text: str
    word_count: int


class RiskFactor(BaseModel):
    title: str
    text: str


class RiskSummary(BaseModel):
    total: int
    themes: Dict[str, int]
    top_risks: List[RiskFactor]


class ResearchReport(BaseModel):
    executive_summary: str
    income_statement_summary: str
    balance_sheet_summary: str
    cash_flow_summary: str
    risk_assessment: str
    investment_thesis: str


class AnalysisResponse(BaseModel):
    company: CompanyInfo
    filing: FilingSummary
    periods: List[str]
    financial_metrics: Dict[str, FinancialMetrics]
    ratios: List[RatioMetrics]
    trends: List[Trend]
    sections: List[SectionSummary]
    risks: RiskSummary
    report: ResearchReport
