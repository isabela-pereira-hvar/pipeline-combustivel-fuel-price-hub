from __future__ import annotations

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def _para_float(serie: pd.Series) -> pd.Series:
    return pd.to_numeric(
        serie.astype("string").str.strip().str.replace(",", ".", regex=False),
        errors="coerce",
    )


def transformar_dados(json_data: dict, data_padrao: str | None = None) -> pd.DataFrame:
    precos = json_data["precos"]

    df = pd.DataFrame({
        "preco_gasolina": pd.Series(precos["gasolina"]),
        "preco_diesel": pd.Series(precos["diesel"]),
    })
    df.index.name = "estado"
    df = df.reset_index()

    df["estado"] = df["estado"].str.strip().str.upper()
    for coluna in ("preco_gasolina", "preco_diesel"):
        df[coluna] = _para_float(df[coluna])

    invalidos = df[df[["preco_gasolina", "preco_diesel"]].isna().all(axis=1)]
    if not invalidos.empty:
        logger.warning("Descartando %s linhas sem preço: %s", len(invalidos), list(invalidos["estado"]))
    df = df.drop(invalidos.index)

    df["data_coleta"] = pd.to_datetime(json_data.get("data_coleta") or data_padrao)

    if df.empty:
        raise ValueError("Transformação gerou 0 linhas; verifique o formato do JSON de origem.")

    logger.info("Transformação concluída. %s linhas", len(df))
    return df.reset_index(drop=True)