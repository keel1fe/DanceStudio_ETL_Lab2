from pathlib import Path
import pandas as pd

INPUT_FILE = Path("data/input/coaches_import.xlsx")
SHEET_NAME = "Coaches"

REQUIRED_COLUMNS = ["LastNameC", "FirstNameC", "SurnameC", "Speciality", "PhoneNumberC", "ProfStag"]

def extract(path=INPUT_FILE):
    """Извлекает строки из указанного транспортного XLSX-файла."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Не найден транспортный файл: {path.resolve()}")
    frame = pd.read_excel(path, sheet_name=SHEET_NAME, dtype=object)
    missing = [c for c in REQUIRED_COLUMNS if c not in frame.columns]
    if missing:
        raise ValueError(f"В XLSX отсутствуют обязательные столбцы: {', '.join(missing)}")
    frame = frame[REQUIRED_COLUMNS].copy()
    frame.insert(0, "SourceRow", range(2, len(frame) + 2))
    return frame
