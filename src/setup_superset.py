"""Создать дашборд в локальном контейнере Superset один раз."""
from pathlib import Path
import subprocess

from database import get_engine

url = get_engine().url.set(drivername="postgresql+psycopg2", host="host.docker.internal")
script = Path(__file__).with_name("superset_dashboard.py").read_text()
# Передаём адрес с паролем через stdin, чтобы он не попал в аргументы команды.
subprocess.run(
    ["docker", "exec", "-i", "superset", "python", "-c", script],
    input=url.render_as_string(hide_password=False) + "\n",
    text=True,
    check=True,
)
