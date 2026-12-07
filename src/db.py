import pyodbc
from src.config import connection_string

def connect():
    return pyodbc.connect(connection_string(), timeout=10)

def get_coach_metadata(cursor):
    cursor.execute("""
        SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH,
               NUMERIC_PRECISION, NUMERIC_SCALE, IS_NULLABLE,
               COLUMNPROPERTY(OBJECT_ID('dbo.Coaches'), COLUMN_NAME, 'IsIdentity') AS IsIdentity
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = 'Coaches'
        ORDER BY ORDINAL_POSITION
    """)
    rows = cursor.fetchall()
    if not rows:
        raise RuntimeError("Таблица dbo.Coaches не найдена в выбранной базе данных.")
    return {r.COLUMN_NAME: r for r in rows}

def get_specialities(cursor):
    cursor.execute("SELECT DISTINCT LTRIM(RTRIM(Speciality)) FROM dbo.Coaches WHERE Speciality IS NOT NULL")
    return [r[0] for r in cursor.fetchall() if r[0]]
