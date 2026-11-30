"""Gráficos das etapas 3 e 4 (PNG estático, para o relatório e para o MLflow).

Cor por modelo é fixa (a mesma em todos os gráficos) e validada para daltonismo; como três das
cinco cores têm contraste baixo contra o fundo, toda série leva legenda, rótulo direto e
marcador próprio, e os números ficam nos CSVs de resultados/.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import numpy as np  # noqa: E402

COR = {"logistica": "#2a78d6", "floresta": "#eb6834", "gradient_boosting": "#1baf7a", "arvore": "#eda100",
       "persistencia": "#e87ba4"}
MARCA = {"logistica": "o", "floresta": "s", "gradient_boosting": "^", "arvore": "D", "persistencia": "v"}
NOME = {"logistica": "Regressão logística", "floresta": "Floresta aleatória", "gradient_boosting": "Gradient boosting",
        "arvore": "Árvore de decisão", "persistencia": "Persistência (referência)"}
TINTA, TINTA2, GRADE, FUNDO = "#1f1f1e", "#5f5e58", "#e6e5e0", "#fcfcfb"
AZUL = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95"]

plt.rcParams.update({
    "figure.facecolor": FUNDO, "axes.facecolor": FUNDO, "savefig.facecolor": FUNDO, "font.size": 10,
    "axes.edgecolor": GRADE, "axes.labelcolor": TINTA2, "xtick.color": TINTA2, "ytick.color": TINTA2,
    "axes.titlecolor": TINTA, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.grid": True,
    "grid.color": GRADE, "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "legend.labelcolor": TINTA,
})
ORDEM = ["persistencia", "arvore", "logistica", "gradient_boosting", "floresta"]


def br(x, casas=3):
    """Decimal com vírgula (padrão brasileiro, coerente com o milhar com ponto)."""
    return f"{x:.{casas}f}".replace(".", ",")


EIXO_BR = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))


def _acerto_por_janela(res, destino):
    fig, ax = plt.subplots(figsize=(9, 4.8))
    fim = {}
    for m in ORDEM:
        r = res[res["modelo"] == m].sort_values("k")
        ax.plot(r["k"], r["acerto_300"], color=COR[m], lw=2, marker=MARCA[m], ms=6, label=NOME[m])
        fim[m] = (r["k"].iloc[-1], r["acerto_300"].iloc[-1])
    # Rótulo direto só nos extremos de desempenho, para não poluir.
    for m in ["persistencia", "floresta"]:
        x, y = fim[m]
        ax.annotate(NOME[m].split(" (")[0], (x, y), xytext=(6, 0), textcoords="offset points", va="center",
                    color=TINTA, fontsize=9)
    ax.set_title("Acerto nas 300 primeiras, janela a janela")
    ax.set_xlabel("Ciclo de teste (k)")
    ax.set_ylabel("Fração de positivos entre as 300 marcadas")
    ax.set_xlim(res["k"].min() - 1, res["k"].max() + 6)
    ax.yaxis.set_major_formatter(EIXO_BR)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=5, fontsize=8.5)  # fora da área das linhas
    fig.tight_layout()
    fig.savefig(destino, dpi=150)
    plt.close(fig)


def _roc(curvas, destino):
    fig, ax = plt.subplots(figsize=(5.6, 5.4))
    ax.plot([0, 1], [0, 1], color=TINTA2, lw=1, ls="--", label="Acaso")
    for m in ORDEM:
        c = curvas[m]
        auc = np.trapezoid(c["tpr"], c["fpr"])
        ax.plot(c["fpr"], c["tpr"], color=COR[m], lw=2, label=f"{NOME[m]} (AUC {br(auc)})")
    ax.set_title("Curva ROC na partição de validação")
    ax.set_xlabel("Taxa de falsos positivos")
    ax.set_ylabel("Taxa de verdadeiros positivos")
    ax.set_xlim(0, 1), ax.set_ylim(0, 1)
    ax.xaxis.set_major_formatter(EIXO_BR), ax.yaxis.set_major_formatter(EIXO_BR)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(destino, dpi=150)
    plt.close(fig)


def _matrizes(curvas, destino):
    fig, axs = plt.subplots(1, len(ORDEM), figsize=(17, 3.8))
    vmax = max(curvas[m]["matriz"].max() for m in ORDEM)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("azul", AZUL)
    for ax, m in zip(axs, ORDEM):
        mat = curvas[m]["matriz"]
        ax.imshow(mat, cmap=cmap, vmin=0, vmax=vmax)
        for (i, j), v in np.ndenumerate(mat):
            ax.text(j, i, f"{v:,}".replace(",", "."), ha="center", va="center", fontsize=10,
                    color="white" if v > vmax * 0.55 else TINTA)
        prec = mat[1, 1] / max(mat[:, 1].sum(), 1)
        ax.set_title(f"{NOME[m]}\nacerto entre marcadas: {br(prec)}", fontsize=9, loc="center")
        ax.set_xticks([0, 1], ["não marcada", "marcada"])
        ax.set_yticks([0, 1], ["fora do p75", "acima do p75"])
        ax.grid(False)
    fig.suptitle("Matriz de confusão da regra de decisão: marcar as 300 de maior escore em cada ciclo (validação)",
                 x=0.01, ha="left", color=TINTA, fontweight="bold")
    fig.tight_layout()
    fig.savefig(destino, dpi=150)
    plt.close(fig)


def _sobreajuste(res, destino):
    g = res.groupby("modelo")[["auc_treino", "auc"]].mean().reindex(ORDEM)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    y = np.arange(len(g))
    ax.hlines(y, g["auc"], g["auc_treino"], color=GRADE, lw=4)
    ax.plot(g["auc_treino"], y, "o", ms=9, color="#2a78d6", label="AUC no treino")
    ax.plot(g["auc"], y, "s", ms=9, color="#eb6834", label="AUC no teste (média das janelas)")
    for yi, (tr, te) in enumerate(zip(g["auc_treino"], g["auc"])):
        ax.annotate(f"distância {'+' if tr - te >= 0 else '−'}{br(abs(tr - te))}", (max(tr, te), yi),
                    xytext=(10, 0), textcoords="offset points",
                    va="center", color=TINTA2, fontsize=8)
    ax.set_yticks(y, [NOME[m] for m in g.index])
    ax.set_xlabel("AUC")
    ax.set_xlim(0.6, 1.0)
    ax.xaxis.set_major_formatter(EIXO_BR)
    ax.set_title("Treino contra teste: distância grande indica sobreajuste")
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(destino, dpi=150)
    plt.close(fig)


def gerar(res, curvas, pasta):
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    arqs = {"acerto300_por_janela.png": lambda d: _acerto_por_janela(res, d), "roc_validacao.png": lambda d: _roc(curvas, d),
            "matrizes_confusao_validacao.png": lambda d: _matrizes(curvas, d),
            "sobreajuste_auc_treino_teste.png": lambda d: _sobreajuste(res, d)}
    for nome, f in arqs.items():
        f(pasta / nome)
    return [pasta / n for n in arqs]
