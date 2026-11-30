"""Ablação por blocos de variáveis, no mesmo protocolo de blocos temporais da avaliação.

Remoção cumulativa: completo -> sem vizinhança -> sem vizinhança e EDL -> ... -> só histórico
próprio e tempo. Cada configuração roda com regressão logística e com floresta aleatória, porque
a logística só enxerga efeitos aditivos; se a vizinhança importar por interação (por exemplo,
só onde o histórico próprio é curto), a floresta é quem pode mostrar isso.

O efeito de cada passo é a diferença pareada no acerto nas 300 contra a configuração completa,
janela a janela, com o mesmo modelo.

Uso: uv run python modelagem/ablacao.py
"""
import json

import mlflow
import pandas as pd

from avaliacao import (JANELAS, OUT, PROC, SEMENTE, TRACKING, ULTIMO_K_SELECAO, avaliar_janela, comparar, fabricas,
                       sem_teste_final)

EXPERIMENTO = "ablacao-blocos"
MODELOS = ["logistica", "floresta"]
ORDEM_REMOCAO = ["vizinhanca", "edl", "operacao", "espaco"]


def configuracoes(blocos, modo="cumulativa"):
    """[(nome, features)]: remoção cumulativa na ORDEM_REMOCAO, ou de um bloco por vez ('isolada').

    No modo isolado a vizinhança fica de fora porque 'sem_vizinhanca' já é o 1º passo da cumulativa.
    """
    confs, fora = [("completo", [f for g in blocos.values() for f in g])], []
    if modo == "isolada":
        return confs + [(f"sem_{b}", [f for g, fs in blocos.items() if g != b for f in fs]) for b in ORDEM_REMOCAO[1:]]
    for b in ORDEM_REMOCAO:
        fora.append(b)
        confs.append(("sem_" + "_".join(fora), [f for g, fs in blocos.items() if g not in fora for f in fs]))
    return confs


def main(modo="cumulativa"):
    df = sem_teste_final(pd.read_csv(PROC / "bootstrap.csv"))  # ablação é escolha de variáveis: sem teste final
    blocos = json.loads((PROC / "bootstrap_ficha.json").read_text())["features"]
    fab = fabricas()
    mlflow.set_tracking_uri(TRACKING)
    mlflow.set_experiment(EXPERIMENTO)
    OUT.mkdir(exist_ok=True)

    linhas = []
    for nome_conf, feats in configuracoes(blocos, modo):
        for modelo in MODELOS:
            rotulo = f"{modelo}|{nome_conf}"
            with mlflow.start_run(run_name=f"{modo}:{rotulo}"):
                mlflow.log_params({"modo": modo, "modelo": modelo, "configuracao": nome_conf, "n_features": len(feats),
                                   "features": ",".join(feats), "semente": SEMENTE, "n_janelas": len(JANELAS),
                                   "ultimo_k_selecao": ULTIMO_K_SELECAO})
                res = [avaliar_janela(df, feats, rotulo, fab[modelo], k) for k in JANELAS]
                for r in res:
                    mlflow.log_metrics({m: r[m] for m in ["acerto_300", "acerto_100", "auc"]}, step=r["k"])
                rm = pd.DataFrame(res)
                mlflow.log_metrics({"acerto_300_mean": rm.acerto_300.mean(), "acerto_300_std": rm.acerto_300.std(),
                                    "auc_mean": rm.auc.mean()})
            linhas += res
            print(f"{rotulo:45s} n={len(feats):2d} acerto_300={rm.acerto_300.mean():.4f} auc={rm.auc.mean():.4f}")

    res = pd.DataFrame(linhas)
    arqs = [f"ablacao_{modo}_janelas.csv", f"ablacao_{modo}_comparacoes.csv"]
    res.to_csv(OUT / arqs[0], index=False)
    comps = [comparar(res, f"{m}|completo", f"{m}|{c}", met)
             for m in MODELOS for c, _ in configuracoes(blocos, modo)[1:] for met in ["acerto_300", "auc"]]
    comp = pd.DataFrame(comps)
    comp.to_csv(OUT / arqs[1], index=False)
    with mlflow.start_run(run_name=f"resumo_ablacao_{modo}"):
        mlflow.log_params({"tipo": f"ablacao_{modo}", "ordem": ">".join(ORDEM_REMOCAO)})
        for f in arqs:
            mlflow.log_artifact(str(OUT / f))
    print(comp.round(4).to_string(index=False))


if __name__ == "__main__":
    import sys

    main(sys.argv[1] if len(sys.argv) > 1 else "cumulativa")
