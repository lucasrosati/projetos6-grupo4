import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "etl"))
import bootstrap as B  # noqa: E402
import consolida as C  # noqa: E402


@pytest.mark.parametrize("raw, esperado", [
    ("ROS/2001", "ROS2001"), ("REC 1001", "REC1001"), ("ir4001", "IRE4001"), ("MG5003", "MGR5003"),
    ("VAR74145", "VAR4145"), ("MCX7027", "MCZ7027"), ("MCX7001", "MCX7001"), ("RECUPERADA", None), ("QTD. OVOS", None),
])
def test_canon_id(raw, esperado):
    assert C.canon_id(raw) == esperado


@pytest.mark.parametrize("v, kind, esperado", [
    ("-8.059653", "lat", -8.059653), (-34.89366, "lon", -34.89366), (80137209, "lat", -8.0137209),
    (-349153850.0, "lon", -34.915385), ("8 0803258", "lat", -8.0803258), ("-34,9161552", "lon", -34.9161552),
    ("8. 0194858", "lat", -8.0194858), ("8º4'52.59\"S", "lat", -(8 + 4 / 60 + 52.59 / 3600)),
])
def test_parse_coord(v, kind, esperado):
    assert C.parse_coord(v, kind) == pytest.approx(esperado, abs=1e-7)


def test_parse_coord_invalido():
    assert math.isnan(C.parse_coord("S/I", "lat"))


def test_parse_pair_celula_unica_e_troca():
    assert C.parse_pair("-7.9942062,  -34.9398246", None) == pytest.approx((-7.9942062, -34.9398246))
    assert C.parse_pair("-34°55'45.289\"W", "-8°4'23.486\"S")[0] == pytest.approx(-8.07319, abs=1e-4)


def test_parse_instalacao():
    assert C.parse_instalacao("Responsabilidade do DS5 - Instalada em 19/03/2026") == (pd.Timestamp(2026, 3, 19), True)
    assert C.parse_instalacao("JULHO DE 2026") == (pd.Timestamp(2026, 7, 1), False)  # só o mês: imprecisa
    assert pd.isna(C.parse_instalacao("RETIRADA")[0])


def test_corrigir_ano_so_fora_da_virada():
    dt = pd.Series(pd.to_datetime(["2026-11-27", "2026-01-14", "2025-11-13", "2025-02-02"]))
    novo, mudou = C.corrigir_ano(dt, pd.Series([2025, 2025, 2025, 2024]))
    assert list(novo.dt.strftime("%Y-%m-%d")) == ["2025-11-27", "2026-01-14", "2025-11-13", "2025-02-02"]
    assert list(mudou) == [True, False, False, False]


def _toy(ovos, **kw):
    """Painel sintético: 3 armadilhas distantes (sem vizinhos), T ciclos, ovos[i][t]."""
    ids = ["AAA1001", "BBB1001", "CCC1001"]
    linhas = [dict(id=ids[i], t=t, ano=2024, ciclo=t + 1, dt_coleta=pd.Timestamp(2024, 1, 1) + pd.Timedelta(days=15 * t),
                   n_ovos=float(v), leitura_valida=True, obs=None)
              for i, serie in enumerate(ovos) for t, v in enumerate(serie)]
    ovt = pd.DataFrame(dict(id=ids, ds=["I"] * 3, coord_ok=True, x=[0.0, 5000.0, 10000.0], y=[0.0, 0.0, 0.0]))
    edl = pd.DataFrame(columns=["id_pe", "coord_ok", "retirada", "x", "y", "n_edl", "dt_instalacao",
                                "dt_instalacao_exata"]).astype(
        {"coord_ok": bool, "retirada": bool, "dt_instalacao": "datetime64[ns]", "dt_instalacao_exata": bool})
    df, _, _ = B.montar(pd.DataFrame(linhas), ovt, edl, **kw)
    return df.set_index(["id", "t"]).sort_index()


def test_rotulo_mira_t_mais_2_e_sem_vazamento():
    base = [[10, 50, 90, 20, 70, 30], [40, 10, 10, 80, 10, 60], [5, 30, 60, 50, 90, 10]]
    a = _toy(base)
    # y em t é a posição da armadilha no ciclo t+2 (acima do p75 das três leituras).
    for (oid, t), row in a.iterrows():
        i = ["AAA1001", "BBB1001", "CCC1001"].index(oid)
        col = [s[t + 2] for s in base]
        assert row["y"] == int(col[i] > np.percentile(col, 75))
    assert a.index.get_level_values("t").max() == len(base[0]) - 1 - B.HORIZONTE

    # Mudar o futuro (t >= 3) não pode alterar nenhuma variável de linhas com t <= 2.
    futuro = [s[:3] + [999, 1, 500] for s in base]
    b = _toy(futuro)
    feats = [f for g in B.FEATURES.values() for f in g]
    pd.testing.assert_frame_equal(a.loc[pd.IndexSlice[:, :2], feats], b.loc[pd.IndexSlice[:, :2], feats])


def test_instalacao_primeira_contagem_e_flag():
    """PE sem data entra na 1ª contagem do raio; data só com mês fica exata=False; os dois ganham a flag."""
    pe = pd.DataFrame(dict(dt_instalacao=pd.to_datetime([None, "2024-02-20", "2024-03-01", None]),
                           dt_instalacao_exata=[False, True, False, False]))
    datas = pd.date_range("2024-01-01", periods=6, freq="15D").to_numpy()
    primeira_t = np.array([3, 1])  # armadilha 0 lida desde t=3, armadilha 1 desde t=1
    dist = np.array([[100, 100, 100, 9000], [400, 9000, 9000, 9000]], dtype=float)  # armadilha x PE
    inst, imp = B.instalacao_modelo(pe, primeira_t, dist, datas)
    assert inst[0] == datas[1]  # menor 1ª contagem entre as armadilhas a até 500 m
    assert inst[3] == datas[0]  # sem armadilha no raio: 1ª contagem da série
    assert inst[1] == np.datetime64("2024-02-20")  # data da planilha é mantida
    assert list(imp) == [True, False, True, True]
    ativo = B.edl_ativa_ate(inst, datas)
    assert not ativo[0, 0] and ativo[0, 1:].all()
    inst2, _ = B.instalacao_modelo(pe, primeira_t, dist, datas, "sem_data_inativa")
    assert not B.edl_ativa_ate(inst2, datas)[[0, 3]].any()


def test_inferencia_mantem_ultimos_ciclos_sem_rotulo():
    base = [[10, 50, 90, 20, 70, 30], [40, 10, 10, 80, 10, 60], [5, 30, 60, 50, 90, 10]]
    rot, todos = _toy(base), _toy(base, so_rotulados=False)
    assert todos.index.get_level_values("t").max() == 5 and (todos.xs(5, level="t")["y"] == -1).all()
    feats = [f for g in B.FEATURES.values() for f in g]
    pd.testing.assert_frame_equal(todos.loc[rot.index, feats + ["y"]], rot[feats + ["y"]])
