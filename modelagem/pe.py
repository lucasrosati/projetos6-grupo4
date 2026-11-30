"""Item 2 do backlog: liga o ranking das armadilhas à decisão real, que é escolher pontos estratégicos (PEs).

A EDL é instalada em PE, não em armadilha. Para cada janela de seleção k (mesmo protocolo da avaliação:
treino com t <= k-2, mede no ciclo k), o escore de um PE é a média do escore das armadilhas lidas em k a
até RAIO_PE_M metros dele (o alcance de voo do Aedes). O valor real do PE é a fração dessas mesmas
armadilhas que de fato ficou acima do p75 em k+2.

Métrica própria: um PE é "crítico" no ciclo se a sua fração real fica entre os 25% maiores dos PEs
rankeáveis daquele ciclo (o mesmo corte relativo do alvo das armadilhas). Acerto nas N primeiras = fração
de PEs críticos entre os N de maior escore. Também se reporta a fração real média nas N primeiras, que
não depende do corte.

Referências: persistência agregada (percentil atual) e a alocação atual (nº de EDLs do PE já ativas no
ciclo k, pela data de instalação do modelo em data/processed/edl_instalacao.csv), que mede se a escolha feita
"no olho" já aponta para onde a infestação vai estar. Essa referência continua só indicativa: os PEs sem
data na planilha têm a data imputada pela primeira contagem do entorno (flag instalacao_imprecisa), a contagem de EDLs é a de hoje
(pode conhecer o futuro, se a GEVACZ alocou onde já viu ovos) e a própria EDL reduz os ovos ao redor (pode
parecer pior porque funcionou).

Só PEs ativos com coordenada válida entram; PE sem nenhuma armadilha lida a até RAIO_PE_M fica fora do
ciclo. Uso: uv run python modelagem/pe.py
"""
import json

import mlflow
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from avaliacao import (JANELAS, OUT, PROC, SEMENTE, TRACKING, ULTIMO_K_SELECAO, ajustar_e_pontuar, comparar,
                       fabricas, janela, sem_teste_final)

EXPERIMENTO = "pe-agregacao"
RAIO_PE_M = 500
TOPOS_PE = (50, 20)
MODELOS = ["persistencia", "logistica", "floresta"]
REF_EDL = "edl_atual"  # escore = nº de EDLs instaladas no PE (alocação vigente)


def incidencia(pe_xy, ovt_xy, raio=RAIO_PE_M):
    """Matriz booleana PE x armadilha: armadilha a até `raio` metros do PE."""
    d = np.sqrt(((pe_xy[:, None, :] - ovt_xy[None, :, :]) ** 2).sum(-1))
    return d <= raio


def agregar(M, escore, y):
    """(escore médio, fração real, nº de armadilhas) por PE; M é PE x linhas do ciclo."""
    n = M.sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (M @ escore) / n, (M @ y) / n, n


def criticos(real):
    """PE crítico = fração real entre os 25% maiores do ciclo (empates pela média dos postos)."""
    return (pd.Series(real).rank(pct=True) > 0.75).to_numpy().astype(int)


def metricas_pe(escore, real):
    pos = criticos(real)
    ordem = np.argsort(-np.asarray(escore), kind="stable")
    met = {f"acerto_pe_{n}": float(pos[ordem[:n]].mean()) for n in TOPOS_PE}
    met |= {f"real_media_{n}": float(real[ordem[:n]].mean()) for n in TOPOS_PE}
    met |= {"auc_pe": float(roc_auc_score(pos, escore)), "n_pe": len(real), "taxa_criticos": float(pos.mean())}
    return met


def avaliar(df, feats, pe, inc_por_id):
    """Uma linha por (modelo, k) e o ranking de PEs de cada (modelo, k)."""
    fab = fabricas()
    linhas, rankings = [], []
    for k in JANELAS:
        treino, teste = janela(df, k)
        M = np.column_stack([inc_por_id[i] for i in teste["id"]])
        y = teste["y"].to_numpy(dtype=float)
        escores = {m: ajustar_e_pontuar(treino, teste, feats, fab[m])[2] for m in MODELOS}
        _, real, n = agregar(M, np.zeros(len(y)), y)
        ok = n > 0
        edl_k = pe["n_edl"].to_numpy(dtype=float) * (pe["t_ativo"].to_numpy() <= k)  # NaN (nunca ativo) -> 0
        for m in MODELOS + [REF_EDL]:
            s = edl_k if m == REF_EDL else agregar(M, escores[m], y)[0]
            linhas.append({"modelo": m, "k": k, **metricas_pe(s[ok], real[ok])})
            rankings.append(pe.loc[ok, ["id_pe", "ds", "tipo_pe", "bairro_oficial", "n_edl", "instalacao_imprecisa"]].assign(
                modelo=m, k=k, n_armadilhas=n[ok], escore=s[ok], fracao_real=real[ok], critico=criticos(real[ok])))
    return pd.DataFrame(linhas), pd.concat(rankings, ignore_index=True)


def main():
    df = sem_teste_final(pd.read_csv(PROC / "bootstrap.csv"))
    feats = [f for g in json.loads((PROC / "bootstrap_ficha.json").read_text())["features"].values() for f in g]
    edl, ovt = pd.read_csv(PROC / "edl.csv"), pd.read_csv(PROC / "ovitrampas.csv").set_index("id")
    pe = edl[edl["coord_ok"] & ~edl["retirada"]].reset_index(drop=True)
    pe = pe.merge(pd.read_csv(PROC / "edl_instalacao.csv"), on="id_pe", how="left", validate="1:1")
    ids = sorted(df["id"].unique())
    inc = incidencia(pe[["x", "y"]].to_numpy(), ovt.loc[ids, ["x", "y"]].to_numpy())
    inc_por_id = dict(zip(ids, inc.T))

    res, ranking = avaliar(df, feats, pe, inc_por_id)
    OUT.mkdir(exist_ok=True)
    res.to_csv(OUT / "pe_janelas.csv", index=False)
    rk = ranking[ranking["k"] == JANELAS[-1]].copy()
    rk["posicao"] = rk.groupby("modelo")["escore"].rank(ascending=False, method="first").astype(int)
    rk.sort_values(["modelo", "posicao"]).to_csv(OUT / f"pe_ranking_k{JANELAS[-1]}.csv", index=False)
    met_comp = [f"acerto_pe_{TOPOS_PE[0]}", "auc_pe"]
    comps = [comparar(res, base, alvo, m) for base in ["persistencia", REF_EDL]
             for alvo in ["logistica", "floresta"] for m in met_comp]
    comps += [comparar(res, REF_EDL, "persistencia", m) for m in met_comp]
    comp = pd.DataFrame(comps)
    comp.to_csv(OUT / "pe_comparacoes.csv", index=False)

    mlflow.set_tracking_uri(TRACKING)
    mlflow.set_experiment(EXPERIMENTO)
    cols = [c for c in res.columns if c.startswith(("acerto_pe", "real_media", "auc_pe"))]
    for m, g in res.groupby("modelo"):
        with mlflow.start_run(run_name=m):
            mlflow.log_params({"modelo": m, "raio_pe_m": RAIO_PE_M, "n_pe_ativos_com_coord": len(pe),
                               "n_janelas": len(JANELAS), "ultimo_k_selecao": ULTIMO_K_SELECAO, "semente": SEMENTE,
                               "agregacao": "media do escore das armadilhas lidas no raio"})
            for _, r in g.iterrows():
                mlflow.log_metrics({c: r[c] for c in cols}, step=int(r["k"]))
            mlflow.log_metrics({f"{c}_{s}": float(getattr(g[c], s)()) for c in cols for s in ["mean", "std"]})
    with mlflow.start_run(run_name="resumo_pe"):
        mlflow.log_params({"tipo": "agregacao_pe", "raio_pe_m": RAIO_PE_M})
        for f in ["pe_janelas.csv", "pe_comparacoes.csv", f"pe_ranking_k{JANELAS[-1]}.csv"]:
            mlflow.log_artifact(str(OUT / f))

    print(f"PEs ativos com coordenada: {len(pe)}; rankeáveis por ciclo: {res['n_pe'].min()}-{res['n_pe'].max()}")
    print(res.groupby("modelo")[cols + ["taxa_criticos"]].agg(["mean", "std"]).round(3).T.to_string())
    print(comp.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
