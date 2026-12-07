from src.config import SERVER, DATABASE, DRIVER
from src.db import connect

if __name__ == "__main__":
    print(f"Сервер: {SERVER}; база: {DATABASE}; драйвер: {DRIVER}")
    with connect() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT DB_NAME(), COUNT(*) FROM dbo.Coaches")
        row = cursor.fetchone()
        print(f"Подключение успешно. База: {row[0]}; тренеров до загрузки: {row[1]}")
