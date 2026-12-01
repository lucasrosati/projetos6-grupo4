import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modelagem"))


def test_teste_final_separa_com_lacuna():
    import teste_final as TF
    df = pd.DataFrame({"t": range(58), "particao": ["teste" if t >= 50 else "treino" for t in range(58)]})
    treino, teste = TF.separar(df)
    assert treino["t"].max() == 48 and teste["t"].min() == 50
    with pytest.raises(AssertionError):
        TF.separar(df.assign(particao=["teste" if t >= 49 else "treino" for t in range(58)]))
