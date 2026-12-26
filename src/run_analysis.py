"""Запуск подготовленных запросов ActiveShop без DBeaver."""
from pathlib import Path
from sqlalchemy import text
from database import get_engine

sql_dir = Path(__file__).resolve().parents[1] / "sql"


def run_analysis():
    with get_engine().begin() as conn:
        if conn.exec_driver_sql("SELECT current_database()").scalar() != "activeshop":
            raise ValueError("Проверьте имя базы в .env")
        for filename in ["views.sql", "analysis.sql"]:
            for query in (sql_dir / filename).read_text().split(";"):
                if not query.strip():
                    continue
                result = conn.execute(text(query))
                if result.returns_rows:
                    print()
                    print(*result.keys(), sep=" | ")
                    for row in result:
                        print(*row, sep=" | ")


if __name__ == "__main__":
    run_analysis()
