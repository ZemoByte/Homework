import logging
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
BRONZE = TASK_DIR / "bronze"
SILVER = TASK_DIR / "silver"
GOLD = TASK_DIR / "gold"
GOLD_DB = TASK_DIR / "gold.duckdb"
LOG_PATH = TASK_DIR / "logs" / "pipeline.log"
API_URL = "http://localhost:8000/v1/readings"
PER_PAGE = 20
TIMEOUT = 5
MAX_ATTEMPTS = 6
BASE_DELAY = 0.5
MAX_DELAY = 8.0


def get_logger(name):
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        file_handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
        file_handler.setFormatter(formatter)
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.addHandler(stream_handler)
    return logger
