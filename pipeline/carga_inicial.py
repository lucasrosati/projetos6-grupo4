"""Carga do histórico no banco: cadastro de armadilhas, PEs (sem nome nem endereço) e leituras até um ciclo.

As leituras posteriores a ATE_T chegam depois pelo coletor, via MQTT (é o "dado novo" da demonstração).
Os dois últimos ciclos carregados entram como fechados, para o primeiro ranking ter o que ordenar.
Uso: python -m pipeline.carga_inicial   (ATE_T=55 por padrão)
"""
import os

import pandas as pd
from sqlalchemy import text

from pipeline.comum import RAIZ, criar_esquema, engine

PROC = RAIZ / "data" / "processed"
ATE_T = int(os.environ.get("ATE_T", "55"))
COLS_LEITURA = ["id", "ano", "ciclo", "t", "ds", "dt_coleta", "n_ovos", "obs", "leitura_valida"]
COLS_PE = ["id_pe", "ds", "tipo_pe", "n_edl", "lat", "lon", "x", "y", "coord_ok", "retirada", "dt_instalacao",
           "dt_instalacao_exata"]  # sem nome_pe, secao e bairro (podem identificar o imóvel)


def main():
    eng = engine()
    criar_esquema(eng)
    with eng.begin() as c:
        c.execute(text("TRUNCATE ovitrampa, pe, leitura, ciclo_fechado, ranking, ranking_pe, monitoramento"))
    ovt = pd.read_csv(PROC / "ovitrampas.csv")[["id", "ds", "bairro_oficial", "lat", "lon", "x", "y", "coord_ok"]]
    pe = pd.read_csv(PROC / "edl.csv", parse_dates=["dt_instalacao"])[COLS_PE]
    painel = pd.read_csv(PROC / "painel.csv", parse_dates=["dt_coleta"], low_memory=False)
    hist = painel.loc[painel["t"] <= ATE_T, COLS_LEITURA].assign(origem="carga")
    ovt.to_sql("ovitrampa", eng, if_exists="append", index=False)
    pe.to_sql("pe", eng, if_exists="append", index=False)
    hist.to_sql("leitura", eng, if_exists="append", index=False, chunksize=5000, method="multi")  # 5000 x 10 < 65535 parâmetros
    fech = hist[hist["t"] >= ATE_T - 1].groupby("t")[["ano", "ciclo"]].first().reset_index()
    fech.to_sql("ciclo_fechado", eng, if_exists="append", index=False)
    print(f"{len(ovt)} armadilhas, {len(pe)} PEs, {len(hist)} leituras até t={ATE_T}; fechados: {fech['t'].tolist()}")


if __name__ == "__main__":
    main()
