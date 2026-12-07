from src.db import connect, get_coach_metadata

EXPECTED = ["LastNameC", "FirstNameC", "SurnameC", "Speciality", "PhoneNumberC", "ProfStag"]

def load(valid_frame):
    if valid_frame.empty:
        return 0
    inserted = 0
    with connect() as connection:
        cursor = connection.cursor()
        metadata = get_coach_metadata(cursor)
        missing = [c for c in EXPECTED + ["CoachID"] if c not in metadata]
        if missing:
            raise RuntimeError("Структура dbo.Coaches не совпадает с проектом. Не найдены: " + ", ".join(missing))
        identity = bool(metadata["CoachID"].IsIdentity)
        insert_columns = EXPECTED if identity else ["CoachID"] + EXPECTED
        placeholders = ", ".join("?" for _ in insert_columns)
        column_sql = ", ".join(f"[{c}]" for c in insert_columns)
        sql = f"INSERT INTO dbo.Coaches ({column_sql}) VALUES ({placeholders})"

        next_id = None
        if not identity:
            cursor.execute("SELECT ISNULL(MAX(CoachID), 0) FROM dbo.Coaches WITH (UPDLOCK, HOLDLOCK)")
            next_id = int(cursor.fetchone()[0]) + 1

        for _, row in valid_frame.iterrows():
            values = [row[c] for c in EXPECTED]
            if not identity:
                values = [next_id] + values
                next_id += 1
            cursor.execute(sql, values)
            inserted += 1
        connection.commit()
    return inserted
