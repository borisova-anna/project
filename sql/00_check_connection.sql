-- Проверяем, к какой базе и под какой учётной записью подключились.
SELECT
    DATABASE() AS database_name,
    CURRENT_USER() AS mysql_account,
    VERSION() AS mysql_version;

-- Какие таблицы и представления уже есть в базе проекта?
SHOW TABLES FROM activeshop;
