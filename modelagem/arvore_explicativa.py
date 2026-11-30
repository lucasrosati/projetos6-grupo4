"""Árvore explicativa da floresta (feedback de 10/11: a árvore explica melhor).

A árvore de decisão perde da logística em 12 de 13 janelas como modelo; aqui ela não prevê nada; ela imita
o escore da floresta de produção (modelo substituto). Uma árvore de regressão de profundidade 3 é ajustada ao
escore da floresta nas linhas de treino (t <= 48) e a fidelidade é o R² entre as duas nas mesmas linhas.
Saídas: resultados/graficos/arvore_explicativa.png e resultados/arvore_explicativa.json.
Uso: uv run python modelagem/arvore_explicativa.py
"""
import json

import matplotlib
import matplotlib.text
import pandas as pd
from sklearn.tree import DecisionTreeRegressor, export_text, plot_tree

from avaliacao import OUT, PROC, SEMENTE, ULTIMO_K_SELECAO, fabricas

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PROFUNDIDADE = 3
NOMES = {"pct_t": "percentil agora", "pct_media4": "média 4 ciclos", "pct_max4": "máximo 4 ciclos",
         "pct_lag1": "percentil no ciclo anterior", "pct_lag2": "percentil 2 ciclos atrás", "log_ovos_t": "log dos ovos agora",
         "n_leituras": "nº de leituras", "viz_pct_media": "média dos vizinhos", "ciclo_ano": "ciclo do ano"}


def main():
    df = pd.read_csv(PROC / "bootstrap.csv")
    feats = [f for g in json.loads((PROC / "bootstrap_ficha.json").read_text())["features"].values() for f in g]
    treino = df[df["t"] <= ULTIMO_K_SELECAO]
    floresta = fabricas()["floresta"]().fit(treino[feats], treino["y"])
    escore = floresta.predict_proba(treino[feats])[:, 1]
    X = treino[feats].fillna(treino[feats].median())
    arv = DecisionTreeRegressor(max_depth=PROFUNDIDADE, min_samples_leaf=500, random_state=SEMENTE).fit(X, escore)
    fid = float(arv.score(X, escore))
    nomes = [NOMES.get(f, f) for f in feats]

    fig, ax = plt.subplots(figsize=(12, 6.2))
    plot_tree(arv, feature_names=nomes, filled=True, impurity=False, proportion=True, rounded=True, precision=2,
              fontsize=11, ax=ax, label="root")
    for txt in [c for c in ax.get_children() if isinstance(c, matplotlib.text.Text)]:  # ramos em português
        txt.set_text({"True": "sim", "False": "não"}.get(txt.get_text().strip(), txt.get_text()))
    ax.set_title(f"Árvore de 3 níveis que imita o escore da floresta (R² = {fid:.2f}).\n'média 4 ciclos' = média do "
                 "percentil da armadilha nos últimos 4 ciclos; 'value' = risco médio previsto", fontsize=10)
    fig.tight_layout()
    (OUT / "graficos").mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "graficos" / "arvore_explicativa.png", dpi=150)
    regras = export_text(arv, feature_names=nomes, decimals=2)
    (OUT / "arvore_explicativa.json").write_text(json.dumps(
        {"profundidade": PROFUNDIDADE, "fidelidade_r2": fid, "linhas": len(treino), "regras": regras},
        ensure_ascii=False, indent=2))
    print(f"fidelidade R² = {fid:.3f}\n{regras}")


if __name__ == "__main__":
    main()
