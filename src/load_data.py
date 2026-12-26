"""Создание таблиц и загрузка очищенных CSV в пустую базу ActiveShop."""
from pathlib import Path
import pandas as pd
from database import get_engine

root = Path(__file__).resolve().parents[1]
tables = ["customers", "products", "orders", "order_items", "sessions"]


def load_data():
    engine = get_engine()
    with engine.begin() as conn:
        if conn.exec_driver_sql("SELECT current_database()").scalar() != "activeshop":
            raise ValueError("Проверьте имя базы в .env")
        schema = (root / "sql/schema.sql").read_text()
        for statement in schema.split(";"):
            if statement.strip():
                conn.exec_driver_sql(statement)

    # Вставляем все пять таблиц одной транзакцией. Существующие записи не меняем.
    with engine.begin() as conn:
        for name in tables:
            df = pd.read_csv(root / "data/processed" / f"{name}.csv")
            for column in ["signup_date", "order_date", "session_start"]:
                if column in df:
                    df[column] = pd.to_datetime(df[column])
            if not conn.exec_driver_sql(f"SELECT 1 FROM {name} LIMIT 1").first():
                df.to_sql(name, conn, if_exists="append", index=False, chunksize=500)

            # Сверяем содержимое по первичному ключу, включая пропуски и даты.
            db = pd.read_sql(f"SELECT * FROM {name}", conn)
            for column in ["signup_date", "order_date", "session_start"]:
                if column in df:
                    db[column] = pd.to_datetime(db[column])
            key = df.columns[0]
            pd.testing.assert_frame_equal(
                df.set_index(key).sort_index(), db.set_index(key).sort_index(),
                check_dtype=False, check_exact=True
            )
            print(name, len(db), "строк совпадают с CSV")


if __name__ == "__main__":
    load_data()
