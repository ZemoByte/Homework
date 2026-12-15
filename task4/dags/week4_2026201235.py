from datetime import datetime, timedelta, timezone
from pathlib import Path

from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator

ROOT = Path(__file__).resolve().parents[2]
PYTHON = str(ROOT / ".venv" / "bin" / "python")
SRC = str(ROOT / "task4" / "src")

default_args = {
    "retries": 2,
    "retry_delay": timedelta(seconds=5),
}

with DAG(
    dag_id="week4_2026201235",
    start_date=datetime(2026, 11, 1, tzinfo=timezone.utc),
    end_date=datetime(2026, 11, 8, tzinfo=timezone.utc),
    schedule="@daily",
    catchup=False,
    default_args=default_args,
    tags=["week4"],
) as dag:
    extract = BashOperator(
        task_id="extract",
        bash_command=f"{PYTHON} {SRC}/extract.py {{{{ ds }}}}",
    )
    transform = BashOperator(
        task_id="transform",
        bash_command=f"{PYTHON} {SRC}/transform.py {{{{ ds }}}}",
    )
    load = BashOperator(
        task_id="load",
        bash_command=f"{PYTHON} {SRC}/load.py {{{{ ds }}}}",
    )
    extract >> transform >> load
