import pandas as pd
from src.transform import transform

def test_valid_and_invalid_rows():
    frame = pd.DataFrame([
        {"SourceRow": 2, "LastNameC":"Иванова", "FirstNameC":"Мария", "SurnameC":"Сергеевна",
         "Speciality":"Бальные танцы", "PhoneNumberC":"+79001112233", "ProfStag":4.5},
        {"SourceRow": 3, "LastNameC":"Сидорова", "FirstNameC":"Анна", "SurnameC":"Олеговна",
         "Speciality":"неизвестный стиль", "PhoneNumberC":"12345", "ProfStag":-1},
    ])
    valid, rejected = transform(frame, ["бальные танцы"])
    assert len(valid) == 1
    assert len(rejected) == 1
    assert "справочнике" in rejected.iloc[0]["Errors"]
