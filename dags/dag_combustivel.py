from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import requests
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.mysql.hooks.mysql import MySqlHook
from sqlalchemy import text

from scripts.transformacoes import transformar_dados

logger = logging.getLogger(__name__)

URL_API = "https://combustivelapi.com.br/api/precos/"
DATA_DIR = Path(os.getenv("DATA_DIR", "/opt/airflow/data"))
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SQL_DIR = Path(os.getenv("SQL_DIR", "/opt/airflow/queries/preco_combustivel"))
MYSQL_CONN_ID = "mysql_combustivel"
STAGING_TABLE = "staging_precos_combustivel"


def _engine():
    return MySqlHook(mysql_conn_id=MYSQL_CONN_ID).get_sqlalchemy_engine()


def _executar_sql(arquivo: str) -> int:
    sql = (SQL_DIR / arquivo).read_text(encoding="utf-8")
    with _engine().begin() as conn:
        resultado = conn.execute(text(sql))
    return resultado.rowcount


def notificar_falha(context: dict) -> None:
    ti = context["task_instance"]
    erro = str(context.get("exception", "sem detalhe"))[:300]
    mensagem = (
        f":red_circle: *{ti.dag_id}* falhou na task *{ti.task_id}* "
        f"(tentativa {ti.try_number - 1})\n>{erro}\n{ti.log_url}"
    )
    logger.error(mensagem)
    webhook = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook:
        logger.warning("SLACK_WEBHOOK_URL não definido; alerta não enviado.")
        return
    try:
        requests.post(webhook, json={"text": mensagem}, timeout=10)
    except requests.RequestException:
        logger.exception("Falha ao enviar alerta para o Slack.")


def create_tables(**_) -> None:
    _executar_sql("ddl_preco_combustivel.sql")
    logger.info("Tabela final verificada/criada.")


def extract(ds: str, **_) -> str:
    response = requests.get(
        URL_API,
        headers={"Accept": "application/json", "User-Agent": "pipeline-combustivel/1.0"},
        timeout=30,
    )
    logger.info("status=%s content_type=%s", response.status_code,
                response.headers.get("Content-Type"))
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError:
        logger.error("Corpo não-JSON: %r", response.text[:500])
        raise

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    caminho = RAW_DIR / f"{ds}.json"
    caminho.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    logger.info("JSON bruto salvo em %s", caminho)
    return str(caminho)


def transform(caminho_raw: str, ds: str, **_) -> str:
    json_data = json.loads(Path(caminho_raw).read_text(encoding="utf-8"))
    df = transformar_dados(json_data, data_padrao=ds)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    destino = PROCESSED_DIR / f"{ds}.parquet"
    df.to_parquet(destino, index=False)
    logger.info("Parquet salvo em %s (%s linhas)", destino, len(df))
    return str(destino)


def load_staging(caminho_processado: str, **_) -> None:
    df = pd.read_parquet(caminho_processado)
    if df.empty:
        raise ValueError(f"{caminho_processado} está vazio; abortando carga.")
    with _engine().begin() as conn:
        df.to_sql(STAGING_TABLE, conn, if_exists="replace", index=False)
    logger.info("%s linhas carregadas em %s", len(df), STAGING_TABLE)


def load_final(**_) -> None:
    afetadas = _executar_sql("dml_preco_combustivel.sql")
    # No MySQL, ON DUPLICATE KEY UPDATE conta 2 por linha atualizada.
    logger.info("Merge concluído. Linhas afetadas: %s", afetadas)


default_args = {
    "owner": "Isabela",
    "retries": 3,
    "retry_delay": timedelta(minutes=2),
    "on_failure_callback": notificar_falha,
}

with DAG(
    dag_id="pipeline_diario_combustiveis",
    description="Extrai preços da API de combustíveis, trata com Pandas e carrega no MySQL",
    start_date=datetime(2026, 7, 1),
    schedule="0 6 * * *",
    catchup=False,
    default_args=default_args,
    tags=["combustivel", "estudo"],
) as dag:
    t_create_tables = PythonOperator(task_id="create_tables", python_callable=create_tables)

    t_extract = PythonOperator(task_id="extract", python_callable=extract)

    t_transform = PythonOperator(
        task_id="transform",
        python_callable=transform,
        op_kwargs={"caminho_raw": "{{ ti.xcom_pull(task_ids='extract') }}"},
    )

    t_load_staging = PythonOperator(
        task_id="load_staging",
        python_callable=load_staging,
        op_kwargs={"caminho_processado": "{{ ti.xcom_pull(task_ids='transform') }}"},
    )

    t_load_final = PythonOperator(task_id="load_final", python_callable=load_final)

    t_create_tables >> t_extract >> t_transform >> t_load_staging >> t_load_final