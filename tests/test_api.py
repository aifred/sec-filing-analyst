import pytest
from fastapi.testclient import TestClient
from sec_filing_analyst.main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_company_not_found():
    response = client.get("/api/company?ticker=XYZXYZ")
    assert response.status_code == 404


def test_company_found():
    response = client.get("/api/company?ticker=AAPL")
    assert response.status_code == 200
    data = response.json()
    assert data["ticker"] == "AAPL"
    assert data["name"] == "Apple Inc."


def test_filings_found():
    response = client.get("/api/filings?ticker=AAPL")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    assert data[0]["form"] == "10-K"


def test_analyze_found():
    response = client.get("/api/analyze?ticker=AAPL&periods=3")
    assert response.status_code == 200
    data = response.json()
    assert data["company"]["ticker"] == "AAPL"
    assert len(data["periods"]) > 0
    assert "ratios" in data
    assert "report" in data
