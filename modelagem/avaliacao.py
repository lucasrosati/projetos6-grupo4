"""Etapas 3 e 4: referência e comparação de modelos no protocolo de blocos temporais.

Protocolo (origem expansiva): para cada ciclo de teste k em 24, 26, ..., 48 (13 janelas),
treina com todas as linhas de t <= k-2 e mede só no ciclo k. A lacuna de 2 ciclos vem do
rótulo: a linha de t tem y definido pela contagem em t+2, então uma linha de treino em t = k-1
dependeria do ciclo k+1, posterior ao que se está testando.

Teste final congelado: as linhas da partição 'teste' do bootstrap (t de 50 a 57, rótulos nos
ciclos 52 a 59) são descartadas na leitura e nenhuma janela passa do ciclo 48. Tudo o que serve
para escolher (modelo, variáveis, hiperparâmetros) sai daqui; o teste final é medido uma única
vez, por um script próprio, depois da etapa 5.

Métricas por janela: acerto nas 300 (e nas 100) primeiras da lista ordenada pelo escore, AUC no
teste e AUC no próprio treino (a distância entre as duas é o sinal de sobreajuste).

Além das janelas, cada modelo é ajustado na partição 'treino' do bootstrap e medido na partição
'validacao' (métricas de validação e modelo salvo como artefato), o que alimenta as curvas ROC e
as matrizes de confusão de modelagem/graficos.py.

Tudo vai para o MLflow em SQLite (mlflow.db): uma execução por modelo, com uma execução filha
por janela.

Uso: uv run python modelagem/avaliacao.py
     uv run mlflow ui --backend-store-uri sqlite:///mlflow.db   # para navegar nos resultados
"""
import json
import os
from pathlib import Path

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")

import graficos  # noqa: E402
import mlflow  # noqa: E402
import mlflow.sklearn  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import binomtest  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier  # noqa: E402
from sklearn.impute import SimpleImputer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import confusion_matrix, roc_auc_score, roc_curve  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
from sklearn.tree import DecisionTreeClassifier  # noqa: E402

PROC = Path("data/processed")
OUT = Path("resultados")
TRACKING = "sqlite:///mlflow.db"
EXPERIMENTO = "etapas-3-4-blocos-temporais"
ULTIMO_K_SELECAO = 48  # última janela usada para escolher; os ciclos 50-57 são o teste final
JANELAS = list(range(24, ULTIMO_K_SELECAO + 1, 2))
LACUNA = 2
TOPOS = (300, 100)
PAPEL = {"persistencia": "referencia_sem_ajuste", "logistica": "baseline_cc3"}
# Tipos internos que o skops pede para declarar ao salvar os modelos treinados aqui (revisados, nada genérico).
TIPOS_CONFIAVEIS = ["numpy.dtype", "sklearn.tree._tree.Tree",
                    "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor"]
SEMENTE = 42
N_JOBS = 4  # máquina compartilhada com outros agentes; não usar todos os núcleos


def fabricas():
    """Modelos comparados. Hiperparâmetros fixos e conservadores; o ajuste é a etapa 5."""
    imp = lambda: SimpleImputer(strategy="median")  # noqa: E731
    return {
        "persistencia": None,  # escore = percentil atual da armadilha, sem ajuste
        "logistica": lambda: make_pipeline(imp(), StandardScaler(), LogisticRegression(max_iter=1000)),
        "arvore": lambda: make_pipeline(imp(), DecisionTreeClassifier(max_depth=6, min_samples_leaf=200,
                                                                      random_state=SEMENTE)),
        "floresta": lambda: make_pipeline(imp(), RandomForestClassifier(
            n_estimators=200, min_samples_leaf=50, max_features="sqrt", n_jobs=N_JOBS, random_state=SEMENTE)),
        "gradient_boosting": lambda: HistGradientBoostingClassifier(  # trata NaN nativamente
            max_iter=300, learning_rate=0.05, min_samples_leaf=100, random_state=SEMENTE),
    }


def acerto_topo(y, escore, n):
    """Fração de positivos entre as n armadilhas de maior escore (empates: ordem estável das linhas)."""
    idx = np.argsort(-np.asarray(escore), kind="stable")[:n]
    return float(np.asarray(y)[idx].mean())


def sem_teste_final(df):
    """Remove a partição 'teste' antes de qualquer escolha (regra do teste final congelado)."""
    teste = df["particao"] == "teste"
    if teste.any() and df.loc[teste, "t"].min() <= ULTIMO_K_SELECAO:
        raise ValueError("a partição de teste do bootstrap invade as janelas de seleção")
    return df[~teste]


def janela(df, k):
    """Treino com t <= k - LACUNA e teste no ciclo k (só janelas de seleção, k <= ULTIMO_K_SELECAO)."""
    if k > ULTIMO_K_SELECAO:
        raise ValueError(f"janela k={k} entra no teste final congelado (limite {ULTIMO_K_SELECAO})")
    return df[df["t"] <= k - LACUNA], df[df["t"] == k]


def ajustar_e_pontuar(treino, alvo, feats, fabrica):
    """(modelo, escore no treino, escore no alvo). Persistência: escore = percentil atual."""
    if fabrica is None:
        return None, treino["pct_t"].to_numpy(), alvo["pct_t"].to_numpy()
    modelo = fabrica().fit(treino[feats], treino["y"])
    return modelo, modelo.predict_proba(treino[feats])[:, 1], modelo.predict_proba(alvo[feats])[:, 1]


def avaliar_janela(df, feats, nome, fabrica, k):
    treino, teste = janela(df, k)
    _, escore_tr, escore = ajustar_e_pontuar(treino, teste, feats, fabrica)
    y = teste["y"].to_numpy()
    return {
        "modelo": nome, "k": k, "n_treino": len(treino), "n_teste": len(teste), "taxa_pos_teste": float(y.mean()),
        **{f"acerto_{n}": acerto_topo(y, escore, n) for n in TOPOS},
        "auc": float(roc_auc_score(y, escore)),
        "auc_treino": float(roc_auc_score(treino["y"], escore_tr)),
    }


def marcar_topo_por_ciclo(t, escore, n=300):
    """Regra de decisão operacional: em cada ciclo, marca as n armadilhas de maior escore."""
    marc = np.zeros(len(escore), dtype=int)
    for ciclo in np.unique(t):
        idx = np.flatnonzero(t == ciclo)
        marc[idx[np.argsort(-escore[idx], kind="stable")[:n]]] = 1
    return marc


def avaliar_validacao(df, feats, fabrica):
    """Ajusta na partição 'treino' e mede na 'validacao' (rótulos já separados por lacuna)."""
    treino, val = df[df["particao"] == "treino"], df[df["particao"] == "validacao"]
    modelo, escore_tr, escore = ajustar_e_pontuar(treino, val, feats, fabrica)
    y, t = val["y"].to_numpy(), val["t"].to_numpy()
    marc = marcar_topo_por_ciclo(t, escore)
    fpr, tpr, _ = roc_curve(y, escore)
    met = {
        "val_auc": float(roc_auc_score(y, escore)),
        "val_auc_treino": float(roc_auc_score(treino["y"], escore_tr)),
        "val_acerto_300": float(np.mean([y[t == c][marc[t == c] == 1].mean() for c in np.unique(t)])),
    }
    return modelo, met, {"fpr": fpr, "tpr": tpr, "matriz": confusion_matrix(y, marc, labels=[0, 1])}


def comparar(res, base, alvo, metrica="acerto_300"):
    """Comparação pareada nas mesmas janelas: diferença média, desvio, vitórias e teste de sinais.

    O p do teste de sinais supõe janelas independentes, o que não vale (os treinos se sobrepõem);
    serve como indicação de regularidade, não como teste limpo.
    """
    a = res[res["modelo"] == base].set_index("k")[metrica]
    b = res[res["modelo"] == alvo].set_index("k")[metrica]
    d = (b - a).dropna()
    vit, emp = int((d > 0).sum()), int((d == 0).sum())
    p = binomtest(vit, len(d) - emp, 0.5, alternative="greater").pvalue if len(d) > emp else float("nan")
    return {"base": base, "alvo": alvo, "metrica": metrica, "dif_media": float(d.mean()), "dif_dp": float(d.std()),
            "vitorias": vit, "empates": emp, "janelas": len(d), "p_sinais": float(p)}


def main():
    df = sem_teste_final(pd.read_csv(PROC / "bootstrap.csv"))
    ficha = json.loads((PROC / "bootstrap_ficha.json").read_text())
    feats = [f for g in ficha["features"].values() for f in g]
    assert df["t"].max() >= max(JANELAS), "bootstrap não cobre a última janela"

    mlflow.set_tracking_uri(TRACKING)
    mlflow.set_experiment(EXPERIMENTO)
    OUT.mkdir(exist_ok=True)
    linhas, curvas = [], {}
    for nome, fabrica in fabricas().items():
        with mlflow.start_run(run_name=nome) as pai:
            params = {"modelo": nome, "protocolo": "blocos_temporais_origem_expansiva", "lacuna": LACUNA,
                      "janelas": f"{JANELAS[0]}..{JANELAS[-1]} passo 2", "n_janelas": len(JANELAS),
                      "ultimo_k_selecao": ULTIMO_K_SELECAO, "teste_final": "particao teste (t 50-57) fora",
                      "n_features": 0 if fabrica is None else len(feats), "semente": SEMENTE}
            if fabrica is not None:
                params.update({f"hp_{k}": v for k, v in fabrica().get_params().items()
                               if k.count("__") <= 1 and isinstance(v, (int, float, str, bool, type(None)))})
            mlflow.log_params(params)
            mlflow.set_tag("papel", PAPEL.get(nome, "candidato"))
            res_modelo = []
            for k in JANELAS:
                r = avaliar_janela(df, feats, nome, fabrica, k)
                res_modelo.append(r)
                with mlflow.start_run(run_name=f"{nome}_k{k}", nested=True):
                    mlflow.log_params({"modelo": nome, "k": k, "n_treino": r["n_treino"], "n_teste": r["n_teste"]})
                    mlflow.log_metrics({m: r[m] for m in ["acerto_300", "acerto_100", "auc", "auc_treino",
                                                          "taxa_pos_teste"]})
                mlflow.log_metrics({m: r[m] for m in ["acerto_300", "acerto_100", "auc", "auc_treino"]}, step=k)
            rm = pd.DataFrame(res_modelo)
            mlflow.log_metrics({f"{m}_{s}": float(getattr(rm[m], s)())
                                for m in ["acerto_300", "acerto_100", "auc", "auc_treino"] for s in ["mean", "std"]})
            mlflow.log_metric("gap_auc_treino_teste", float((rm.auc_treino - rm.auc).mean()))
            modelo, met_val, curvas[nome] = avaliar_validacao(df, feats, fabrica)
            mlflow.log_metrics(met_val)
            if modelo is not None:
                mlflow.sklearn.log_model(modelo, name="modelo", input_example=df[feats].head(5),
                                         skops_trusted_types=TIPOS_CONFIAVEIS)
            linhas += res_modelo
            print(f"{nome:18s} acerto_300={rm.acerto_300.mean():.3f}±{rm.acerto_300.std():.3f} "
                  f"acerto_100={rm.acerto_100.mean():.3f} auc={rm.auc.mean():.3f}  (run {pai.info.run_id[:8]})")

    res = pd.DataFrame(linhas)
    res.to_csv(OUT / "etapas3_4_janelas.csv", index=False)
    modelos = [m for m in fabricas() if m != "persistencia"]
    comps = [comparar(res, "persistencia", m, met) for m in modelos for met in ["acerto_300", "auc"]]
    comps += [comparar(res, "logistica", m, "acerto_300") for m in modelos if m != "logistica"]
    comp = pd.DataFrame(comps)
    comp.to_csv(OUT / "etapas3_4_comparacoes.csv", index=False)
    resumo = res.groupby("modelo")[["acerto_300", "acerto_100", "auc", "auc_treino"]].agg(["mean", "std"]).round(4)
    resumo.to_csv(OUT / "etapas3_4_resumo.csv")
    figuras = graficos.gerar(res, curvas, OUT / "graficos")

    with mlflow.start_run(run_name="resumo_comparacao"):
        mlflow.log_params({"tipo": "comparacao_pareada", "base": "persistencia"})
        for f in ["etapas3_4_janelas.csv", "etapas3_4_comparacoes.csv", "etapas3_4_resumo.csv"]:
            mlflow.log_artifact(str(OUT / f))
        for f in figuras:
            mlflow.log_artifact(str(f), artifact_path="graficos")
    print(resumo.to_string())
    print(comp.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
