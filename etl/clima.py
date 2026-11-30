"""Chuva e temperatura diárias por Distrito Sanitário (Open-Meteo, reanálise histórica, sem chave).

Um ponto por DS (centroide das ovitrampas com coordenada válida). A reanálise tem grade de ~10 km, então
o Recife inteiro cai em poucas células: a variação entre DS é pequena e a maior parte do sinal é temporal.
Saída: data/processed/clima_diario.csv (ds, data, chuva_mm, temp_c). Não tem dado pessoal.
Uso: uv run python etl/clima.py   (precisa de rede)
"""
import json
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

PROC = Path("data/processed")
URL = "https://archive-api.open-meteo.com/v1/archive"
INICIO = "2023-11-01"  # 60 dias antes do 1º ciclo, para as janelas de 30 dias


def baixar(lat, lon, inicio, fim):
    q = urllib.parse.urlencode({"latitude": round(lat, 4), "longitude": round(lon, 4), "start_date": inicio,
                                "end_date": fim, "daily": "precipitation_sum,temperature_2m_mean",
                                "timezone": "America/Recife"})
    with urllib.request.urlopen(f"{URL}?{q}", timeout=60) as r:
        d = json.load(r)["daily"]
    return pd.DataFrame({"data": pd.to_datetime(d["time"]), "chuva_mm": d["precipitation_sum"],
                         "temp_c": d["temperature_2m_mean"]})


def main():
    ovt = pd.read_csv(PROC / "ovitrampas.csv")
    painel = pd.read_csv(PROC / "painel.csv", usecols=["dt_coleta", "dt_suspeita"], parse_dates=["dt_coleta"])
    fim = painel.loc[~painel["dt_suspeita"], "dt_coleta"].max().strftime("%Y-%m-%d")  # há datas como 5625-12-01
    cent = ovt[ovt["coord_ok"]].groupby("ds")[["lat", "lon"]].mean()
    partes = [baixar(r.lat, r.lon, INICIO, fim).assign(ds=ds) for ds, r in cent.iterrows()]
    clima = pd.concat(partes, ignore_index=True)[["ds", "data", "chuva_mm", "temp_c"]]
    clima.to_csv(PROC / "clima_diario.csv", index=False)
    print(cent.round(4).to_string())
    print(clima.groupby("ds").agg(dias=("data", "size"), nulos_chuva=("chuva_mm", lambda s: s.isna().sum()),
                                  chuva_ano_mm=("chuva_mm", lambda s: s.sum() / (len(s) / 365.25)),
                                  temp_media=("temp_c", "mean")).round(1).to_string())


if __name__ == "__main__":
    main()
