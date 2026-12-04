"""Baseline da disciplina num experimento só dele no MLflow: regressão logística.

Mesmo modelo, mesmas 18 variáveis e mesmo protocolo de avaliacao.py (13 janelas de seleção, lacuna de 2 ciclos),
agora isolado no experimento 'baseline-logistica': parâmetros, métricas por janela, métricas na partição de
validação e o modelo treinado. Não toca o teste final. Os números têm de ser os da comparação; o script confere.

Uso: uv run python modelagem/baseline.py
"""
import json

import mlflow
import mlflow.sklearn
import pandas as pd

from avaliacao import (JANELAS, LACUNA, OUT, PROC, TIPOS_CONFIAVEIS, TRACKING, avaliar_janela, avaliar_validacao,
                       fabricas, sem_teste_final)

EXPERIMENTO = "baseline-logistica"
METRICAS = ["acerto_300", "acerto_100", "auc", "auc_treino"]


def main():
    df = sem_teste_final(pd.read_csv(PROC / "bootstrap.csv"))
    ficha = json.loads((PROC / "bootstrap_ficha.json").read_text())
    feats = [f for g in ficha["features"].values() for f in g]
    fabrica = fabricas()["logistica"]

    mlflow.set_tracking_uri(TRACKING)
    mlflow.set_experiment(EXPERIMENTO)
    with mlflow.start_run(run_name="logistica"):
        mlflow.set_tag("papel", "baseline")
        mlflow.log_params({"modelo": "logistica", "protocolo": "blocos_temporais_origem_expansiva", "lacuna": LACUNA,
                           "n_janelas": len(JANELAS), "n_features": len(feats), "teste_final": "fora",
                           **{f"hp_{k}": v for k, v in fabrica().get_params().items()
                              if k.count("__") == 1 and isinstance(v, (int, float, str, bool, type(None)))}})
        res = pd.DataFrame([avaliar_janela(df, feats, "logistica", fabrica, k) for k in JANELAS])
        for r in res.to_dict("records"):
            mlflow.log_metrics({m: r[m] for m in METRICAS}, step=r["k"])
        mlflow.log_metrics({f"{m}_{s}": float(getattr(res[m], s)()) for m in METRICAS for s in ["mean", "std"]})
        mlflow.log_metric("gap_auc_treino_teste", float((res.auc_treino - res.auc).mean()))
        modelo, met_val, _ = avaliar_validacao(df, feats, fabrica)
        mlflow.log_metrics(met_val)
        mlflow.sklearn.log_model(modelo, name="modelo", input_example=df[feats].head(5),
                                 skops_trusted_types=TIPOS_CONFIAVEIS)
        res.to_csv(OUT / "baseline_janelas.csv", index=False)
        mlflow.log_artifact(str(OUT / "baseline_janelas.csv"))

    # o baseline isolado tem de reproduzir a linha da logística na comparação das etapas 3 e 4
    ref = pd.read_csv(OUT / "etapas3_4_janelas.csv").query("modelo == 'logistica'").set_index("k")
    dif = (res.set_index("k")[METRICAS] - ref[METRICAS]).abs().max().max()
    assert dif < 1e-9, f"baseline difere da comparação em {dif}"
    print(res[METRICAS].agg(["mean", "std"]).round(4).to_string())
    print({k: round(v, 4) for k, v in met_val.items()})


if __name__ == "__main__":
    main()
