"""Regra simples sem treino: escore = média do percentil da armadilha nos últimos 4 ciclos (pct_media4).

A árvore explicativa mostrou que a floresta é quase só essa variável (R² 0,90). Aqui ela é medida nas mesmas
13 janelas de seleção, como mais uma referência ao lado da persistência; não usa o teste final.
Uso: uv run python modelagem/regra_simples.py
"""
import pandas as pd
from sklearn.metrics import roc_auc_score

from avaliacao import JANELAS, OUT, PROC, acerto_topo, comparar, sem_teste_final


def main():
    df = sem_teste_final(pd.read_csv(PROC / "bootstrap.csv"))
    linhas = []
    for k in JANELAS:
        t = df[df["t"] == k]
        s = t["pct_media4"].fillna(t["pct_t"]).to_numpy()
        linhas.append({"modelo": "media4", "k": k, "acerto_300": acerto_topo(t["y"], s, 300),
                       "acerto_100": acerto_topo(t["y"], s, 100), "auc": float(roc_auc_score(t["y"], s))})
    res = pd.concat([pd.DataFrame(linhas), pd.read_csv(OUT / "etapas3_4_janelas.csv")], ignore_index=True)
    res[res.modelo == "media4"].to_csv(OUT / "regra_simples_janelas.csv", index=False)
    comp = pd.DataFrame([comparar(res, "media4", m) for m in ["floresta", "logistica"]] +
                        [comparar(res, "persistencia", "media4")])
    comp.to_csv(OUT / "regra_simples_comparacoes.csv", index=False)
    print(res.groupby("modelo")[["acerto_300", "auc"]].mean().round(4).to_string())
    print(comp.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
