"""Runtime settings. Override with environment variables."""
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

MONGO_HOST = os.environ.get("MONGO_HOST", "127.0.0.1")
MONGO_PORT = int(os.environ.get("MONGO_PORT", "27017"))
MONGO_DB = os.environ.get("MONGO_DB", "free_ip")

API_HOST = os.environ.get("API_HOST", "127.0.0.1")
API_PORT = int(os.environ.get("API_PORT", "22555"))

THREAD_NUM = int(os.environ.get("THREAD_NUM", "100"))
TIME_OUT = float(os.environ.get("TIME_OUT", "5"))
RETRY_TIMES = int(os.environ.get("RETRY_TIMES", "2"))
SLEEP_TIME = float(os.environ.get("SLEEP_TIME", "0.5"))

LOG_DIR = Path(os.environ.get("LOG_DIR", str(PROJECT_ROOT / "logs")))
RUN_DIR = Path(os.environ.get("RUN_DIR", str(PROJECT_ROOT / "run")))
MONGO_DATA_DIR = Path(os.environ.get("MONGO_DATA_DIR", str(PROJECT_ROOT / "mongo-data")))

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
