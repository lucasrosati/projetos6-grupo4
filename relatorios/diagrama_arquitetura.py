"""Diagrama da arquitetura da etapa 6 (pedido no feedback de 10/11), no estilo do exemplo do AVD:
fronteira tracejada do Docker Compose, um bloco por serviço com tecnologia e porta, setas rotuladas com o dado.
Saída: relatorios/figuras/arquitetura.png. Uso: uv run python relatorios/diagrama_arquitetura.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

SAIDA = Path(__file__).parent / "figuras" / "arquitetura.png"
TERRA, LARANJA, CREME, AREIA, TINTA, CINZA = "#B55510", "#E88B4C", "#FFEBDA", "#FAD29E", "#2B2118", "#6B5E55"
W, H = 3.4, 1.3
C0, C1, C2, C3, C4 = 1.9, 6.6, 11.3, 16.0, 20.6  # colunas

# nome: (x, y, título, tecnologia, porta, cor de fundo)
BLOCOS = {
    "planilhas": (C0, 7.9, "Planilhas GEVACZ", "Excel por DS, 2024 a 2026", None, "white"),
    "etl": (C0, 6.1, "ETL", "consolida.py\nbootstrap.py", None, "white"),
    "exp": (C0, 4.2, "Experimentos", "13 janelas, ablação,\nOptuna, teste final", None, "white"),
    "campo": (C0, 1.6, "Campo e lab.", "simulado: o coletor relê\npainel.csv do ETL", None, "white"),
    "carga": (C1, 7.9, "Carga inicial", "carga_inicial.py", None, CREME),
    "treino": (C1, 6.0, "Treino", "treino.py (floresta)", None, CREME),
    "mlflow": (C1, 4.2, "MLflow", "registro, alias\nchampion", "5001", AREIA),
    "coletor": (C1, 1.6, "Coletor simulado", "Python + paho-mqtt", None, CREME),
    "airflow": (C2, 7.9, "Airflow 3", "ovitrampa_ciclo\novitrampa_treino", "8081", AREIA),
    "postgres": (C2, 4.2, "PostgreSQL 16", "leitura, ranking,\nranking_pe, monitoramento", "5435", AREIA),
    "mosquitto": (C2, 1.6, "Mosquitto", "broker MQTT", "1883", AREIA),
    "assinante": (C3, 1.6, "Assinante", "MQTT -> banco", None, CREME),
    "painel": (C3, 7.9, "Streamlit", "ranking, mapa, PEs,\nmonitoramento", "8501", AREIA),
    "api": (C3, 4.2, "FastAPI", "só leitura: /ranking,\n/pe, /monitoramento", "8000", AREIA),
    "gestor": (C4, 7.9, "Gestor GEVACZ", "onde instalar EDLs", None, "white"),
}

# (origem, destino, rótulo, curvatura, posição do rótulo na seta (0 a 1), deslocamento x, deslocamento y)
SETAS = [
    ("planilhas", "etl", "planilhas brutas", 0, 0.5, 0, 0),
    ("etl", "exp", "bootstrap.csv", 0, 0.5, 0, 0),
    ("etl", "carga", "CSV processados", 0, 0.5, 0, 0),
    ("exp", "treino", "escolha:\nfloresta", -0.25, 0.3, -0.1, -0.05),
    ("campo", "coletor", "1 leitura\npor vez", 0, 0.5, 0, 0),
    ("coletor", "mosquitto", "publica ovitrampa/<DS>/<id>\nJSON, QoS 1", 0, 0.5, 0, 1.0),
    ("mosquitto", "assinante", "assina ovitrampa/#", 0, 0.5, 0.6, 0.95),
    ("assinante", "postgres", "grava (id, ano, ciclo)", 0, 0.5, 0.2, 0),
    ("carga", "postgres", "histórico\naté t=55", 0, 0.25, 0.15, 0),
    ("postgres", "treino", "linhas com\nrótulo", 0, 0.3, 0, 0.15),
    ("treino", "mlflow", "registra\n@champion", 0, 0.5, -0.45, 0),
    ("mlflow", "airflow", "carrega champion", 0.35, 0.5, 0, 0),
    ("airflow", "postgres", "lê leituras, grava\nranking e monitoramento", 0, 0.5, 0, 0),
    ("postgres", "api", "SELECT", 0, 0.5, 0, 0),
    ("api", "painel", "HTTP / JSON", 0, 0.5, 0, 0),
    ("painel", "gestor", "lista", 0, 0.5, 0, 0.3),
]


def borda(a, b):
    """Ponto na borda do bloco a, na direção do bloco b."""
    (xa, ya), (xb, yb) = a[:2], b[:2]
    dx, dy = xb - xa, yb - ya
    s = min((W / 2) / abs(dx) if dx else 1e9, (H / 2) / abs(dy) if dy else 1e9)
    return xa + dx * s, ya + dy * s


def main():
    fig, ax = plt.subplots(figsize=(17.5, 8.1))
    ax.set_xlim(0, 22.5)
    ax.set_ylim(-0.3, 9.8)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((4.05, 0.55), 14.25, 8.15, boxstyle="round,pad=0.1,rounding_size=0.4", fill=False,
                                ls=(0, (8, 6)), lw=1.6, ec=TINTA))
    ax.text(4.2, 8.95, "docker compose up  (infra/docker-compose.yml)", fontsize=14, color=TINTA, weight="bold")
    ax.text(0.2, 8.95, "Fora do Compose", fontsize=14, color=CINZA, weight="bold")
    ax.text(18.95, 8.95, "Usuário", fontsize=14, color=CINZA, weight="bold")

    for nome, (x, y, tit, tec, porta, cor) in BLOCOS.items():
        externo = cor == "white"
        ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H, boxstyle="round,pad=0.02,rounding_size=0.15",
                                    fc=cor, ec=CINZA if externo else TERRA, lw=1.3, ls="--" if externo else "-"))
        ax.text(x, y + 0.27, tit, ha="center", va="center", fontsize=13, weight="bold", color=TINTA)
        ax.text(x, y - 0.24, tec, ha="center", va="center", fontsize=10.3, color=CINZA, linespacing=1.15)
        if porta:
            ax.text(x + W / 2 - 0.12, y + H / 2 + 0.06, f":{porta}", ha="right", va="bottom", fontsize=10.5,
                    color="white", weight="bold", bbox=dict(boxstyle="round,pad=0.18", fc=TERRA, ec="none"))

    for a, b, rot, curva, f, dx, dy in SETAS:
        A, B = BLOCOS[a], BLOCOS[b]
        p, q = borda(A, B), borda(B, A)
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=16, lw=1.5, color=LARANJA, ls=(0, (5, 3)),
                                     connectionstyle=f"arc3,rad={curva}", shrinkA=2, shrinkB=2))
        mx, my = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
        if curva:
            mx, my = mx + curva * (q[1] - p[1]) * 0.5, my - curva * (q[0] - p[0]) * 0.5
        ax.text(mx + dx, my + dy, rot, ha="center", va="center", fontsize=10.5, color=TINTA, linespacing=1.1,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.92))

    ax.text(0.2, -0.1, "Dado novo: campo -> coletor -> MQTT -> assinante -> banco -> Airflow (modelo do MLflow) -> "
            "ranking -> API -> painel. O MQTT é o único elo entre a coleta e o modelo; a FastAPI só serve o painel.",
            fontsize=10.5, color=CINZA)
    SAIDA.parent.mkdir(exist_ok=True)
    fig.savefig(SAIDA, dpi=160, bbox_inches="tight", facecolor="white")
    print(SAIDA)


if __name__ == "__main__":
    main()
