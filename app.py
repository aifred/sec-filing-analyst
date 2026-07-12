import sys
from pathlib import Path

src = Path(__file__).parent / "src"
if str(src) not in sys.path:
    sys.path.insert(0, str(src))

from sec_filing_analyst.main import app  # noqa: F401, E402
