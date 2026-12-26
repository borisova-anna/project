"""Подключение к локальной базе ActiveShop."""
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import URL, create_engine


def get_engine():
    config = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    url = URL.create(
        "postgresql+psycopg",
        username=config["PGUSER"],
        password=config["PGPASSWORD"],
        host=config["PGHOST"],
        port=int(config["PGPORT"]),
        database=config["PGDATABASE"],
    )
    return create_engine(url, pool_pre_ping=True)


if __name__ == "__main__":
    with get_engine().connect() as connection:
        print(connection.exec_driver_sql(
            "SELECT VERSION(), current_database(), current_user"
        ).one())
