"""Etapa 5, item 3 do backlog (parte 1): o raio da vizinhança muda alguma coisa?

A ablação mostrou que a vizinhança de 500 m não acrescenta sinal. Aqui o bloco de vizinhança é recalculado
com outros raios (o resto das 18 variáveis fica igual) e cada versão roda no protocolo de seleção (13 janelas
até o ciclo 48), com logística e floresta. Comparações pareadas: cada raio contra 500 m e contra o modelo
sem vizinhança.

Uso: uv run python modelagem/vizinhanca.py
"""
import json
import sys
from pathlib import Path

import mlflow
import pandas as pd

from avaliacao import (JANELAS, OUT, PROC, SEMENTE, TRACKING, ULTIMO_K_SELECAO, avaliar_janela, comparar, fabricas,
                       sem_teste_final)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "etl"))
import bootstrap as B  # noqa: E402

EXPERIMENTO = "etapa5-raio-vizinhanca"
RAIOS = [250, 500, 1000]
MODELOS = ["logistica", "floresta"]


def main():
    painel = pd.read_csv(PROC / "painel.csv", parse_dates=["dt_coleta"], low_memory=False)
    ovt = pd.read_csv(PROC / "ovitrampas.csv")
    edl = pd.read_csv(PROC / "edl.csv", parse_dates=["dt_instalacao"])
    blocos = json.loads((PROC / "bootstrap_ficha.json").read_text())["features"]
    todas = [f for g in blocos.values() for f in g]
    sem_viz = [f for f in todas if f not in blocos["vizinhanca"]]
    fab = fabricas()
    mlflow.set_tracking_uri(TRACKING)
    mlflow.set_experiment(EXPERIMENTO)

    linhas = []
    for raio in RAIOS:
        df, viz, _ = B.montar(painel, ovt, edl, raio_viz=raio)
        df = sem_teste_final(B.particionar(df))
        confs = [(f"r{raio}", todas)] + ([("sem_vizinhanca", sem_viz)] if raio == 500 else [])
        for conf, feats in confs:
            for modelo in MODELOS:
                rotulo = f"{modelo}|{conf}"
                res = [avaliar_janela(df, feats, rotulo, fab[modelo], k) for k in JANELAS]
                rm = pd.DataFrame(res)
                with mlflow.start_run(run_name=rotulo):
                    mlflow.log_params({"modelo": modelo, "configuracao": conf, "raio_viz_m": raio if conf != "sem_vizinhanca" else 0,
                                       "vizinhos_media": round(sum(map(len, viz)) / len(viz), 1), "n_features": len(feats),
                                       "n_janelas": len(JANELAS), "ultimo_k_selecao": ULTIMO_K_SELECAO, "semente": SEMENTE})
                    for r in res:
                        mlflow.log_metrics({m: r[m] for m in ["acerto_300", "acerto_100", "auc"]}, step=r["k"])
                    mlflow.log_metrics({"acerto_300_mean": rm.acerto_300.mean(), "acerto_300_std": rm.acerto_300.std(),
                                        "auc_mean": rm.auc.mean()})
                linhas += res
                print(f"{rotulo:28s} viz_media={sum(map(len, viz)) / len(viz):5.1f} "
                      f"acerto_300={rm.acerto_300.mean():.4f} auc={rm.auc.mean():.4f}", flush=True)

    res = pd.DataFrame(linhas)
    res.to_csv(OUT / "vizinhanca_raio_janelas.csv", index=False)
    comps = [comparar(res, f"{m}|{base}", f"{m}|r{r}", met) for m in MODELOS for base in ["r500", "sem_vizinhanca"]
             for r in RAIOS if f"r{r}" != base for met in ["acerto_300", "auc"]]
    comp = pd.DataFrame(comps)
    comp.to_csv(OUT / "vizinhanca_raio_comparacoes.csv", index=False)
    with mlflow.start_run(run_name="resumo_raio"):
        mlflow.log_params({"tipo": "raio_vizinhanca", "raios": ",".join(map(str, RAIOS))})
        for f in ["vizinhanca_raio_janelas.csv", "vizinhanca_raio_comparacoes.csv"]:
            mlflow.log_artifact(str(OUT / f))
    print(comp.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
