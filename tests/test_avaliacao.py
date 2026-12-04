import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modelagem"))
import avaliacao as A  # noqa: E402

def test_acerto_topo():
    assert A.acerto_topo([1, 0, 1, 0], [0.9, 0.8, 0.1, 0.2], 2) == 0.5
    assert A.acerto_topo([0, 1, 1], [0.5, 0.5, 0.9], 2) == 0.5  # empate resolvido pela ordem das linhas


def test_janela_respeita_lacuna_do_rotulo():
    df = pd.DataFrame({"t": range(30)})
    treino, teste = A.janela(df, 24)
    assert treino["t"].max() == 22 and set(teste["t"]) == {24}
    # o rótulo da última linha de treino (t + 2) é no máximo o próprio ciclo de teste
    assert treino["t"].max() + 2 <= 24


def test_janelas_de_selecao_param_no_ciclo_48():
    assert len(A.JANELAS) == 13 and A.JANELAS[0] == 24 and A.JANELAS[-1] == A.ULTIMO_K_SELECAO == 48


def test_janela_no_teste_final_e_recusada():
    with pytest.raises(ValueError, match="teste final"):
        A.janela(pd.DataFrame({"t": range(60)}), 50)


def test_sem_teste_final_remove_a_particao_e_barra_sobreposicao():
    df = pd.DataFrame({"t": [46, 48, 50, 57], "particao": ["validacao", "lacuna", "teste", "teste"]})
    assert A.sem_teste_final(df)["t"].tolist() == [46, 48]
    invadindo = pd.DataFrame({"t": [40, 48], "particao": ["treino", "teste"]})
    with pytest.raises(ValueError, match="invade"):
        A.sem_teste_final(invadindo)


def test_modelos_da_disciplina_ficam_fora_da_lista_congelada():
    import modelos_disciplina as M
    assert set(M.fabricas_disciplina()) == {"knn", "adaboost", "mlp"}
    assert not set(M.fabricas_disciplina()) & set(A.fabricas())
    assert set(A.fabricas()) == {"persistencia", "logistica", "arvore", "floresta", "gradient_boosting"}
