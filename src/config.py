import os
import pyodbc

SERVER = os.getenv("ETL_SQL_SERVER", r"DESKTOP-J2N09SB\SQLEXPRESS")
DATABASE = os.getenv("ETL_SQL_DATABASE", "dance_studio")
TABLE_SCHEMA = "dbo"
TABLE_NAME = "Coaches"

def get_driver():
    drivers = pyodbc.drivers()
    for candidate in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "ODBC Driver 13 for SQL Server", "SQL Server"):
        if candidate in drivers:
            return candidate
    raise RuntimeError("Не найден ODBC-драйвер SQL Server. Установите Microsoft ODBC Driver 17/18.")

DRIVER = get_driver()

def connection_string():
    return (
        f"DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={DATABASE};"
        "Trusted_Connection=yes;TrustServerCertificate=yes;"
    )
