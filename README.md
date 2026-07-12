# SEC Filing Analyst

A buy-side-style equity research application that takes a US equity ticker, fetches the company's annual 10-K filings from the SEC EDGAR database, and performs an in-depth analysis of the financial statements and qualitative disclosures.

## Features

- **Ticker search** — look up any US equity ticker and list its annual 10-K filings.
- **Fundamental analysis** — extracts income statement, balance sheet, and cash flow data from XBRL financials.
- **Ratio & trend analysis** — profitability, liquidity, leverage, efficiency, and shareholder-return metrics with 5-year CAGR and YoY changes.
- **10-K section extraction** — reads Item 1 (Business), Item 1A (Risk Factors), Item 7 (MD&A), Item 7A (Market Risk), and Item 8 (Financial Statements).
- **Risk-factor summary** — identifies major risk themes and top risk categories.
- **Research report** — generates an executive summary, income/balance/cash-flow commentary, and an investment thesis.

## Tech Stack

- **Backend** — Python 3.10, FastAPI, Uvicorn, [EdgarTools](https://github.com/dgunning/edgartools) for SEC EDGAR parsing, pandas, Pydantic
- **Frontend** — React 18, Vite 5, Tailwind CSS

## Quick Start

### Backend

```bash
cd /home/ubuntu/repos/sec-filing-analyst
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Set an SEC-acceptable User-Agent (optional, defaults to a placeholder)
export EDGAR_IDENTITY="Your Name your@email.com"

uvicorn sec_filing_analyst.main:app --host 0.0.0.0 --port 8000
```

The API is documented at `http://localhost:8000/docs`.

### Frontend

```bash
cd /home/ubuntu/repos/sec-filing-analyst/frontend
npm install
npm run dev
```

The UI is available at `http://localhost:5173`. In production, the FastAPI backend serves the built `frontend/dist` files automatically.

### Build & Serve

```bash
cd /home/ubuntu/repos/sec-filing-analyst/frontend
npm run build
cd ..
uvicorn sec_filing_analyst.main:app --host 0.0.0.0 --port 8000
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/health` | Health check |
| `GET /api/company?ticker=AAPL` | Company info |
| `GET /api/filings?ticker=AAPL` | List of 10-K filings |
| `GET /api/analyze?ticker=AAPL&periods=5` | Full analysis of the latest 10-K |
| `GET /api/analyze?ticker=AAPL&accession=...` | Analyze a specific 10-K filing |

## Configuration

| Environment Variable | Default | Description |
|----------------------|---------|-------------|
| `EDGAR_IDENTITY` | `DevinResearch devin@example.com` | User-Agent for SEC EDGAR requests |
| `DEFAULT_PERIODS` | `5` | Number of annual periods to analyze |
| `FRONTEND_DIST` | `frontend/dist` | Location of built frontend assets |

## Testing & Linting

```bash
# Run backend tests
python -m pytest tests/ -v

# Lint Python
ruff check src/
```

## License

MIT
