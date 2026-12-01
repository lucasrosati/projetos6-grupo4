"""Treina o modelo de produção (floresta) com tudo o que já tem rótulo no banco e registra no MLflow.

O registro ganha o alias 'champion'; a inferência sempre carrega models:/ovitrampa-risco@champion, então
trocar de modelo é mover o alias, sem mudar código. O retreino é decisão manual (DAG sem agenda).
Uso: python -m pipeline.treino
"""
import os

import mlflow
import mlflow.sklearn
from mlflow import MlflowClient

from pipeline.comum import ALIAS, MODELO, engine, features, tabelas


def main():
    from avaliacao import SEMENTE, TIPOS_CONFIAVEIS, fabricas
    from bootstrap import montar
    from teste_final import PRODUCAO

    painel, ovt, edl = tabelas(engine())
    df, _, _ = montar(painel, ovt, edl)
    feats = features()
    modelo = fabricas()[PRODUCAO]().fit(df[feats], df["y"])
    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://localhost:5001"))
    mlflow.set_experiment("producao")
    with mlflow.start_run(run_name=f"treino_{PRODUCAO}_t{int(df['t'].max())}"):
        mlflow.log_params({"modelo": PRODUCAO, "linhas": len(df), "t_max_rotulado": int(df["t"].max()),
                           "n_features": len(feats), "semente": SEMENTE})
        info = mlflow.sklearn.log_model(modelo, name="modelo", input_example=df[feats].head(5),
                                        registered_model_name=MODELO, skops_trusted_types=TIPOS_CONFIAVEIS)
    MlflowClient().set_registered_model_alias(MODELO, ALIAS, info.registered_model_version)
    print(f"{MODELO} v{info.registered_model_version} -> @{ALIAS} ({len(df)} linhas, t <= {df['t'].max()})")


if __name__ == "__main__":
    main()
