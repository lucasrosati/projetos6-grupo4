"""Etapa 5, item 3 (parte 2): a vizinhança ajuda onde a armadilha tem pouco histórico próprio?

Hipótese do AC: quando a armadilha tem poucas leituras, os vizinhos poderiam suprir o que falta. Para cada
janela de seleção, logística e floresta são treinadas com e sem o bloco de vizinhança e as previsões das
linhas com histórico curto (n_leituras <= CORTE) são juntadas entre as 13 janelas, porque são poucas por
janela. Mede-se a AUC nesse conjunto e, para comparação, nas linhas com histórico longo.

Limite conhecido: as armadilhas novas da rede entraram em 2026, quase todas depois do ciclo 48, então o
conjunto de histórico curto nas janelas de seleção é pequeno. O teste com volume são os ciclos novos de 2026.
Uso: uv run python modelagem/historico_curto.py
"""
import json

import mlflow
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from avaliacao import JANELAS, OUT, PROC, SEMENTE, TRACKING, ULTIMO_K_SELECAO, ajustar_e_pontuar, fabricas, janela, sem_teste_final

EXPERIMENTO = "etapa5-historico-curto"
MODELOS = ["logistica", "floresta"]
CORTES = [6, 10]
N_BOOT = 1000


def main():
    df = sem_teste_final(pd.read_csv(PROC / "bootstrap.csv"))
    blocos = json.loads((PROC / "bootstrap_ficha.json").read_text())["features"]
    todas = [f for g in blocos.values() for f in g]
    confs = {"completo": todas, "sem_vizinhanca": [f for f in todas if f not in blocos["vizinhanca"]]}
    fab = fabricas()
    prev = []
    for k in JANELAS:
        treino, teste = janela(df, k)
        base = teste[["id", "t", "y", "n_leituras"]].copy()
        for m in MODELOS:
            for c, fs in confs.items():
                base[f"{m}|{c}"] = ajustar_e_pontuar(treino, teste, fs, fab[m])[2]
        prev.append(base)
    prev = pd.concat(prev, ignore_index=True)

    rng = np.random.default_rng(SEMENTE)
    linhas = []
    for corte in CORTES:
        for estrato, sub in [("curto", prev[prev["n_leituras"] <= corte]), ("longo", prev[prev["n_leituras"] > corte])]:
            y = sub["y"].to_numpy()
            idx_boot = [rng.integers(0, len(sub), len(sub)) for _ in range(N_BOOT)]
            for m in MODELOS:
                a, b = sub[f"{m}|completo"].to_numpy(), sub[f"{m}|sem_vizinhanca"].to_numpy()
                dif = [roc_auc_score(y[i], a[i]) - roc_auc_score(y[i], b[i]) for i in idx_boot
                       if len(np.unique(y[i])) == 2] if estrato == "curto" else []
                linhas.append({"corte": corte, "estrato": estrato, "modelo": m, "linhas": len(sub),
                               "positivos": int(y.sum()), "auc_completo": roc_auc_score(y, a),
                               "auc_sem_vizinhanca": roc_auc_score(y, b),
                               "dif_auc": roc_auc_score(y, a) - roc_auc_score(y, b),
                               "dif_ic95_inf": float(np.percentile(dif, 2.5)) if dif else np.nan,
                               "dif_ic95_sup": float(np.percentile(dif, 97.5)) if dif else np.nan})
    res = pd.DataFrame(linhas)
    res.to_csv(OUT / "historico_curto.csv", index=False)
    mlflow.set_tracking_uri(TRACKING)
    mlflow.set_experiment(EXPERIMENTO)
    with mlflow.start_run(run_name="historico_curto"):
        mlflow.log_params({"cortes": ",".join(map(str, CORTES)), "n_janelas": len(JANELAS), "n_boot": N_BOOT,
                           "ultimo_k_selecao": ULTIMO_K_SELECAO, "semente": SEMENTE,
                           "ic": "bootstrap de linhas (ignora a dependência entre linhas da mesma armadilha)"})
        mlflow.log_artifact(str(OUT / "historico_curto.csv"))
    print(res.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
