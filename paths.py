from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

CONFIG_FILE_PATH = 'configs/config.ini'

DATA_DIR = BASE_DIR / "documents"
PROCESSED_DIR = BASE_DIR / "processed_pdfs"
EXCEL_DIR = BASE_DIR / "excels"
LOG_DIR = BASE_DIR / "logs"