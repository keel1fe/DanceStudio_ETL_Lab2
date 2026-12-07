import re
import pandas as pd

def _clean(value):
    if pd.isna(value):
        return ""
    return str(value).strip()

def _normalize_phone(value):
    digits = re.sub(r"\D", "", value)
    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    elif len(digits) == 10:
        digits = "7" + digits
    if len(digits) == 11 and digits.startswith("7"):
        return "+" + digits
    return None

def _normalize_speciality(value, dictionary):
    raw = _clean(value).casefold().replace("ё", "е")
    aliases = {
        "бальные танцы": "бальные танцы",
        "бальн танцы": "бальные танцы",
        "hip-hop": "хип-хоп",
        "hip hop": "хип-хоп",
        "хип хоп": "хип-хоп",
        "брейк-данс": "брэйкданс",
        "брейкданс": "брэйкданс",
        "брэйк-данс": "брэйкданс",
        "джаз-фанк": "джазфанк",
    }
    candidate = aliases.get(raw, raw)
    lookup = {str(item).strip().casefold().replace("ё", "е"): str(item).strip() for item in dictionary}
    return lookup.get(candidate.casefold().replace("ё", "е"))

def transform(frame, speciality_dictionary):
    valid, rejected = [], []
    for _, row in frame.iterrows():
        item = {
            "SourceRow": int(row["SourceRow"]),
            "LastNameC": _clean(row["LastNameC"]),
            "FirstNameC": _clean(row["FirstNameC"]),
            "SurnameC": _clean(row["SurnameC"]),
            "Speciality": _clean(row["Speciality"]),
            "PhoneNumberC": _clean(row["PhoneNumberC"]),
            "ProfStag": row["ProfStag"],
        }
        errors = []
        for field in ("LastNameC", "FirstNameC", "SurnameC"):
            if not item[field]:
                errors.append(f"Не заполнено поле {field}")
        normalized_speciality = _normalize_speciality(item["Speciality"], speciality_dictionary)
        if not item["Speciality"]:
            errors.append("Не заполнена специализация")
        elif normalized_speciality is None:
            errors.append(f"Специализация отсутствует в справочнике: {item['Speciality']}")
        else:
            item["Speciality"] = normalized_speciality

        phone = _normalize_phone(item["PhoneNumberC"])
        if phone is None:
            errors.append(f"Некорректный телефон: {item['PhoneNumberC']}")
        else:
            item["PhoneNumberC"] = phone

        try:
            experience = float(str(item["ProfStag"]).replace(",", "."))
            if not 0 <= experience <= 60:
                errors.append("Стаж должен находиться в диапазоне от 0 до 60 лет")
            else:
                item["ProfStag"] = round(experience, 1)
        except (TypeError, ValueError):
            errors.append("Стаж должен быть числом")

        if errors:
            rejected.append({**item, "Errors": "; ".join(errors)})
        else:
            valid.append(item)
    return pd.DataFrame(valid), pd.DataFrame(rejected)
