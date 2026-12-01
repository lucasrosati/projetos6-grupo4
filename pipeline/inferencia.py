"""Tarefas da DAG de ciclo: verificar se há ciclo novo, gerar o ranking e monitorar o desempenho.

  verificar  sai com código 99 (a DAG pula o resto) se todo ciclo fechado já tem ranking
  ranking    para cada ciclo fechado sem ranking: variáveis (etl/bootstrap.montar), escore do champion,
             ranking das armadilhas e dos PEs (média do escore das armadilhas lidas a até 500 m)
  monitorar  quando o ciclo t+2 fecha, o rótulo do ranking de t fica conhecido: grava acerto nas 300 e
             nas 100 e AUC; é o segundo teste do modelo, em dado que ninguém viu
Uso: python -m pipeline.inferencia {verificar|ranking|monitorar}
"""
import os
import sys

import numpy as np
import pandas as pd
from sqlalchemy import text

from pipeline.comum import ALIAS, MODELO, engine, features, tabelas

SEM_CICLO_NOVO = 99


def pendentes(eng):
    with eng.connect() as c:
        return [r[0] for r in c.execute(text(
            "SELECT t FROM ciclo_fechado WHERE t NOT IN (SELECT DISTINCT t FROM ranking) ORDER BY t"))]


def carregar_champion():
    import mlflow
    import mlflow.sklearn
    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://localhost:5001"))
    versao = mlflow.MlflowClient().get_model_version_by_alias(MODELO, ALIAS).version
    return mlflow.sklearn.load_model(f"models:/{MODELO}@{ALIAS}"), f"{MODELO}/v{versao}"


def ranking_pe(linhas, ovt, edl):
    from pe import RAIO_PE_M, agregar, incidencia
    pe = edl[edl["coord_ok"] & ~edl["retirada"]].reset_index(drop=True)
    xy = ovt.set_index("id").loc[linhas["id"], ["x", "y"]].to_numpy()
    M = incidencia(pe[["x", "y"]].to_numpy(), xy, RAIO_PE_M)
    escore, _, n = agregar(M, linhas["escore"].to_numpy(), np.zeros(len(linhas)))
    ok = n > 0
    out = pd.DataFrame({"id_pe": pe.loc[ok, "id_pe"], "escore": escore[ok], "n_armadilhas": n[ok].astype(int)})
    out["posicao"] = out["escore"].rank(ascending=False, method="first").astype(int)
    return out


def gerar_ranking(eng):
    from bootstrap import montar
    ts = pendentes(eng)
    if not ts:
        return print("nenhum ciclo novo")
    painel, ovt, edl = tabelas(eng)
    df, _, _ = montar(painel, ovt, edl, so_rotulados=False)
    modelo, versao = carregar_champion()
    feats = features()
    for t in ts:
        linhas = df[df["t"] == t].copy()
        if linhas.empty:
            print(f"t={t}: sem leituras com coordenada")
            continue
        linhas["escore"] = modelo.predict_proba(linhas[feats])[:, 1]
        linhas["posicao"] = linhas["escore"].rank(ascending=False, method="first").astype(int)
        rpe = ranking_pe(linhas, ovt, edl).assign(t=t)
        with eng.begin() as c:
            c.execute(text("DELETE FROM ranking_pe WHERE t = :t"), {"t": t})
        linhas[["t", "id", "escore", "posicao"]].assign(modelo_versao=versao).to_sql(
            "ranking", eng, if_exists="append", index=False)
        rpe.to_sql("ranking_pe", eng, if_exists="append", index=False)
        print(f"t={t}: {len(linhas)} armadilhas e {len(rpe)} PEs rankeados com {versao}")


def monitorar(eng):
    from avaliacao import acerto_topo
    from bootstrap import montar
    from sklearn.metrics import roc_auc_score
    with eng.connect() as c:
        ts = [r[0] for r in c.execute(text(
            "SELECT DISTINCT r.t FROM ranking r JOIN ciclo_fechado f ON f.t = r.t + 2 "
            "WHERE r.t NOT IN (SELECT t FROM monitoramento) ORDER BY r.t"))]
    if not ts:
        return print("nenhum rótulo novo")
    painel, ovt, edl = tabelas(eng)
    df, _, _ = montar(painel, ovt, edl)
    rk = pd.read_sql(text("SELECT t, id, escore FROM ranking WHERE t = ANY(:ts)"), eng, params={"ts": ts})
    for t in ts:
        m = rk[rk["t"] == t].merge(df.loc[df["t"] == t, ["id", "y"]], on="id")
        if m["y"].nunique() < 2:
            continue
        y, s = m["y"].to_numpy(), m["escore"].to_numpy()
        reg = {"t": t, "acerto_300": acerto_topo(y, s, 300), "acerto_100": acerto_topo(y, s, 100),
               "auc": float(roc_auc_score(y, s)), "n": len(m), "taxa_pos": float(y.mean())}
        pd.DataFrame([reg]).to_sql("monitoramento", eng, if_exists="append", index=False)
        print(f"t={t}: acerto nas 300 = {reg['acerto_300']:.3f}, AUC = {reg['auc']:.3f} ({len(m)} armadilhas)")


def main(cmd):
    eng = engine()
    if cmd == "verificar":
        ts = pendentes(eng)
        print(f"ciclos sem ranking: {ts}")
        if ts:
            try:
                carregar_champion()
            except Exception as e:  # sem modelo registrado ainda (o treino inicial não terminou): pula, sem falhar
                print(f"sem {MODELO}@{ALIAS}: {e}")
                ts = []
        sys.exit(0 if ts else SEM_CICLO_NOVO)
    {"ranking": gerar_ranking, "monitorar": monitorar}[cmd](eng)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "ranking")
