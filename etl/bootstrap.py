"""Monta o bootstrap dataset a partir das tabelas de data/processed/ (gere-as com etl/consolida.py).

Unidade: ovitrampa i observada no ciclo t (leitura válida em t).
Alvo: y = 1 se a contagem de i em t+2 ficar acima do percentil 75 das leituras do ciclo t+2.
  t+2 porque a leitura de t só fica digitada ~15 dias depois (um ciclo inteiro); prever t+1
  seria prever um ciclo que já está em campo quando o dado chega.
Variáveis: 18, todas calculadas só com informação disponível até t (ver FEATURES).
Saída: data/processed/bootstrap.csv e bootstrap_ficha.json.
Uso: uv run python etl/bootstrap.py
"""
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

PROC = Path("data/processed")
HORIZONTE = 2
RAIO_M = 500  # alcance de voo do Aedes usado como vizinhança
JANELA = 4  # ciclos de histórico (~2 meses)
FALHAS = {"F", "E", "R", "D"}

FEATURES = {
    "historico_proprio": ["pct_t", "log_ovos_t", "pct_lag1", "pct_lag2", "pct_media4", "pct_max4", "n_leituras"],
    "vizinhanca": ["viz_pct_media", "viz_pct_max", "viz_n_lidas", "viz_frac_alerta"],
    "operacao": ["falhas4", "recuperada_t"],
    "edl": ["edl_dist_m", "edl_n500"],
    "espaco": ["x_km", "y_km"],
    "tempo": ["ciclo_ano"],
}


def matriz(painel, col, ids, T):
    """Tabela larga ovitrampa x ciclo (NaN onde não houve leitura)."""
    m = painel.pivot_table(index="id", columns="t", values=col, aggfunc="first")
    return m.reindex(index=ids, columns=range(T)).to_numpy(dtype=float)


def janela(m, k, fn):
    """Agrega as colunas t-k+1..t de cada linha, ignorando NaN."""
    out = np.full(m.shape, np.nan)
    for t in range(m.shape[1]):
        bloco = m[:, max(0, t - k + 1) : t + 1]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)  # janela toda NaN -> NaN, sem aviso
            out[:, t] = fn(bloco, axis=1)
    return out


def lag(m, k):
    out = np.full(m.shape, np.nan)
    out[:, k:] = m[:, :-k]
    return out


def vizinhos(xy, raio):
    """Lista de vizinhos (índices) a até `raio` metros, sem a própria armadilha."""
    d = np.sqrt(((xy[:, None, :] - xy[None, :, :]) ** 2).sum(-1))
    np.fill_diagonal(d, np.inf)
    return [np.flatnonzero(row <= raio) for row in d]


# Como datar os PEs sem data de instalação na planilha. O primeiro é o adotado; os outros são
# cenários de simulação para medir quanto a escolha pesa (modelagem/cenarios_edl.py).
CENARIOS_EDL = ("primeira_contagem", "inicio_programa", "mediana_conhecida", "sem_data_inativa")


def instalacao_modelo(pe, primeira_t, dist, datas_ciclo, cenario="primeira_contagem"):
    """(data de instalação usada pelo modelo, flag de imprecisão) por PE.

    primeira_contagem (orientação de 09/11/2026): PE sem data entra na data da primeira contagem de ovos de
    alguma armadilha a até RAIO_M dele; sem armadilha no raio, na primeira contagem da série.
    inicio_programa: na menor data conhecida da planilha. mediana_conhecida: na mediana das datas conhecidas.
    sem_data_inativa: o PE sem data nunca conta.
    A flag marca a data imputada e também a anotada só com o mês ('JULHO DE 2026' vira dia 1).
    primeira_t: 1º ciclo com leitura de cada armadilha (T se nunca lida); dist: armadilha x PE, em metros.
    """
    inst = pe["dt_instalacao"].to_numpy(dtype="datetime64[ns]")
    dc = np.asarray(datas_ciclo, dtype="datetime64[ns]")
    sem = np.isnat(inst)
    imprecisa = sem | ~pe["dt_instalacao_exata"].fillna(False).to_numpy(dtype=bool)
    conhecidas = inst[~sem]
    if cenario == "primeira_contagem":
        T = len(dc)
        t0 = np.where(dist <= RAIO_M, primeira_t[:, None], T).min(0) if dist.size else np.full(len(pe), T)
        imput = dc[np.where(t0 >= T, 0, t0)]
    elif cenario == "inicio_programa":
        imput = np.full(len(pe), conhecidas.min() if len(conhecidas) else np.datetime64("NaT", "ns"), dtype="datetime64[ns]")
    elif cenario == "mediana_conhecida":
        med = np.sort(conhecidas)[len(conhecidas) // 2] if len(conhecidas) else np.datetime64("NaT", "ns")
        imput = np.full(len(pe), med, dtype="datetime64[ns]")
    elif cenario == "sem_data_inativa":
        imput = np.full(len(pe), np.datetime64("NaT", "ns"), dtype="datetime64[ns]")
    else:
        raise ValueError(f"cenário de EDL desconhecido: {cenario}")
    return np.where(sem, imput, inst), imprecisa


def edl_ativa_ate(inst, datas_ciclo):
    """Máscara PE x ciclo: o PE conta como ativo se instalado até a data do ciclo (NaT nunca conta)."""
    dc = np.asarray(datas_ciclo, dtype="datetime64[ns]")
    return np.asarray(inst, dtype="datetime64[ns]")[:, None] <= dc[None, :]


def montar(painel, ovt, edl, raio_viz=RAIO_M, cenario_edl="primeira_contagem", so_rotulados=True):
    """(linhas, vizinhos, instalação por PE).

    so_rotulados=False mantém as linhas dos últimos ciclos, ainda sem rótulo (y = -1), para a inferência.

    raio_viz muda só o bloco de vizinhança (experimento da etapa 5); a EDL fica sempre a RAIO_M.
    cenario_edl escolhe como datar os PEs sem data (ver CENARIOS_EDL).
    """
    # Percentil e corte do alvo usam a cidade inteira; só depois ficam as armadilhas com coordenada.
    painel = painel.copy()
    v = painel["leitura_valida"]
    painel.loc[v, "pct"] = painel[v].groupby("t")["n_ovos"].rank(pct=True)
    p75 = painel[v].groupby("t")["n_ovos"].quantile(0.75)
    painel = painel[painel["id"].isin(ovt.loc[ovt["coord_ok"], "id"])].copy()
    v = painel["leitura_valida"]
    painel["falha"] = (~v & painel["obs"].isin(FALHAS)).astype(float)
    painel["rec"] = (painel["obs"] == "REC").astype(float)

    ids = sorted(painel["id"].unique())
    T = int(painel["t"].max()) + 1
    O, P = matriz(painel, "n_ovos", ids, T), matriz(painel, "pct", ids, T)
    F, R = np.nan_to_num(matriz(painel, "falha", ids, T)), np.nan_to_num(matriz(painel, "rec", ids, T))

    # Rótulo: acima do p75 do próprio ciclo t+2 (corte relativo neutraliza a sazonalidade).
    Y = np.where(np.isnan(O), np.nan, (O > p75.reindex(range(T)).to_numpy()[None, :]).astype(float))
    Y = np.concatenate([Y[:, HORIZONTE:], np.full((len(ids), HORIZONTE), np.nan)], axis=1)

    o = ovt.set_index("id").loc[ids]
    xy = o[["x", "y"]].to_numpy()
    viz = vizinhos(xy, raio_viz)
    VM, VX, VN, VA = (np.full(P.shape, np.nan) for _ in range(4))
    for i, nb in enumerate(viz):
        if len(nb) == 0:
            continue
        sub = P[nb]
        lidas = ~np.isnan(sub)
        n = lidas.sum(0)
        VN[i] = n
        with np.errstate(all="ignore"):
            VM[i] = np.where(n > 0, np.nansum(sub, 0) / n, np.nan)
            VX[i] = np.where(n > 0, np.nanmax(np.where(lidas, sub, -1), 0), np.nan)
            VA[i] = np.where(n > 0, (sub > 0.75).sum(0) / n, np.nan)

    ciclos = painel.groupby("t").agg(ano=("ano", "first"), ciclo=("ciclo", "first"), data=("dt_coleta", "median"))
    datas = ciclos["data"].reindex(range(T)).ffill().to_numpy()
    pe = edl[edl["coord_ok"] & ~edl["retirada"]].reset_index(drop=True)
    dist = np.sqrt(((xy[:, None, :] - pe[["x", "y"]].to_numpy(dtype=float)[None, :, :]) ** 2).sum(-1))  # ovt x PE
    lida = ~np.isnan(O)
    inst, imprecisa = instalacao_modelo(pe, np.where(lida.any(1), lida.argmax(1), T), dist, datas, cenario_edl)
    ativo = edl_ativa_ate(inst, datas)
    n_edl = pe["n_edl"].to_numpy(dtype=float)
    ED = np.full(P.shape, np.nan)
    EN, EI = np.zeros(P.shape), np.zeros(P.shape)
    for t in range(T):
        a = ativo[:, t]
        if a.any():
            perto = (dist[:, a] <= RAIO_M) * n_edl[a]
            ED[:, t] = dist[:, a].min(1)
            EN[:, t] = perto.sum(1)
            EI[:, t] = (perto * imprecisa[a]).sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        EI = np.where(EN > 0, EI / EN, 0.0)  # fração das EDLs a até RAIO_M com data imprecisa (não é variável)

    cols = {
        "pct_t": P, "log_ovos_t": np.log1p(O), "pct_lag1": lag(P, 1), "pct_lag2": lag(P, 2),
        "pct_media4": janela(P, JANELA, np.nanmean), "pct_max4": janela(P, JANELA, np.nanmax),
        "n_leituras": np.cumsum(~np.isnan(O), axis=1).astype(float),
        "viz_pct_media": VM, "viz_pct_max": VX, "viz_n_lidas": VN, "viz_frac_alerta": VA,
        "falhas4": janela(F, JANELA, np.sum), "recuperada_t": R,
        "edl_dist_m": ED, "edl_n500": EN, "edl_frac_imprecisa": EI,
        "x_km": np.repeat(xy[:, :1] / 1000, T, 1), "y_km": np.repeat(xy[:, 1:] / 1000, T, 1),
        "ciclo_ano": np.repeat(ciclos["ciclo"].reindex(range(T)).to_numpy()[None, :], len(ids), 0).astype(float),
        "y": Y,
    }
    ii, tt = np.meshgrid(np.arange(len(ids)), np.arange(T), indexing="ij")
    df = pd.DataFrame({"id": np.array(ids)[ii.ravel()], "t": tt.ravel(), **{k: m.ravel() for k, m in cols.items()}})
    df = df[df["log_ovos_t"].notna() & (df["y"].notna() | (not so_rotulados))].copy()  # leitura em t (e rótulo)
    df["y"] = df["y"].fillna(-1).astype(int)
    df = df.merge(ciclos[["ano", "ciclo"]], left_on="t", right_index=True)
    df.insert(1, "ds", o.loc[df["id"], "ds"].to_numpy())
    instalacao = pe[["id_pe"]].assign(dt_instalacao_modelo=inst, instalacao_imprecisa=imprecisa,
                                      t_ativo=np.where(ativo.any(1), ativo.argmax(1), np.nan), cenario_edl=cenario_edl)
    return df.sort_values(["t", "id"]).reset_index(drop=True), viz, instalacao


def particionar(df, n_val=8, n_teste=8):
    """Partição temporal: o rótulo de uma linha de treino (t+2) nunca cai no período seguinte.

    As linhas cujo rótulo atravessa a fronteira ficam como 'lacuna' e não entram em lugar nenhum.
    """
    ts = sorted(df["t"].unique())
    s0, v0 = ts[-n_teste], ts[-n_teste - n_val]
    lab = df["t"] + HORIZONTE
    df["particao"] = np.select(
        [lab < v0, (df["t"] >= v0) & (lab < s0), df["t"] >= s0], ["treino", "validacao", "teste"], "lacuna"
    )
    return df


def main():
    painel = pd.read_csv(PROC / "painel.csv", parse_dates=["dt_coleta"], low_memory=False)
    ovt = pd.read_csv(PROC / "ovitrampas.csv")
    edl = pd.read_csv(PROC / "edl.csv", parse_dates=["dt_instalacao"])
    df, viz, instalacao = montar(painel, ovt, edl)
    df = particionar(df)
    df.to_csv(PROC / "bootstrap.csv", index=False)
    instalacao.to_csv(PROC / "edl_instalacao.csv", index=False)

    nv = np.array([len(n) for n in viz])
    feats = [f for g in FEATURES.values() for f in g]
    part = df.groupby("particao").agg(linhas=("y", "size"), taxa_pos=("y", "mean"), t_min=("t", "min"), t_max=("t", "max"),
                                      ovitrampas=("id", "nunique"))
    ficha = {
        "linhas": len(df), "ovitrampas": int(df["id"].nunique()), "n_features": len(feats), "features": FEATURES,
        "alvo": f"contagem em t+{HORIZONTE} acima do p75 do ciclo", "taxa_positivos": round(float(df["y"].mean()), 4),
        "particoes": part.round(4).to_dict(orient="index"),
        "ovt_teste_sem_treino": len(set(df.loc[df["particao"] == "teste", "id"]) - set(df.loc[df["particao"] == "treino", "id"])),
        "grade": {"raio_m": RAIO_M, "vizinhos_media": round(float(nv.mean()), 1), "isoladas_pct": round(float((nv == 0).mean() * 100), 2)},
        "nulos_pct": (df[feats].isna().mean() * 100).round(1).to_dict(),
        "edl": {"cenario": "primeira_contagem", "pe_ativos_com_coord": len(instalacao),
                "pe_data_imprecisa": int(instalacao["instalacao_imprecisa"].sum()),
                "linhas_com_edl_imprecisa_pct": round(float((df["edl_frac_imprecisa"] > 0).mean() * 100), 1)},
    }
    (PROC / "bootstrap_ficha.json").write_text(json.dumps(ficha, ensure_ascii=False, indent=2, default=int))
    print(json.dumps(ficha, ensure_ascii=False, indent=2, default=int))


if __name__ == "__main__":
    main()
