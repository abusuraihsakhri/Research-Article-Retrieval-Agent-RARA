from pathlib import Path
import os
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
INPUT_DIR = DATA_DIR / "input"
PAPERS_DIR = DATA_DIR / "papers"
OUTPUT_DIR = ROOT / "Output"
LOGS_DIR = DATA_DIR / "logs"
BROWSER_PROFILE_DIR = DATA_DIR / "browser_profile"
DB_PATH = DATA_DIR / "agent.db"

for p in [DATA_DIR, INPUT_DIR, PAPERS_DIR, OUTPUT_DIR, LOGS_DIR, BROWSER_PROFILE_DIR]:
    p.mkdir(parents=True, exist_ok=True)

UNPAYWALL_EMAIL = os.getenv("UNPAYWALL_EMAIL", "").strip()
CROSSREF_MAILTO = os.getenv("CROSSREF_MAILTO", "").strip()
USER_AGENT = os.getenv(
    "USER_AGENT",
    "ScholarlyRetrievalAgent/1.0"
).strip()
HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "30"))
RETRIEVAL_DELAY = float(os.getenv("RETRIEVAL_DELAY", "2.0"))
BROWSER_TIMEOUT = int(os.getenv("BROWSER_TIMEOUT", "60000"))
BROWSER_EXECUTABLE_PATH = os.getenv("BROWSER_EXECUTABLE_PATH", "").strip()
EXPLORATION_RATE = float(os.getenv("EXPLORATION_RATE", "0.10"))
