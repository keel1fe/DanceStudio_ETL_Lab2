USE [dance_studio];
GO

-- 1. Фактические столбцы dbo.Coaches, типы и признак IDENTITY
SELECT
    c.name AS ColumnName,
    t.name AS DataType,
    c.max_length,
    c.precision,
    c.scale,
    c.is_nullable,
    c.is_identity
FROM sys.columns AS c
JOIN sys.types AS t ON c.user_type_id = t.user_type_id
WHERE c.object_id = OBJECT_ID(N'dbo.Coaches')
ORDER BY c.column_id;
GO

-- 2. Существующие значения справочника специализаций
SELECT DISTINCT LTRIM(RTRIM(Speciality)) AS Speciality
FROM dbo.Coaches
WHERE Speciality IS NOT NULL
ORDER BY Speciality;
GO

-- 3. Текущее количество строк и максимальный идентификатор
SELECT COUNT(*) AS TotalCoaches, MAX(CoachID) AS MaxCoachID
FROM dbo.Coaches;
GO
