from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable



@dataclass
class WatcherConfig:
    watch_folder: Path
    check_interval_seconds: int
    supported_extensions: tuple[str, ...]
    state_database: Path
    processed_folder: Path
    duplicates_folder: Path
    failed_folder: Path
    stable_scans: int = 2

    @classmethod
    def from_file(cls, path: Path) -> "WatcherConfig":
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            watch_folder=Path(data["watch_folder"]),
            check_interval_seconds=max(1, int(data["check_interval_seconds"])),
            supported_extensions=tuple(x.lower() for x in data["supported_extensions"]),
            state_database=Path(data["state_database"]),
            processed_folder=Path(data["processed_folder"]),
            duplicates_folder=Path(data["duplicates_folder"]),
            failed_folder=Path(data["failed_folder"]),
            stable_scans=max(1, int(data.get("stable_scans", 2))),
        )


class ProcessingRegistry:
    """SQLite-реестр отпечатков транспортных файлов и результатов обработки."""

    def __init__(self, database: Path):
        self.database = database
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS processed_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sha256 TEXT NOT NULL UNIQUE,
                    original_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    first_seen_at TEXT NOT NULL,
                    last_attempt_at TEXT NOT NULL,
                    completed_at TEXT,
                    inserted_rows INTEGER NOT NULL DEFAULT 0,
                    error_text TEXT
                )
            """)
            con.commit()

    def _connect(self):
        return sqlite3.connect(self.database)

    def is_successfully_processed(self, digest: str) -> bool:
        with self._connect() as con:
            row = con.execute(
                "SELECT status FROM processed_files WHERE sha256 = ?", (digest,)
            ).fetchone()
        return bool(row and row[0] == "success")

    def mark_processing(self, digest: str, filename: str):
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as con:
            con.execute("""
                INSERT INTO processed_files
                    (sha256, original_name, status, first_seen_at, last_attempt_at)
                VALUES (?, ?, 'processing', ?, ?)
                ON CONFLICT(sha256) DO UPDATE SET
                    original_name=excluded.original_name,
                    status='processing',
                    last_attempt_at=excluded.last_attempt_at,
                    error_text=NULL
            """, (digest, filename, now, now))
            con.commit()

    def mark_success(self, digest: str, inserted: int):
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as con:
            con.execute("""
                UPDATE processed_files
                SET status='success', completed_at=?, inserted_rows=?, error_text=NULL
                WHERE sha256=?
            """, (now, int(inserted), digest))
            con.commit()

    def mark_failed(self, digest: str, error: str):
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as con:
            con.execute("""
                UPDATE processed_files
                SET status='failed', completed_at=?, error_text=?
                WHERE sha256=?
            """, (now, error[:2000], digest))
            con.commit()

    def register_existing(self, file_path: Path):
        digest = sha256_file(file_path)
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as con:
            con.execute("""
                INSERT INTO processed_files
                    (sha256, original_name, status, first_seen_at, last_attempt_at,
                     completed_at, inserted_rows, error_text)
                VALUES (?, ?, 'success', ?, ?, ?, 0, 'Зарегистрирован как ранее загруженный файл')
                ON CONFLICT(sha256) DO UPDATE SET
                    status='success', completed_at=excluded.completed_at,
                    error_text=excluded.error_text
            """, (digest, file_path.name, now, now, now))
            con.commit()
        return digest

    def rows(self):
        with self._connect() as con:
            return con.execute("""
                SELECT original_name, sha256, status, first_seen_at,
                       last_attempt_at, completed_at, inserted_rows, error_text
                FROM processed_files ORDER BY id DESC
            """).fetchall()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class FileWatcher:
    def __init__(self, config: WatcherConfig,
                 pipeline: Callable[[Path], dict] | None = None):
        self.config = config
        if pipeline is None:
            # Отложенный импорт позволяет запускать модульные тесты реестра/наблюдателя
            # без установленного драйвера SQL Server и pyodbc.
            from src.pipeline import process_file
            pipeline = process_file
        self.pipeline = pipeline
        self.registry = ProcessingRegistry(config.state_database)
        self._observed: dict[Path, tuple[tuple[int, int], int]] = {}

        for folder in (
            config.watch_folder, config.processed_folder,
            config.duplicates_folder, config.failed_folder
        ):
            folder.mkdir(parents=True, exist_ok=True)

    def _is_stable(self, path: Path) -> bool:
        stat = path.stat()
        current = (stat.st_size, stat.st_mtime_ns)
        previous = self._observed.get(path)
        count = previous[1] + 1 if previous and previous[0] == current else 1
        self._observed[path] = (current, count)
        return count >= self.config.stable_scans

    @staticmethod
    def _move_without_overwrite(source: Path, destination_dir: Path) -> Path:
        destination_dir.mkdir(parents=True, exist_ok=True)
        destination = destination_dir / source.name
        if destination.exists():
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            destination = destination_dir / f"{source.stem}_{stamp}{source.suffix}"
        shutil.move(str(source), str(destination))
        return destination

    def scan_once(self, force_stable: bool = False) -> dict:
        candidates = sorted(
            p for p in self.config.watch_folder.iterdir()
            if p.is_file() and p.suffix.lower() in self.config.supported_extensions
        )
        result = {"found": len(candidates), "processed": 0, "duplicates": 0,
                  "not_ready": 0, "failed": 0}

        for file_path in candidates:
            try:
                if not force_stable and not self._is_stable(file_path):
                    result["not_ready"] += 1
                    continue

                digest = sha256_file(file_path)
                if self.registry.is_successfully_processed(digest):
                    moved = self._move_without_overwrite(
                        file_path, self.config.duplicates_folder
                    )
                    print(f"[ДУБЛЬ] {file_path.name}: данные уже загружались; перемещён в {moved}")
                    result["duplicates"] += 1
                    continue

                self.registry.mark_processing(digest, file_path.name)
                print(f"[НОВЫЙ ФАЙЛ] {file_path.name}; SHA-256={digest[:12]}…")
                try:
                    summary = self.pipeline(file_path)
                    inserted = int(summary.get("inserted", 0))
                    self.registry.mark_success(digest, inserted)
                    moved = self._move_without_overwrite(
                        file_path, self.config.processed_folder
                    )
                    print(f"[ГОТОВО] {file_path.name}; добавлено строк: {inserted}; архив: {moved}")
                    result["processed"] += 1
                except Exception as exc:
                    self.registry.mark_failed(digest, repr(exc))
                    moved = self._move_without_overwrite(
                        file_path, self.config.failed_folder
                    )
                    print(f"[ОШИБКА] {file_path.name}: {exc}; файл перемещён в {moved}")
                    result["failed"] += 1
            except FileNotFoundError:
                # Файл мог быть удалён пользователем во время проверки.
                continue

        print(
            "[ПРОВЕРКА] "
            f"найдено={result['found']}, обработано={result['processed']}, "
            f"дубликатов={result['duplicates']}, ожидают завершения копирования={result['not_ready']}, "
            f"ошибок={result['failed']}"
        )
        return result

    def run_forever(self):
        print("=== Сервис мониторинга транспортных файлов запущен ===")
        print(f"Папка: {self.config.watch_folder.resolve()}")
        print(f"Интервал проверки: {self.config.check_interval_seconds} сек.")
        print("Для остановки нажмите Ctrl+C.")
        try:
            while True:
                self.scan_once()
                time.sleep(self.config.check_interval_seconds)
        except KeyboardInterrupt:
            print("\nСервис остановлен пользователем.")


def main():
    parser = argparse.ArgumentParser(description="Сервис автоматической загрузки XLSX в Dance Studio ETL")
    parser.add_argument("--config", default="service/config.json", help="Путь к JSON-конфигурации")
    parser.add_argument("--once", action="store_true", help="Выполнить одну проверку папки")
    parser.add_argument("--register-existing", help="Зарегистрировать файл как уже загруженный без ETL")
    parser.add_argument("--show-registry", action="store_true", help="Показать реестр обработанных файлов")
    args = parser.parse_args()

    config = WatcherConfig.from_file(Path(args.config))
    watcher = FileWatcher(config)

    if args.register_existing:
        path = Path(args.register_existing)
        if not path.is_file():
            raise FileNotFoundError(path)
        digest = watcher.registry.register_existing(path)
        print(f"Зарегистрирован ранее загруженный файл: {path.name}; SHA-256={digest}")
        return

    if args.show_registry:
        for row in watcher.registry.rows():
            print(row)
        return

    if args.once:
        # В однократном режиме считаем, что файл уже полностью скопирован.
        watcher.scan_once(force_stable=True)
        return

    watcher.run_forever()


if __name__ == "__main__":
    main()
