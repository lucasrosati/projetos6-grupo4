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
