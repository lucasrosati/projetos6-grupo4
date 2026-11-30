import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modelagem"))


def test_ablacao_remove_blocos_de_forma_cumulativa():
    import ablacao as AB
    blocos = {"historico_proprio": ["a"], "vizinhanca": ["v"], "operacao": ["o"], "edl": ["e"], "espaco": ["x"],
              "tempo": ["c"]}
    confs = dict(AB.configuracoes(blocos))
    assert list(confs) == ["completo", "sem_vizinhanca", "sem_vizinhanca_edl", "sem_vizinhanca_edl_operacao",
                           "sem_vizinhanca_edl_operacao_espaco"]
    assert sorted(confs["sem_vizinhanca_edl_operacao_espaco"]) == ["a", "c"]


def test_ablacao_isolada_tira_um_bloco_por_vez():
    import ablacao as AB
    blocos = {"historico_proprio": ["a"], "vizinhanca": ["v"], "operacao": ["o"], "edl": ["e"], "espaco": ["x"],
              "tempo": ["c"]}
    confs = dict(AB.configuracoes(blocos, "isolada"))
    assert list(confs) == ["completo", "sem_edl", "sem_operacao", "sem_espaco"]
    assert sorted(confs["sem_edl"]) == ["a", "c", "o", "v", "x"]


def test_pe_agrega_escore_e_fracao_real_das_armadilhas_no_raio():
    import numpy as np
    import pe as PE
    pe_xy = np.array([[0.0, 0.0], [10_000.0, 0.0]])
    ovt_xy = np.array([[100.0, 0.0], [0.0, 400.0], [0.0, 600.0]])
    M = PE.incidencia(pe_xy, ovt_xy, raio=500)
    assert M.tolist() == [[True, True, False], [False, False, False]]
    escore, real, n = PE.agregar(M, np.array([0.2, 0.6, 1.0]), np.array([1.0, 0.0, 1.0]))
    assert n.tolist() == [2, 0] and escore[0] == 0.4 and real[0] == 0.5 and np.isnan(escore[1])


def test_pe_acerto_nas_primeiras_usa_corte_relativo():
    import numpy as np
    import pe as PE
    real = np.array([0.9, 0.1, 0.2, 0.3, 0.8, 0.0, 0.4, 0.5])  # críticos (top 25%): 0.9 e 0.8
    assert PE.criticos(real).tolist() == [1, 0, 0, 0, 1, 0, 0, 0]
    met = PE.metricas_pe(real.copy(), real)  # escore perfeito
    assert met["acerto_pe_20"] == 0.25 and met["auc_pe"] == 1.0  # só 8 PEs: top-20 inclui todos


def test_clima_acumula_so_ate_a_coleta():
    import numpy as np
    import clima_exp as CE

    d = pd.DataFrame({"ds": "I", "data": pd.date_range("2024-01-01", periods=40), "chuva_mm": 1.0, "temp_c": 25.0})
    d.loc[d["data"] > "2024-01-31", "chuva_mm"] = 100.0  # chuva depois da coleta não pode entrar
    datas = pd.to_datetime(["2024-01-31", "2024-01-10"]).to_numpy()
    assert list(CE.acumulado(d, np.array(["I", "I"]), datas, 15, "chuva_mm")) == [15.0, 10.0]
