"""Etapa 5: otimização de hiperparâmetros com Optuna, sem tocar o teste final.

Validação aninhada dentro das janelas de seleção (todas <= ULTIMO_K_SELECAO):
  INTERNAS = 26, 30, 34, 38   o Optuna escolhe os hiperparâmetros pela média do acerto nas 300 nelas
  EXTERNAS = 40, 42, ..., 48  o escolhido é comparado com o padrão aqui, janelas que o Optuna nunca viu
Cada janela segue o protocolo da avaliação (treino t <= k-2, teste em k). Medir o ganho nas mesmas janelas
que escolheram daria um número otimista; por isso a comparação que vale é a das EXTERNAS.

Modelos: logística (C), floresta e gradient boosting. Amostrador TPE com semente fixa. Cada tentativa vira
uma execução filha no MLflow (experimento etapa5-optuna).
Uso: uv run python modelagem/otimizacao.py
"""
import json

import mlflow
import optuna
import pandas as pd

from avaliacao import (JANELAS, OUT, PROC, SEMENTE, TRACKING, ULTIMO_K_SELECAO, avaliar_janela, comparar, fabricas,
                       sem_teste_final)

EXPERIMENTO = "etapa5-optuna"
INTERNAS = [26, 30, 34, 38]
EXTERNAS = [k for k in JANELAS if k >= 40]
assert max(INTERNAS) < min(EXTERNAS) and max(EXTERNAS) <= ULTIMO_K_SELECAO
TENTATIVAS = {"logistica": 20, "floresta": 30, "gradient_boosting": 40}


def espaco(nome, trial):
    """Hiperparâmetros sugeridos, já com o prefixo do passo do pipeline de fabricas()."""
    if nome == "logistica":
        return {"logisticregression__C": trial.suggest_float("C", 1e-3, 10, log=True)}
    if nome == "floresta":
        return {"randomforestclassifier__min_samples_leaf": trial.suggest_int("min_samples_leaf", 10, 400, log=True),
                "randomforestclassifier__max_features": trial.suggest_categorical("max_features", ["sqrt", 0.3, 0.6]),
                "randomforestclassifier__max_depth": trial.suggest_categorical("max_depth", [8, 12, 16, None])}
    return {"learning_rate": trial.suggest_float("learning_rate", 0.01, 0.2, log=True),
            "max_leaf_nodes": trial.suggest_int("max_leaf_nodes", 7, 63, log=True),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 20, 1000, log=True),
            "l2_regularization": trial.suggest_float("l2_regularization", 1e-3, 10, log=True),
            "max_iter": trial.suggest_int("max_iter", 100, 600, step=100)}


def fabrica_com(nome, hp):
    base = fabricas()[nome]
    return lambda: base().set_params(**hp)


def media(df, feats, nome, fab, ks):
    res = [avaliar_janela(df, feats, nome, fab, k) for k in ks]
    return pd.DataFrame(res), float(pd.DataFrame(res)["acerto_300"].mean())


def main():
    df = sem_teste_final(pd.read_csv(PROC / "bootstrap.csv"))
    feats = [f for g in json.loads((PROC / "bootstrap_ficha.json").read_text())["features"].values() for f in g]
    mlflow.set_tracking_uri(TRACKING)
    mlflow.set_experiment(EXPERIMENTO)
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    trials, linhas, melhores = [], [], {}
    for nome, n in TENTATIVAS.items():
        with mlflow.start_run(run_name=f"optuna:{nome}"):
            mlflow.log_params({"modelo": nome, "tentativas": n, "internas": ",".join(map(str, INTERNAS)),
                               "externas": ",".join(map(str, EXTERNAS)), "objetivo": "media acerto_300 internas",
                               "amostrador": "TPE", "semente": SEMENTE, "ultimo_k_selecao": ULTIMO_K_SELECAO})

            def objetivo(trial):
                hp = espaco(nome, trial)
                rm, val = media(df, feats, nome, fabrica_com(nome, hp), INTERNAS)
                with mlflow.start_run(run_name=f"{nome}_t{trial.number}", nested=True):
                    mlflow.log_params({k.split("__")[-1]: str(v) for k, v in hp.items()})
                    mlflow.log_metrics({"acerto_300_internas": val, "auc_internas": float(rm["auc"].mean())})
                trials.append({"modelo": nome, "tentativa": trial.number, **trial.params,
                               "acerto_300_internas": val, "auc_internas": float(rm["auc"].mean())})
                return val

            estudo = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=SEMENTE))
            estudo.optimize(objetivo, n_trials=n)
            hp = espaco(nome, optuna.trial.FixedTrial(estudo.best_params))
            melhores[nome] = {"params": estudo.best_params, "acerto_300_internas": estudo.best_value}
            for conf, fab in [("padrao", fabricas()[nome]), ("otimizado", fabrica_com(nome, hp))]:
                rm, val = media(df, feats, f"{nome}|{conf}", fab, JANELAS)
                linhas.append(rm)
                ext = rm[rm["k"].isin(EXTERNAS)]
                melhores[nome][f"{conf}_acerto_300_internas_recalc"] = float(rm.loc[rm["k"].isin(INTERNAS), "acerto_300"].mean())
                mlflow.log_metrics({f"{conf}_acerto_300_externas": float(ext["acerto_300"].mean()),
                                    f"{conf}_auc_externas": float(ext["auc"].mean()),
                                    f"{conf}_acerto_300_13janelas": val})
                melhores[nome][f"{conf}_acerto_300_externas"] = float(ext["acerto_300"].mean())
            mlflow.log_dict(melhores[nome], "melhores.json")
            print(nome, json.dumps(melhores[nome], default=str), flush=True)

    res = pd.concat(linhas, ignore_index=True)
    res.to_csv(OUT / "otimizacao_janelas.csv", index=False)
    pd.DataFrame(trials).to_csv(OUT / "otimizacao_tentativas.csv", index=False)
    (OUT / "otimizacao_melhores.json").write_text(json.dumps(melhores, indent=2, default=str))
    ext = res[res["k"].isin(EXTERNAS)]
    comp = pd.DataFrame([comparar(r, f"{m}|padrao", f"{m}|otimizado", met) | {"janelas_usadas": nome_r}
                         for nome_r, r in [("externas", ext), ("todas_13", res)]
                         for m in TENTATIVAS for met in ["acerto_300", "auc"]])
    comp.to_csv(OUT / "otimizacao_comparacoes.csv", index=False)
    with mlflow.start_run(run_name="resumo_optuna"):
        mlflow.log_params({"tipo": "optuna_aninhado"})
        for f in ["otimizacao_janelas.csv", "otimizacao_tentativas.csv", "otimizacao_melhores.json",
                  "otimizacao_comparacoes.csv"]:
            mlflow.log_artifact(str(OUT / f))
    print(comp.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
