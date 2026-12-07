from pathlib import Path
import json
import re

from src.extract import extract
from src.transform import transform
from src.db import connect, get_specialities
from src.load import load
from src.visualize import create_chart


def _safe_name(value):
    name = re.sub(r"[^A-Za-zА-Яа-яЁё0-9._-]+", "_", Path(value).stem)
    return name[:70] or "transport"


def process_file(input_file):
    """Выполняет ETL для одного конкретного транспортного файла."""
    input_file = Path(input_file)
    print(f"=== DanceStudio ETL: {input_file.name} ===")

    raw = extract(input_file)
    print(f"Extract: получено строк — {len(raw)}")

    with connect() as connection:
        dictionary = get_specialities(connection.cursor())
    if not dictionary:
        raise RuntimeError("Справочник dbo.Coaches.Speciality пуст — трансформация невозможна.")

    valid, rejected = transform(raw, dictionary)
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    Path("data/rejected").mkdir(parents=True, exist_ok=True)
    Path("reports").mkdir(parents=True, exist_ok=True)

    suffix = _safe_name(input_file)
    valid_path = Path("data/processed") / f"{suffix}_valid.csv"
    rejected_path = Path("data/rejected") / f"{suffix}_rejected.csv"
    chart_path = Path("reports") / f"etl_result_{suffix}.png"
    summary_path = Path("reports") / f"etl_summary_{suffix}.json"

    valid.to_csv(valid_path, index=False, encoding="utf-8-sig")
    rejected.to_csv(rejected_path, index=False, encoding="utf-8-sig")
    print(f"Transform: корректных — {len(valid)}, отклонённых — {len(rejected)}")

    inserted = load(valid)
    create_chart(inserted, len(rejected), output=str(chart_path))

    summary = {
        "input_file": str(input_file),
        "extracted": int(len(raw)),
        "valid": int(len(valid)),
        "rejected": int(len(rejected)),
        "inserted": int(inserted),
        "valid_output": str(valid_path),
        "rejected_output": str(rejected_path),
        "visualization": str(chart_path)
    }
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Load: добавлено в dbo.Coaches — {inserted}")
    print(f"Корректные данные: {valid_path}")
    print(f"Отклонённые данные: {rejected_path}")
    print(f"Визуализация: {chart_path}")
    print(f"Сводка: {summary_path}")
    print("=== ETL завершён ===")
    return summary


def main():
    process_file(Path("data/input/coaches_import.xlsx"))


if __name__ == "__main__":
    main()
