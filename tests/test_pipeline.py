import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import assinante, inferencia  # noqa: E402


def test_assinante_recusa_leitura_malformada():
    ok = {"id": "REC1001", "ano": 2026, "ciclo": 5, "t": 52, "ds": "I", "dt_coleta": "2026-03-01", "n_ovos": 10.0,
          "obs": None, "leitura_valida": True, "extra": "ignorado"}
    assert "extra" not in assinante.validar(ok)
    with pytest.raises(ValueError):
        assinante.validar({k: v for k, v in ok.items() if k != "n_ovos"})
    with pytest.raises(ValueError):
        assinante.validar(ok | {"t": "52"})


def test_ranking_pe_media_das_armadilhas_no_raio():
    linhas = pd.DataFrame({"id": ["A", "B", "C"], "escore": [0.9, 0.1, 0.6]})
    ovt = pd.DataFrame({"id": ["A", "B", "C"], "x": [0.0, 400.0, 5000.0], "y": [0.0, 0.0, 0.0]})
    edl = pd.DataFrame({"id_pe": ["P1", "P2", "P3"], "x": [0.0, 5000.0, 20000.0], "y": [0.0, 0.0, 0.0],
                        "coord_ok": [True, True, True], "retirada": [False, False, False]})
    r = inferencia.ranking_pe(linhas, ovt, edl).set_index("id_pe")
    assert "P3" not in r.index  # sem armadilha a 500 m fica fora
    assert np.isclose(r.loc["P1", "escore"], 0.5) and r.loc["P1", "n_armadilhas"] == 2
    assert r.loc["P2", "posicao"] == 1 and r.loc["P1", "posicao"] == 2


def test_mapa_por_bairro_nao_expoe_armadilha():
    import json

    from api.main import SEM_BAIRRO, _registros, por_bairro
    ovt = pd.DataFrame({"id": list("ABCDEFGH"), "ds": ["I"] * 5 + ["II", "II", None],
                        "bairro_oficial": ["X"] * 5 + ["Y", "Y", None],
                        "lat": [0.0, 1.0, 2.0, 3.0, 4.0, 9.0, 9.0, 5.0], "lon": [0.0] * 8,
                        "coord_ok": [True] * 5 + [True, True, True]})
    lista = ovt.loc[[0, 5, 7], ["id", "bairro_oficial"]]  # uma de X, uma de Y, uma sem bairro
    b = por_bairro(lista, ovt, minimo=5).set_index("bairro_oficial")
    assert b.loc["X", "lat"] == 2.0  # centro das 5 armadilhas de X, não a posição da armadilha listada (0.0)
    assert b.loc["X", "na_lista"] == 1 and b.loc["X", "armadilhas"] == 5 and b.loc["X", "pct_do_bairro"] == 20.0
    assert pd.isna(b.loc["Y", "lat"])  # só 2 georreferenciadas: fica fora do mapa
    assert pd.isna(b.loc[SEM_BAIRRO, "lat"]) and b.loc[SEM_BAIRRO, "na_lista"] == 1
    json.dumps(_registros(b.reset_index()), allow_nan=False)  # NaN viraria erro 500 na API
