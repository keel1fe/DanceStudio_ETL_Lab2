-- ЛР №2 не требует изменения структуры dbo.Coaches.
-- Реестр уже обработанных транспортных файлов хранится отдельно в SQLite:
-- data/state/processed_files.sqlite3
-- Просмотр строк, добавленных в dbo.Coaches:
USE dance_studio;
GO
SELECT TOP (30) CoachID, LastNameC, FirstNameC, SurnameC, Speciality, PhoneNumberC, ProfStag
FROM dbo.Coaches
ORDER BY CoachID DESC;
GO
