"""Camada adicional: os modelos da lista da disciplina que não estavam na comparação (KNN, AdaBoost e MLP).

Árvore e floresta já estão em avaliacao.py. Aqui os outros três são medidos nas mesmas 13 janelas de seleção,
com o mesmo protocolo e as mesmas 18 variáveis, e comparados com a persistência, a logística e a floresta.

Não altera fabricas() de avaliacao.py: essa lista foi congelada antes do teste final e define o modelo de
produção. Estes três não foram medidos no teste final (ciclos 50 a 57) nem entram no pipeline. Hiperparâmetros
fixos, sem ajuste. Experimento próprio no MLflow e CSVs próprios em resultados/.

Uso: uv run python modelagem/modelos_disciplina.py   (depois de modelagem/avaliacao.py)
"""
import json

import mlflow
import pandas as pd
from sklearn.ensemble import AdaBoostClassifier
from sklearn.impute import SimpleImputer
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from avaliacao import JANELAS, N_JOBS, OUT, PROC, SEMENTE, TRACKING, avaliar_janela, comparar, sem_teste_final

EXPERIMENTO = "modelos-disciplina"
METRICAS = ["acerto_300", "acerto_100", "auc", "auc_treino"]


def fabricas_disciplina():
    imp = lambda: SimpleImputer(strategy="median")  # noqa: E731
    return {
        # 50 vizinhos: com poucos vizinhos o escore tem poucos valores e a lista das 300 empata demais
        "knn": lambda: make_pipeline(imp(), StandardScaler(), KNeighborsClassifier(n_neighbors=50, n_jobs=N_JOBS)),
        "adaboost": lambda: make_pipeline(imp(), AdaBoostClassifier(n_estimators=200, learning_rate=0.5,
                                                                    random_state=SEMENTE)),
        "mlp": lambda: make_pipeline(imp(), StandardScaler(), MLPClassifier(
            hidden_layer_sizes=(32,), alpha=1e-3, max_iter=300, random_state=SEMENTE)),
    }


def main():
    df = sem_teste_final(pd.read_csv(PROC / "bootstrap.csv"))
    ficha = json.loads((PROC / "bootstrap_ficha.json").read_text())
    feats = [f for g in ficha["features"].values() for f in g]

    mlflow.set_tracking_uri(TRACKING)
    mlflow.set_experiment(EXPERIMENTO)
    linhas = []
    for nome, fabrica in fabricas_disciplina().items():
        with mlflow.start_run(run_name=nome):
            mlflow.log_params({"modelo": nome, "n_janelas": len(JANELAS), "teste_final": "nao medido",
                               **{f"hp_{k}": v for k, v in fabrica().get_params().items()
                                  if k.count("__") == 1 and isinstance(v, (int, float, str, bool, type(None)))}})
            mlflow.set_tag("papel", "lista_da_disciplina")
            res = [avaliar_janela(df, feats, nome, fabrica, k) for k in JANELAS]
            for r in res:
                mlflow.log_metrics({m: r[m] for m in METRICAS}, step=r["k"])
            rm = pd.DataFrame(res)
            mlflow.log_metrics({f"{m}_mean": float(rm[m].mean()) for m in METRICAS})
            mlflow.log_metric("gap_auc_treino_teste", float((rm.auc_treino - rm.auc).mean()))
            linhas += res
            print(f"{nome:10s} acerto_300={rm.acerto_300.mean():.3f}±{rm.acerto_300.std():.3f} "
                  f"auc={rm.auc.mean():.3f} auc_treino={rm.auc_treino.mean():.3f}", flush=True)

    novos = pd.DataFrame(linhas)
    novos.to_csv(OUT / "modelos_disciplina_janelas.csv", index=False)
    res = pd.concat([novos, pd.read_csv(OUT / "etapas3_4_janelas.csv")], ignore_index=True)
    comp = pd.DataFrame([comparar(res, base, m) for m in fabricas_disciplina()
                         for base in ["persistencia", "logistica", "floresta"]])
    comp.to_csv(OUT / "modelos_disciplina_comparacoes.csv", index=False)
    resumo = novos.groupby("modelo")[METRICAS].agg(["mean", "std"]).round(4)
    resumo.to_csv(OUT / "modelos_disciplina_resumo.csv")
    print(resumo.to_string())
    print(comp.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
