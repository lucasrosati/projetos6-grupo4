"""Medição única no teste final congelado (linhas t de 50 a 57, rótulos nos ciclos 52 a 59).

Congelado em 16/11/2026, antes de olhar qualquer número do teste:
  - modelos: persistência, logística (padrão e com o C do Optuna), árvore, floresta e gradient boosting,
    com os hiperparâmetros de fabricas() (o Optuna não abriu vantagem para floresta nem gradient boosting);
  - modelo de produção: floresta, escolhido nas 13 janelas de seleção (média mais alta num empate técnico).
    Nada daqui muda essa escolha; o teste só mede quanto o protocolo prometeu e quanto se cumpre;
  - treino: todas as linhas com t <= 48 (o rótulo da última, ciclo 50, já é conhecido quando o teste começa);
  - métricas por ciclo k = 50..57: acerto nas 300 e nas 100, AUC; ranking de PEs (acerto nos 20 e nos 50).

A regra do CLAUDE.md permite uma única medição. O script grava resultados/teste_final.json e se recusa a rodar
de novo se o arquivo existir. Uso: uv run python modelagem/teste_final.py
"""
import json
import sys
from datetime import date

import mlflow
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from avaliacao import OUT, PROC, SEMENTE, TOPOS, TRACKING, ULTIMO_K_SELECAO, acerto_topo, ajustar_e_pontuar, fabricas
from pe import REF_EDL, agregar, incidencia, metricas_pe

EXPERIMENTO = "teste-final"
SAIDA = OUT / "teste_final.json"
PRODUCAO = "floresta"
C_OPTUNA = 0.0010286911464514252  # resultados/otimizacao_melhores.json
MODELOS_PE = ["persistencia", "logistica", "floresta"]


def modelos():
    fab = fabricas()
    fab["logistica_c_optuna"] = lambda: fabricas()["logistica"]().set_params(logisticregression__C=C_OPTUNA)
    return fab


def separar(df):
    """Treino até ULTIMO_K_SELECAO, teste = partição 'teste'. Falha se as duas se tocarem."""
    treino, teste = df[df["t"] <= ULTIMO_K_SELECAO], df[df["particao"] == "teste"]
    assert treino["t"].max() + 2 <= teste["t"].min(), "rótulo do treino cai dentro do teste"
    return treino, teste


def main():
    if SAIDA.exists():
        sys.exit(f"{SAIDA} já existe: o teste final é medido uma única vez (ver CLAUDE.md)")
    df = pd.read_csv(PROC / "bootstrap.csv")
    feats = [f for g in json.loads((PROC / "bootstrap_ficha.json").read_text())["features"].values() for f in g]
    treino, teste = separar(df)
    ks = sorted(teste["t"].unique())

    edl, ovt = pd.read_csv(PROC / "edl.csv"), pd.read_csv(PROC / "ovitrampas.csv").set_index("id")
    pe = edl[edl["coord_ok"] & ~edl["retirada"]].reset_index(drop=True)
    pe = pe.merge(pd.read_csv(PROC / "edl_instalacao.csv"), on="id_pe", how="left", validate="1:1")
    ids = sorted(df["id"].unique())
    inc_por_id = dict(zip(ids, incidencia(pe[["x", "y"]].to_numpy(), ovt.loc[ids, ["x", "y"]].to_numpy()).T))

    linhas, linhas_pe, escores = [], [], {}
    for nome, fab in modelos().items():
        _, escore_tr, escores[nome] = ajustar_e_pontuar(treino, teste, feats, fab)
        auc_tr = float(roc_auc_score(treino["y"], escore_tr))
        for k in ks:
            m = (teste["t"] == k).to_numpy()
            y = teste.loc[m, "y"].to_numpy()
            linhas.append({"modelo": nome, "k": k, "n_teste": int(m.sum()), "taxa_pos": float(y.mean()),
                           **{f"acerto_{n}": acerto_topo(y, escores[nome][m], n) for n in TOPOS},
                           "auc": float(roc_auc_score(y, escores[nome][m])), "auc_treino": auc_tr})
    for k in ks:
        m = (teste["t"] == k).to_numpy()
        M = np.column_stack([inc_por_id[i] for i in teste.loc[m, "id"]])
        y = teste.loc[m, "y"].to_numpy(dtype=float)
        _, real, n = agregar(M, np.zeros(len(y)), y)
        ok = n > 0
        edl_k = pe["n_edl"].to_numpy(dtype=float) * (pe["t_ativo"].to_numpy() <= k)
        for nome in MODELOS_PE + [REF_EDL]:
            s = edl_k if nome == REF_EDL else agregar(M, escores[nome][m], y)[0]
            linhas_pe.append({"modelo": nome, "k": k, **metricas_pe(s[ok], real[ok])})

    res, res_pe = pd.DataFrame(linhas), pd.DataFrame(linhas_pe)
    base = res[res["modelo"] == "persistencia"].set_index("k")
    resumo = {}
    for nome, g in res.groupby("modelo"):
        d = g.set_index("k")["acerto_300"] - base["acerto_300"]
        resumo[nome] = {"acerto_300": g["acerto_300"].mean(), "acerto_300_dp": g["acerto_300"].std(),
                        "acerto_100": g["acerto_100"].mean(), "auc": g["auc"].mean(),
                        "auc_treino": g["auc_treino"].iloc[0], "dif_persistencia_300": d.mean(),
                        "vence_persistencia_300": int((d > 0).sum()), "ciclos": len(d)}
    resumo_pe = res_pe.groupby("modelo")[["acerto_pe_20", "acerto_pe_50", "auc_pe"]].mean().to_dict(orient="index")
    saida = {"data": date.today().isoformat(), "producao": PRODUCAO, "ciclos_t": [int(k) for k in ks],
             "n_treino": len(treino), "n_teste": len(teste), "c_optuna": C_OPTUNA,
             "armadilhas_teste_sem_historico": len(set(teste["id"]) - set(treino["id"])),
             "modelos": resumo, "pe": resumo_pe}
    res.to_csv(OUT / "teste_final_ciclos.csv", index=False)
    res_pe.to_csv(OUT / "teste_final_pe.csv", index=False)
    SAIDA.write_text(json.dumps(saida, ensure_ascii=False, indent=2, default=float))

    mlflow.set_tracking_uri(TRACKING)
    mlflow.set_experiment(EXPERIMENTO)
    with mlflow.start_run(run_name="medicao_unica"):
        mlflow.log_params({"producao": PRODUCAO, "treino_t_max": ULTIMO_K_SELECAO, "teste_t": f"{ks[0]}..{ks[-1]}",
                           "semente": SEMENTE, "c_optuna": C_OPTUNA})
        mlflow.log_metrics({f"{n}_{m}": float(v) for n, r in resumo.items() for m, v in r.items()})
        for f in ["teste_final.json", "teste_final_ciclos.csv", "teste_final_pe.csv"]:
            mlflow.log_artifact(str(OUT / f))
    print(pd.DataFrame(resumo).T.round(4).to_string())
    print(pd.DataFrame(resumo_pe).T.round(3).to_string())


if __name__ == "__main__":
    main()
