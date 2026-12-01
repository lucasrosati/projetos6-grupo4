"""Figuras dos documentos de 16/11: teste final por ciclo, esquema das janelas temporais e linha do tempo.

Números lidos de resultados/; a linha do tempo usa as datas registradas no CLAUDE.md.
Paleta validada (dataviz): terracota #B55510 = floresta, azul #2F6DB5 = persistência (também tracejada).
Uso: uv run python relatorios/figuras_sprint.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

RES, FIG = Path("resultados"), Path(__file__).parent / "figuras"
TERRA, AZUL, TINTA, CINZA, GRADE, CREME, AREIA = "#B55510", "#2F6DB5", "#0b0b0b", "#52514e", "#e6e5e0", "#FFEBDA", "#FAD29E"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRADE, "axes.labelcolor": CINZA, "xtick.color": CINZA,
                     "ytick.color": CINZA, "axes.spines.top": False, "axes.spines.right": False})


def teste_final():
    c = pd.read_csv(RES / "teste_final_ciclos.csv")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for m, cor, ls, nome in [("floresta", TERRA, "-", "Floresta (produção)"), ("persistencia", AZUL, "--", "Persistência")]:
        g = c[c.modelo == m]
        ax.plot(g.k, g.acerto_300, color=cor, ls=ls, lw=2, marker="o", ms=6, label=nome)
        ax.annotate(nome, (g.k.iloc[-1], g.acerto_300.iloc[-1]), xytext=(8, 0), textcoords="offset points",
                    color=TINTA, va="center", fontsize=9)
    acaso = c[c.modelo == "floresta"].taxa_pos.mean()
    ax.axhline(acaso, color=CINZA, lw=1, ls=":")
    ax.text(50, acaso + 0.01, f"ao acaso ({acaso:.2f})".replace(".", ","), color=CINZA, fontsize=8.5)
    ax.set_ylim(0.15, 0.65)
    ax.set_xlim(49.6, 58.6)
    ax.set_xlabel("ciclo t do teste final (o rótulo é o ciclo t+2)")
    ax.set_ylabel("acerto nas 300")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.1f}".replace(".", ","))
    ax.grid(axis="y", color=GRADE, lw=0.6)
    ax.legend(frameon=False, loc="lower left", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG / "teste_final_ciclos.png", dpi=170)


def janelas():
    fig, ax = plt.subplots(figsize=(9, 3.4))
    exemplos = [24, 30, 36, 42, 48]
    for i, k in enumerate(exemplos):
        y = len(exemplos) - i
        ax.add_patch(Rectangle((0, y - 0.32), k - 1, 0.64, fc=AREIA, ec="none"))
        ax.add_patch(Rectangle((k - 1, y - 0.32), 2, 0.64, fc="white", ec=CINZA, hatch="///", lw=0.6))
        ax.add_patch(Rectangle((k + 1, y - 0.32), 1, 0.64, fc=TERRA, ec="none"))
        ax.text(-0.8, y, f"janela k={k}", ha="right", va="center", fontsize=9, color=TINTA)
    ax.add_patch(Rectangle((51, 0.4), 8, len(exemplos) + 0.2, fc=AZUL, alpha=0.12, ec=AZUL, lw=1))
    ax.text(55, len(exemplos) + 0.85, "teste final\nciclos 50 a 57\n(medido 1 vez)", ha="center", fontsize=8.5, color=AZUL)
    for x, cor, rot in [(2, AREIA, "treino: tudo até k-2"), (17, "white", "lacuna de 2 ciclos"), (32, TERRA, "teste: ciclo k")]:
        ax.add_patch(Rectangle((x, -0.75), 1.6, 0.45, fc=cor, ec=CINZA if cor == "white" else "none",
                               hatch="///" if cor == "white" else None, lw=0.6))
        ax.text(x + 2.1, -0.52, rot, va="center", fontsize=8.5, color=TINTA)
    ax.set_xlim(-9, 60)
    ax.set_ylim(-1, len(exemplos) + 1.8)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xticks([1, 13, 25, 37, 49, 59], ["0", "12", "24", "36", "48", "58"])
    ax.set_xlabel("ciclo (t), 2024 a 2026")
    fig.tight_layout()
    fig.savefig(FIG / "janelas_temporais.png", dpi=170)


MARCOS = [("ago", "Tema: autômato celular\naplicado a epidemias"),
          ("set", "Imersão com Jones:\ncaso notificado mede atraso"),
          ("22/09", "Pivô: casos ->\novos nas ovitrampas"),
          ("13/10", "Dados da GEVACZ\nrecebidos"),
          ("20/10", "4 modelos comparados\n(versão da Letícia)"),
          ("27/10", "ETL refeito, 13 janelas,\nteste final congelado"),
          ("03/11", "Ranking de PEs\ne raio da vizinhança"),
          ("09/11", "Datas das EDLs, ano errado\ncorrigido, Optuna, clima"),
          ("16/11", "Teste final medido,\npipeline Docker no ar")]


def linha_do_tempo():
    fig, ax = plt.subplots(figsize=(11, 2.9))
    ax.axhline(0, color=CINZA, lw=1.2)
    for i, (data, txt) in enumerate(MARCOS):
        cima = i % 2 == 0
        ax.plot(i, 0, "o", ms=9, color=TERRA if i >= 5 else AZUL, mec="white", mew=2)
        ax.text(i, 0.28 if cima else -0.28, data, ha="center", va="bottom" if cima else "top", fontsize=9.5,
                weight="bold", color=TINTA)
        ax.text(i, 0.62 if cima else -0.62, txt, ha="center", va="bottom" if cima else "top", fontsize=8.3, color=CINZA)
    ax.text(-0.4, -1.55, "azul: ideia e dados (até 20/10)   ·   terracota: refeito e medido neste repositório (desde 27/10)",
            fontsize=8.3, color=CINZA)
    ax.set_xlim(-0.6, len(MARCOS) - 0.4)
    ax.set_ylim(-1.7, 1.6)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(FIG / "linha_do_tempo.png", dpi=170)


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    teste_final()
    janelas()
    linha_do_tempo()
    print("ok")
