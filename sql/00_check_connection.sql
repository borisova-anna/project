-- Проверяем, к какой базе и под какой учётной записью подключились.
SELECT
    current_database() AS database_name,
    current_user AS postgres_account,
    VERSION() AS postgres_version;

-- Какие таблицы и представления уже есть в базе проекта?
SELECT table_name, table_type
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;
