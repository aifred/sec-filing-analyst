import { useState, useEffect, useMemo } from 'react'

const API = typeof window !== 'undefined' ? `${window.location.origin}/api` : '/api'

function formatNumber(value, unit = '') {
  if (value === undefined || value === null || Number.isNaN(value)) return 'n/a'
  const abs = Math.abs(value)
  if (abs >= 1e12) return `${unit}${(value / 1e12).toFixed(1)}T`
  if (abs >= 1e9) return `${unit}${(value / 1e9).toFixed(1)}B`
  if (abs >= 1e6) return `${unit}${(value / 1e6).toFixed(1)}M`
  if (abs >= 1e3) return `${unit}${(value / 1e3).toFixed(1)}K`
  if (abs < 1 && abs > 0) return `${unit}${value.toFixed(2)}`
  return `${unit}${value.toLocaleString()}`
}

function formatRatio(value) {
  if (value === undefined || value === null || Number.isNaN(value)) return 'n/a'
  return `${(value * 100).toFixed(1)}%`
}

function formatMultiple(value) {
  if (value === undefined || value === null || Number.isNaN(value)) return 'n/a'
  return `${value.toFixed(2)}x`
}

function useAnalysis() {
  const [ticker, setTicker] = useState('AAPL')
  const [periods, setPeriods] = useState(5)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [data, setData] = useState(null)
  const [filings, setFilings] = useState(null)

  const fetchAnalysis = async (accession) => {
    setLoading(true)
    setError(null)
    try {
      const url = `${API}/analyze?ticker=${encodeURIComponent(ticker)}&periods=${periods}${accession ? `&accession=${accession}` : ''}`
      const res = await fetch(url, { credentials: 'include' })
      if (!res.ok) throw new Error(await res.text())
      const json = await res.json()
      setData(json)
    } catch (err) {
      setError(err.message || 'Failed to fetch analysis')
    } finally {
      setLoading(false)
    }
  }

  const fetchFilings = async () => {
    try {
      const res = await fetch(`${API}/filings?ticker=${encodeURIComponent(ticker)}`, { credentials: 'include' })
      if (!res.ok) throw new Error(await res.text())
      const json = await res.json()
      setFilings(json)
    } catch (err) {
      setError(err.message || 'Failed to fetch filings')
    }
  }

  const search = () => {
    setFilings(null)
    setData(null)
    fetchFilings()
    fetchAnalysis()
  }

  return { ticker, setTicker, periods, setPeriods, loading, error, data, filings, search, fetchAnalysis, fetchFilings }
}

function Section({ title, children }) {
  return (
    <div className="bg-white rounded-lg shadow p-6 mb-4">
      <h2 className="text-xl font-semibold text-slate-800 mb-3">{title}</h2>
      {children}
    </div>
  )
}

function MetricTable({ rows, periods, unit = '' }) {
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm text-left">
        <thead className="bg-slate-100 text-slate-600">
          <tr>
            <th className="px-3 py-2 font-medium">Metric</th>
            {periods.map((p) => (
              <th key={p} className="px-3 py-2 font-medium">{p}</th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((row) => (
            <tr key={row.label}>
              <td className="px-3 py-2 font-medium text-slate-700">{row.label}</td>
              {periods.map((p) => (
                <td key={p} className="px-3 py-2 text-slate-600">
                  {row.format ? row.format(row.values[p]) : formatNumber(row.values[p], unit)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function RatioTable({ ratios, periods }) {
  const rows = [
    { label: 'Gross Margin', key: 'gross_margin', format: formatRatio },
    { label: 'Operating Margin', key: 'operating_margin', format: formatRatio },
    { label: 'Net Margin', key: 'net_margin', format: formatRatio },
    { label: 'EBITDA Margin', key: 'ebitda_margin', format: formatRatio },
    { label: 'R&D / Revenue', key: 'rd_to_revenue', format: formatRatio },
    { label: 'SG&A / Revenue', key: 'sga_to_revenue', format: formatRatio },
    { label: 'Effective Tax Rate', key: 'tax_rate', format: formatRatio },
    { label: 'ROA', key: 'roa', format: formatRatio },
    { label: 'ROE', key: 'roe', format: formatRatio },
    { label: 'ROIC', key: 'roic', format: formatRatio },
    { label: 'Asset Turnover', key: 'asset_turnover', format: formatMultiple },
    { label: 'Current Ratio', key: 'current_ratio', format: formatMultiple },
    { label: 'Quick Ratio', key: 'quick_ratio', format: formatMultiple },
    { label: 'Cash Ratio', key: 'cash_ratio', format: formatMultiple },
    { label: 'Debt / Equity', key: 'debt_to_equity', format: formatMultiple },
    { label: 'Debt / Assets', key: 'debt_to_assets', format: formatMultiple },
    { label: 'Net Debt', key: 'net_debt', format: (v) => formatNumber(v, '$') },
    { label: 'Net Debt / EBITDA', key: 'net_debt_to_ebitda', format: formatMultiple },
    { label: 'FCF Margin', key: 'fcf_margin', format: formatRatio },
    { label: 'FCF Conversion', key: 'fcf_conversion', format: formatRatio },
    { label: 'Dividend Payout', key: 'dividend_payout', format: formatRatio },
    { label: 'Buyback Payout', key: 'buyback_payout', format: formatRatio },
    { label: 'Total Cash Return', key: 'total_cash_return', format: formatRatio },
    { label: 'Book Value / Share', key: 'book_value_per_share', format: (v) => formatNumber(v, '$') },
    { label: 'Inventory Turnover', key: 'inventory_turnover', format: formatMultiple },
    { label: 'Receivables Turnover', key: 'receivables_turnover', format: formatMultiple },
    { label: 'Payables Turnover', key: 'payables_turnover', format: formatMultiple },
    { label: 'Cash Conversion Cycle', key: 'cash_conversion_cycle', format: (v) => `${v != null ? v.toFixed(0) : 'n/a'} days` },
  ]

  const ratioMap = Object.fromEntries(ratios.map((r) => [r.period, r]))

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm text-left">
        <thead className="bg-slate-100 text-slate-600">
          <tr>
            <th className="px-3 py-2 font-medium">Ratio</th>
            {periods.map((p) => (
              <th key={p} className="px-3 py-2 font-medium">{p}</th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((row) => (
            <tr key={row.label}>
              <td className="px-3 py-2 font-medium text-slate-700">{row.label}</td>
              {periods.map((p) => (
                <td key={p} className="px-3 py-2 text-slate-600">
                  {row.format(ratioMap[p]?.[row.key])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function App() {
  const { ticker, setTicker, periods, setPeriods, loading, error, data, filings, search, fetchAnalysis } = useAnalysis()
  const [tab, setTab] = useState('executive')

  useEffect(() => {
    search()
  }, [])

  const financialRows = useMemo(() => {
    if (!data) return []
    const metrics = [
      { label: 'Revenue', key: 'revenue' },
      { label: 'Cost of Revenue', key: 'cost_of_revenue' },
      { label: 'Gross Profit', key: 'gross_profit' },
      { label: 'Operating Income', key: 'operating_income' },
      { label: 'Net Income', key: 'net_income' },
      { label: 'EBITDA', key: 'ebitda' },
      { label: 'R&D', key: 'research_and_development' },
      { label: 'SG&A', key: 'sga_expense' },
      { label: 'Income Tax Expense', key: 'income_tax_expense' },
      { label: 'EPS (Diluted)', key: 'earnings_per_share_diluted' },
      { label: 'Cash & Equivalents', key: 'cash_and_equivalents' },
      { label: 'Short-Term Investments', key: 'short_term_investments' },
      { label: 'Total Current Assets', key: 'total_current_assets' },
      { label: 'Total Assets', key: 'total_assets' },
      { label: 'Accounts Receivable', key: 'accounts_receivable' },
      { label: 'Inventory', key: 'inventory' },
      { label: 'Property, Plant & Equipment', key: 'property_plant_equipment' },
      { label: 'Total Current Liabilities', key: 'total_current_liabilities' },
      { label: 'Total Liabilities', key: 'total_liabilities' },
      { label: 'Stockholders Equity', key: 'stockholders_equity' },
      { label: 'Short-Term Debt', key: 'short_term_debt' },
      { label: 'Long-Term Debt', key: 'long_term_debt' },
      { label: 'Total Debt', key: 'total_debt' },
      { label: 'Accounts Payable', key: 'accounts_payable' },
      { label: 'Operating Cash Flow', key: 'operating_cash_flow' },
      { label: 'Investing Cash Flow', key: 'investing_cash_flow' },
      { label: 'Financing Cash Flow', key: 'financing_cash_flow' },
      { label: 'CapEx', key: 'capex' },
      { label: 'Free Cash Flow', key: 'free_cash_flow' },
      { label: 'D&A', key: 'depreciation_and_amortization' },
      { label: 'Dividends Paid', key: 'dividends_paid' },
      { label: 'Share Repurchases', key: 'share_repurchases' },
      { label: 'Common Shares Outstanding', key: 'common_shares_outstanding' },
    ]
    return metrics.map((m) => ({
      label: m.label,
      values: Object.fromEntries(data.periods.map((p) => [p, data.financial_metrics[p]?.[m.key]])),
    }))
  }, [data])

  const tabs = [
    { key: 'executive', label: 'Executive Summary' },
    { key: 'income', label: 'Income Statement' },
    { key: 'balance', label: 'Balance Sheet' },
    { key: 'cashflow', label: 'Cash Flow' },
    { key: 'financials', label: 'Financial Metrics' },
    { key: 'ratios', label: 'Ratios' },
    { key: 'trends', label: 'Trends' },
    { key: 'risks', label: 'Risk Factors' },
    { key: 'sections', label: 'Filing Sections' },
    { key: 'filings', label: 'Filing History' },
  ]

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 py-4 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-800">SEC Filing Analyst</h1>
            <p className="text-sm text-slate-500">Buy-side equity research on annual 10-K filings</p>
          </div>
          <div className="flex flex-col sm:flex-row gap-3">
            <div className="flex items-center gap-2">
              <label className="text-sm text-slate-600">Ticker</label>
              <input
                value={ticker}
                onChange={(e) => setTicker(e.target.value.toUpperCase())}
                onKeyDown={(e) => e.key === 'Enter' && search()}
                className="border border-slate-300 rounded px-3 py-2 text-sm uppercase w-28 focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
            <div className="flex items-center gap-2">
              <label className="text-sm text-slate-600">Periods</label>
              <select
                value={periods}
                onChange={(e) => setPeriods(Number(e.target.value))}
                className="border border-slate-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
              >
                {[3, 5, 7, 10].map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            </div>
            <button
              onClick={search}
              disabled={loading}
              className="bg-primary text-white px-5 py-2 rounded text-sm font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Analyzing...' : 'Analyze'}
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6">
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-4 mb-4">
            {error}
          </div>
        )}

        {!data && !loading && (
          <div className="text-center py-20 text-slate-500">
            Enter a US equity ticker and click Analyze to generate a research report.
          </div>
        )}

        {data && (
          <>
            <div className="bg-white rounded-lg shadow p-6 mb-6">
              <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                <div>
                  <h2 className="text-2xl font-bold text-slate-800">
                    {data.company.name} ({data.company.ticker})
                  </h2>
                  <p className="text-sm text-slate-500">
                    CIK {data.company.cik_str} &bull; {data.company.industry || 'Industry n/a'} &bull; Fiscal year ends {data.company.fiscal_year_end || 'n/a'}
                  </p>
                </div>
                <div className="text-sm text-slate-600">
                  <div>
                    Latest filing: <span className="font-medium">{data.filing.form}</span> filed {data.filing.filing_date}
                  </div>
                  <div>Report period: {data.filing.report_date}</div>
                  <a
                    href={data.filing.filing_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-primary hover:underline"
                  >
                    View SEC filing
                  </a>
                </div>
              </div>
            </div>

            <div className="flex flex-wrap gap-2 mb-6">
              {tabs.map((t) => (
                <button
                  key={t.key}
                  onClick={() => setTab(t.key)}
                  className={`px-4 py-2 rounded-full text-sm font-medium transition ${
                    tab === t.key
                      ? 'bg-primary text-white'
                      : 'bg-white text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            {tab === 'executive' && (
              <Section title="Executive Summary">
                <p className="text-slate-700 leading-relaxed whitespace-pre-line">
                  {data.report.executive_summary}
                </p>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
                  <div className="bg-slate-50 rounded p-4">
                    <div className="text-sm text-slate-500">Revenue</div>
                    <div className="text-xl font-semibold text-slate-800">
                      {formatNumber(data.financial_metrics[data.periods[0]].revenue, '$')}
                    </div>
                  </div>
                  <div className="bg-slate-50 rounded p-4">
                    <div className="text-sm text-slate-500">Net Income</div>
                    <div className="text-xl font-semibold text-slate-800">
                      {formatNumber(data.financial_metrics[data.periods[0]].net_income, '$')}
                    </div>
                  </div>
                  <div className="bg-slate-50 rounded p-4">
                    <div className="text-sm text-slate-500">Free Cash Flow</div>
                    <div className="text-xl font-semibold text-slate-800">
                      {formatNumber(data.financial_metrics[data.periods[0]].free_cash_flow, '$')}
                    </div>
                  </div>
                </div>
                <p className="mt-4 text-slate-700 leading-relaxed whitespace-pre-line">
                  {data.report.investment_thesis}
                </p>
              </Section>
            )}

            {tab === 'income' && (
              <Section title="Income Statement Analysis">
                <p className="text-slate-700 leading-relaxed mb-4 whitespace-pre-line">
                  {data.report.income_statement_summary}
                </p>
                <MetricTable rows={financialRows.filter((r) => ['Revenue', 'Cost of Revenue', 'Gross Profit', 'Operating Income', 'Net Income', 'EBITDA', 'R&D', 'SG&A', 'Income Tax Expense', 'EPS (Diluted)'].includes(r.label))} periods={data.periods} unit="$" />
              </Section>
            )}

            {tab === 'balance' && (
              <Section title="Balance Sheet Analysis">
                <p className="text-slate-700 leading-relaxed mb-4 whitespace-pre-line">
                  {data.report.balance_sheet_summary}
                </p>
                <MetricTable rows={financialRows.filter((r) => ['Cash & Equivalents', 'Short-Term Investments', 'Total Current Assets', 'Total Assets', 'Accounts Receivable', 'Inventory', 'Property, Plant & Equipment', 'Total Current Liabilities', 'Total Liabilities', 'Stockholders Equity', 'Short-Term Debt', 'Long-Term Debt', 'Total Debt', 'Accounts Payable'].includes(r.label))} periods={data.periods} unit="$" />
              </Section>
            )}

            {tab === 'cashflow' && (
              <Section title="Cash Flow Analysis">
                <p className="text-slate-700 leading-relaxed mb-4 whitespace-pre-line">
                  {data.report.cash_flow_summary}
                </p>
                <MetricTable rows={financialRows.filter((r) => ['Operating Cash Flow', 'Investing Cash Flow', 'Financing Cash Flow', 'CapEx', 'Free Cash Flow', 'D&A', 'Dividends Paid', 'Share Repurchases', 'Common Shares Outstanding'].includes(r.label))} periods={data.periods} unit="$" />
              </Section>
            )}

            {tab === 'financials' && (
              <Section title="Financial Metrics">
                <MetricTable rows={financialRows} periods={data.periods} unit="$" />
              </Section>
            )}

            {tab === 'ratios' && (
              <Section title="Ratio Analysis">
                <RatioTable ratios={data.ratios} periods={data.periods} />
              </Section>
            )}

            {tab === 'trends' && (
              <Section title="Trends & Growth">
                <div className="overflow-x-auto">
                  <table className="min-w-full text-sm text-left">
                    <thead className="bg-slate-100 text-slate-600">
                      <tr>
                        <th className="px-3 py-2">Metric</th>
                        <th className="px-3 py-2">Start</th>
                        <th className="px-3 py-2">End</th>
                        <th className="px-3 py-2">CAGR</th>
                        <th className="px-3 py-2">Latest YoY</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {data.trends.map((t) => (
                        <tr key={t.metric}>
                          <td className="px-3 py-2 font-medium text-slate-700">{t.metric}</td>
                          <td className="px-3 py-2 text-slate-600">
                            {formatNumber(t.start_value, t.metric.includes('Margin') ? '' : '$')}
                          </td>
                          <td className="px-3 py-2 text-slate-600">
                            {formatNumber(t.end_value, t.metric.includes('Margin') ? '' : '$')}
                          </td>
                          <td className="px-3 py-2 text-slate-600">
                            {t.cagr != null ? `${(t.cagr * 100).toFixed(1)}%` : 'n/a'}
                          </td>
                          <td className="px-3 py-2 text-slate-600">
                            {t.yoy != null ? `${(t.yoy * 100).toFixed(1)}%` : 'n/a'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Section>
            )}

            {tab === 'risks' && (
              <Section title="Risk Factors">
                <p className="text-slate-700 leading-relaxed mb-4 whitespace-pre-line">
                  {data.report.risk_assessment}
                </p>
                <div className="mb-4">
                  <h3 className="font-semibold text-slate-700 mb-2">Risk Themes</h3>
                  <div className="flex flex-wrap gap-2">
                    {Object.entries(data.risks.themes)
                      .filter(([, count]) => count > 0)
                      .sort(([, a], [, b]) => b - a)
                      .map(([theme, count]) => (
                        <span key={theme} className="bg-slate-100 text-slate-700 text-sm px-3 py-1 rounded-full">
                          {theme}: {count}
                        </span>
                      ))}
                  </div>
                </div>
                <div className="space-y-4">
                  {data.risks.top_risks.map((risk, i) => (
                    <div key={i} className="bg-slate-50 rounded p-4">
                      <h4 className="font-semibold text-slate-800">{risk.title}</h4>
                      <p className="text-sm text-slate-600 mt-1 leading-relaxed">{risk.text}</p>
                    </div>
                  ))}
                </div>
              </Section>
            )}

            {tab === 'sections' && (
              <Section title="Filing Sections">
                <div className="space-y-4">
                  {data.sections.map((sec) => (
                    <div key={sec.item} className="bg-slate-50 rounded p-4">
                      <h4 className="font-semibold text-slate-800">Item {sec.item}: {sec.title}</h4>
                      <div className="text-xs text-slate-500 mb-2">{sec.word_count} words</div>
                      <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-line">
                        {sec.text}
                      </p>
                    </div>
                  ))}
                </div>
              </Section>
            )}

            {tab === 'filings' && (
              <Section title="Annual Filing History">
                <div className="overflow-x-auto">
                  <table className="min-w-full text-sm text-left">
                    <thead className="bg-slate-100 text-slate-600">
                      <tr>
                        <th className="px-3 py-2">Fiscal Year</th>
                        <th className="px-3 py-2">Filing Date</th>
                        <th className="px-3 py-2">Report Date</th>
                        <th className="px-3 py-2">Accession</th>
                        <th className="px-3 py-2">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {(filings || []).map((f) => (
                        <tr key={f.accession_number}>
                          <td className="px-3 py-2">{f.fiscal_year}</td>
                          <td className="px-3 py-2">{f.filing_date}</td>
                          <td className="px-3 py-2">{f.report_date}</td>
                          <td className="px-3 py-2">{f.accession_number}</td>
                          <td className="px-3 py-2">
                            <button
                              onClick={() => fetchAnalysis(f.accession_number)}
                              className="text-primary text-sm hover:underline"
                            >
                              Analyze
                            </button>
                            <a
                              href={f.filing_url}
                              target="_blank"
                              rel="noreferrer"
                              className="text-slate-500 text-sm hover:underline ml-3"
                            >
                              SEC
                            </a>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Section>
            )}
          </>
        )}
      </main>
    </div>
  )
}
