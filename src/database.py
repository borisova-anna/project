"""Подключение к локальной базе ActiveShop."""
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import URL, create_engine


def get_engine():
    config = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    url = URL.create(
        "mysql+pymysql",
        username=config["MYSQL_USER"],
        password=config["MYSQL_PASSWORD"],
        host=config["MYSQL_HOST"],
        port=int(config["MYSQL_PORT"]),
        database=config["MYSQL_DATABASE"],
        query={"charset": "utf8mb4"},
    )
    return create_engine(url, pool_pre_ping=True)


if __name__ == "__main__":
    with get_engine().connect() as connection:
        print(connection.exec_driver_sql(
            "SELECT VERSION(), DATABASE(), CURRENT_USER()"
        ).one())
