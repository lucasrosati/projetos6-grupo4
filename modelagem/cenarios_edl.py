"""Simulação da data de instalação das EDLs (orientação de 09/11/2026).

A planilha da GEVACZ não traz a data de instalação de boa parte dos PEs. O orientador indicou: usar a data da
primeira contagem como data de instalação, marcar essas datas com uma flag de imprecisão e tratar a escolha
como um processo de simulação. Aqui cada hipótese de data vira um cenário (etl/bootstrap.py, CENARIOS_EDL):
o bootstrap é remontado com ela e roda no protocolo de seleção (13 janelas até o ciclo 48), com logística e
floresta. Um cenário a mais usa a flag como variável do modelo (edl_frac_imprecisa).

Pergunta medida: as conclusões mudam conforme a data que se supõe? Comparações pareadas contra o cenário
adotado (primeira_contagem). Também se reporta a AUC separada entre as linhas com e sem EDL de data imprecisa
a até 500 m, no cenário adotado.

Uso: uv run python modelagem/cenarios_edl.py
"""
import json
import sys
from pathlib import Path

import mlflow
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from avaliacao import (JANELAS, OUT, PROC, SEMENTE, TRACKING, ULTIMO_K_SELECAO, acerto_topo, ajustar_e_pontuar,
                       comparar, fabricas, janela, sem_teste_final)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "etl"))
import bootstrap as B  # noqa: E402

EXPERIMENTO = "etapa5-cenarios-edl"
MODELOS = ["logistica", "floresta"]
ADOTADO = "primeira_contagem"
FLAG = "edl_frac_imprecisa"


def auc_ou_nan(y, s):
    return float(roc_auc_score(y, s)) if len(np.unique(y)) == 2 else float("nan")


def main():
    painel = pd.read_csv(PROC / "painel.csv", parse_dates=["dt_coleta"], low_memory=False)
    ovt = pd.read_csv(PROC / "ovitrampas.csv")
    edl = pd.read_csv(PROC / "edl.csv", parse_dates=["dt_instalacao"])
    feats = [f for g in json.loads((PROC / "bootstrap_ficha.json").read_text())["features"].values() for f in g]
    fab = fabricas()
    mlflow.set_tracking_uri(TRACKING)
    mlflow.set_experiment(EXPERIMENTO)

    linhas, resumo_pe = [], []
    for cen in B.CENARIOS_EDL:
        df, _, inst = B.montar(painel, ovt, edl, cenario_edl=cen)
        df = sem_teste_final(B.particionar(df))
        resumo_pe.append({"cenario": cen, "pe_ativos_ate_k48": int((inst["t_ativo"] <= JANELAS[-1]).sum()),
                          "pe_nunca_ativos": int(inst["t_ativo"].isna().sum()),
                          "edl_n500_media_selecao": float(df["edl_n500"].mean())})
        confs = [(cen, feats)] + ([(f"{cen}+flag", feats + [FLAG])] if cen == ADOTADO else [])
        for conf, fs in confs:
            for modelo in MODELOS:
                rotulo = f"{modelo}|{conf}"
                res = []
                for k in JANELAS:
                    treino, teste = janela(df, k)
                    _, _, s = ajustar_e_pontuar(treino, teste, fs, fab[modelo])
                    y, imp = teste["y"].to_numpy(), teste[FLAG].to_numpy() > 0
                    res.append({"modelo": rotulo, "k": k, "acerto_300": acerto_topo(y, s, 300),
                                "acerto_100": acerto_topo(y, s, 100), "auc": float(roc_auc_score(y, s)),
                                "auc_com_imprecisa": auc_ou_nan(y[imp], s[imp]),
                                "auc_sem_imprecisa": auc_ou_nan(y[~imp], s[~imp]), "frac_linhas_imprecisa": imp.mean()})
                rm = pd.DataFrame(res)
                with mlflow.start_run(run_name=rotulo):
                    mlflow.log_params({"modelo": modelo, "cenario_edl": cen, "flag_como_variavel": conf.endswith("+flag"),
                                       "n_features": len(fs), "n_janelas": len(JANELAS),
                                       "ultimo_k_selecao": ULTIMO_K_SELECAO, "semente": SEMENTE})
                    for r in res:
                        mlflow.log_metrics({m: r[m] for m in ["acerto_300", "acerto_100", "auc"]}, step=r["k"])
                    mlflow.log_metrics({f"{m}_mean": float(rm[m].mean()) for m in
                                        ["acerto_300", "acerto_100", "auc", "auc_com_imprecisa", "auc_sem_imprecisa"]})
                linhas += res
                print(f"{rotulo:38s} acerto_300={rm.acerto_300.mean():.4f} auc={rm.auc.mean():.4f} "
                      f"auc_imprecisa={rm.auc_com_imprecisa.mean():.4f} auc_precisa={rm.auc_sem_imprecisa.mean():.4f}",
                      flush=True)

    res = pd.DataFrame(linhas)
    res.to_csv(OUT / "cenarios_edl_janelas.csv", index=False)
    pd.DataFrame(resumo_pe).to_csv(OUT / "cenarios_edl_pe.csv", index=False)
    alvos = [c for c in res["modelo"].str.split("|").str[1].unique() if c != ADOTADO]
    comp = pd.DataFrame([comparar(res, f"{m}|{ADOTADO}", f"{m}|{c}", met)
                         for m in MODELOS for c in alvos for met in ["acerto_300", "auc"]])
    comp.to_csv(OUT / "cenarios_edl_comparacoes.csv", index=False)
    with mlflow.start_run(run_name="resumo_cenarios_edl"):
        mlflow.log_params({"tipo": "cenarios_data_instalacao_edl", "adotado": ADOTADO,
                           "cenarios": ",".join(B.CENARIOS_EDL)})
        for f in ["cenarios_edl_janelas.csv", "cenarios_edl_pe.csv", "cenarios_edl_comparacoes.csv"]:
            mlflow.log_artifact(str(OUT / f))
    print(pd.DataFrame(resumo_pe).to_string(index=False))
    print(comp.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
