"""Etapa 5: chuva e temperatura acrescentam sinal ao ranking?

Variáveis (bloco 'clima', por DS, de data/processed/clima_diario.csv gerado por etl/clima.py):
  chuva_15d, chuva_30d  chuva acumulada nos 15 e 30 dias que terminam na data de coleta da armadilha em t
  temp_15d              temperatura média nos mesmos 15 dias
A janela termina na coleta de t, então só usa o que já se sabe quando a leitura de t chega (sem vazamento).

Hipótese a medir: como o alvo é relativo ao ciclo (acima do p75 do próprio ciclo), um clima que sobe ou desce
para a cidade inteira não muda a ordem das armadilhas. O clima só pode ajudar pela diferença entre DS ou por
interação com o histórico (o que a floresta enxerga e a logística não).

Uso: uv run python modelagem/clima_exp.py
"""
import json

import mlflow
import numpy as np
import pandas as pd

from avaliacao import (JANELAS, OUT, PROC, SEMENTE, TRACKING, ULTIMO_K_SELECAO, avaliar_janela, comparar, fabricas,
                       sem_teste_final)

EXPERIMENTO = "etapa5-clima"
MODELOS = ["logistica", "floresta"]
CLIMA = ["chuva_15d", "chuva_30d", "temp_15d"]


def acumulado(diario, chaves, datas, dias, col, fn="sum"):
    """Soma (ou média) de `col` nos `dias` que terminam em cada data, por DS. diario: ds, data, col."""
    out = np.full(len(datas), np.nan)
    for ds, g in diario.groupby("ds"):
        s = g.set_index("data")[col].sort_index()
        r = s.rolling(f"{dias}D").agg(fn)  # janela (data - dias, data]
        m = (chaves == ds)
        out[m] = r.reindex(datas[m]).to_numpy()
    return out


def com_clima(df, painel, diario):
    """Acrescenta CLIMA a df (id, t, ds). Data de coleta suspeita ou ausente: mediana do ciclo."""
    p = painel[["id", "t", "dt_coleta", "dt_suspeita"]].copy()
    p.loc[p["dt_suspeita"], "dt_coleta"] = pd.NaT
    p["dt_coleta"] = p["dt_coleta"].fillna(p.groupby("t")["dt_coleta"].transform("median"))
    df = df.merge(p[["id", "t", "dt_coleta"]], on=["id", "t"], how="left", validate="1:1")
    datas, chaves = df["dt_coleta"].dt.normalize().to_numpy(), df["ds"].to_numpy()
    df["chuva_15d"] = acumulado(diario, chaves, datas, 15, "chuva_mm")
    df["chuva_30d"] = acumulado(diario, chaves, datas, 30, "chuva_mm")
    df["temp_15d"] = acumulado(diario, chaves, datas, 15, "temp_c", "mean")
    return df


def main():
    df = sem_teste_final(pd.read_csv(PROC / "bootstrap.csv"))
    painel = pd.read_csv(PROC / "painel.csv", usecols=["id", "t", "dt_coleta", "dt_suspeita"], parse_dates=["dt_coleta"])
    diario = pd.read_csv(PROC / "clima_diario.csv", parse_dates=["data"])
    df = com_clima(df, painel, diario)
    assert df[CLIMA].notna().all().all(), "clima ausente em alguma linha"
    feats = [f for g in json.loads((PROC / "bootstrap_ficha.json").read_text())["features"].values() for f in g]
    # Quanto do clima é só do ciclo (igual para a cidade): fração da variância explicada pela média do ciclo.
    entre = {c: float(1 - df.groupby("t")[c].transform(lambda s: s - s.mean()).var() / df[c].var()) for c in CLIMA}
    fab = fabricas()
    mlflow.set_tracking_uri(TRACKING)
    mlflow.set_experiment(EXPERIMENTO)

    linhas = []
    for conf, fs in [("completo", feats), ("completo+clima", feats + CLIMA)]:
        for modelo in MODELOS:
            rotulo = f"{modelo}|{conf}"
            res = [avaliar_janela(df, fs, rotulo, fab[modelo], k) for k in JANELAS]
            rm = pd.DataFrame(res)
            with mlflow.start_run(run_name=rotulo):
                mlflow.log_params({"modelo": modelo, "configuracao": conf, "n_features": len(fs),
                                   "fonte_clima": "Open-Meteo archive, 1 ponto por DS", "n_janelas": len(JANELAS),
                                   "ultimo_k_selecao": ULTIMO_K_SELECAO, "semente": SEMENTE})
                for r in res:
                    mlflow.log_metrics({m: r[m] for m in ["acerto_300", "acerto_100", "auc"]}, step=r["k"])
                mlflow.log_metrics({"acerto_300_mean": rm.acerto_300.mean(), "acerto_300_std": rm.acerto_300.std(),
                                    "auc_mean": rm.auc.mean(), **{f"var_ciclo_{c}": v for c, v in entre.items()}})
            linhas += res
            print(f"{rotulo:28s} acerto_300={rm.acerto_300.mean():.4f} auc={rm.auc.mean():.4f}", flush=True)

    res = pd.DataFrame(linhas)
    res.to_csv(OUT / "clima_janelas.csv", index=False)
    comp = pd.DataFrame([comparar(res, f"{m}|completo", f"{m}|completo+clima", met)
                         for m in MODELOS for met in ["acerto_300", "auc"]])
    comp.to_csv(OUT / "clima_comparacoes.csv", index=False)
    (OUT / "clima_variancia_ciclo.json").write_text(json.dumps(entre, indent=2))
    with mlflow.start_run(run_name="resumo_clima"):
        mlflow.log_params({"tipo": "clima", "variaveis": ",".join(CLIMA)})
        for f in ["clima_janelas.csv", "clima_comparacoes.csv", "clima_variancia_ciclo.json"]:
            mlflow.log_artifact(str(OUT / f))
    print("fração da variância do clima explicada pelo ciclo:", {c: round(v, 3) for c, v in entre.items()})
    print(comp.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
