import os

EDGAR_IDENTITY = os.getenv("EDGAR_IDENTITY", "DevinResearch devin@example.com")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
DEFAULT_PERIODS = int(os.getenv("DEFAULT_PERIODS", "5"))
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIST = os.getenv(
    "FRONTEND_DIST",
    os.path.join(_BASE_DIR, "..", "..", "frontend", "dist"),
)
