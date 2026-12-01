"""IPO, IDO e IMO (índices entomológicos da ovitrampa) contra a métrica do projeto.

IPO = armadilhas positivas / examinadas x 100; IDO = ovos / armadilhas positivas (treinamento OVT da GEVACZ);
IMO = ovos / armadilhas examinadas (literatura). Calculados por área operacional e ciclo, como a GEVACZ faz.
Mede: (1) se o IDO calculado aqui reproduz a planilha consolidada da GEVACZ; (2) quanto da variação das contagens
é do ciclo; (3) o acerto nas 300 de um escore igual ao índice da área em t, nas 13 janelas de seleção.
Não usa o teste final. Uso: uv run python modelagem/indices_entomologicos.py
"""
import unicodedata

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from avaliacao import JANELAS, OUT, PROC, comparar, sem_teste_final

RAW = PROC.parent / "raw" / "gevacz"


def norm(s):
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper().strip()


def indices(leituras, chaves):
    g = leituras.groupby(chaves)["n_ovos"]
    pos = leituras[leituras["n_ovos"] > 0].groupby(chaves)["n_ovos"]
    out = pd.DataFrame({"examinadas": g.size(), "positivas": pos.size(), "ovos": g.sum()}).fillna({"positivas": 0})
    out["ipo"] = 100 * out["positivas"] / out["examinadas"]
    out["ido"] = out["ovos"] / out["positivas"].replace(0, np.nan)
    out["imo"] = out["ovos"] / out["examinadas"]
    return out


def acerto_topo_empates(y, escore, n=300):
    """Acerto nas n primeiras com empate resolvido pela média (valor esperado de um sorteio dentro do empate)."""
    d = pd.DataFrame({"y": np.asarray(y, float), "s": np.asarray(escore, float)})
    grupos = d.groupby("s", sort=True)["y"].agg(["sum", "size"]).iloc[::-1]
    antes = grupos["size"].cumsum().shift(fill_value=0)
    usa = (n - antes).clip(lower=0).clip(upper=grupos["size"])
    return float((grupos["sum"] / grupos["size"] * usa).sum() / n)


def confere_gevacz(area_ciclo):
    """Fração das células bairro x ciclo da planilha consolidada (2024 e 2025) que o IDO daqui reproduz."""
    fr = {}
    for ano in (2024, 2025):
        s = pd.read_excel(RAW / f"OVITRAMPAS {ano}" / "CONSOLIDADOS DISTRITOS.xlsx", sheet_name=0, engine="calamine")
        s = s.melt(id_vars=["DS", "BAIRRO"], var_name="c", value_name="ido_gevacz")
        s = s[s["c"].astype(str).str.startswith("CICLO")]
        s["ido_gevacz"] = pd.to_numeric(s["ido_gevacz"], errors="coerce")
        s = s.dropna(subset=["ido_gevacz"]).assign(area=lambda d: d["BAIRRO"].map(norm),
                                                     ciclo=lambda d: d["c"].str.extract(r"(\d+)")[0].astype(int))
        aqui = area_ciclo.xs(ano, level="ano")[["ido", "imo"]]
        m = s.join(aqui, on=["area", "ciclo"], how="inner")
        ido = m["ido"].fillna(0)  # área sem armadilha positiva: a planilha anota 0
        fr[ano] = {"celulas_planilha": len(s), "celulas": len(m), "areas_sem_par": sorted(set(s["area"]) - set(m["area"])),
                   "ido_igual": float(((m["ido_gevacz"] - ido).abs() < 0.01).mean()),
                   "imo_igual": float(((m["ido_gevacz"] - m["imo"]).abs() < 0.01).mean())}
    return fr


def main():
    painel = pd.read_csv(PROC / "painel.csv", low_memory=False)
    lidas = painel[painel["leitura_valida"]].assign(area=lambda d: d["area_operacional"].map(norm))

    # 1. o IDO da GEVACZ é ovos por armadilha positiva (confere com a planilha, não com o IMO)
    conf = confere_gevacz(indices(lidas, ["ano", "area", "ciclo"]))
    for ano, c in conf.items():
        assert c["ido_igual"] > 0.9 and c["ido_igual"] > c["imo_igual"] + 0.1, (ano, c)

    # 2. cidade por ciclo e parte da variação que é do ciclo
    cidade = indices(lidas, ["t"]).reset_index()
    cidade.round(3).to_csv(OUT / "indices_cidade_ciclo.csv", index=False)
    lo = np.log1p(lidas["n_ovos"])
    eta_ciclo = float(lo.groupby(lidas["t"]).transform("mean").var() / lo.var())
    eta_area = float(lo.groupby(lidas["area"]).transform("mean").var() / lo.var())
    eta_area_ciclo = float(lo.groupby([lidas["area"], lidas["t"]]).transform("mean").var() / lo.var())
    acima100 = (lidas["n_ovos"] > 100).groupby(lidas["t"]).mean()

    # 3. escore = índice da área em t, nas 13 janelas de seleção (o rótulo é o do bootstrap)
    area_t = indices(lidas, ["area", "t"])
    boot = sem_teste_final(pd.read_csv(PROC / "bootstrap.csv"))
    boot = boot.merge(lidas[["id", "t", "area"]].drop_duplicates(["id", "t"]), on=["id", "t"], how="left")
    linhas, sem_area = [], {}
    pers = pd.read_csv(OUT / "etapas3_4_janelas.csv").query("modelo == 'persistencia'").set_index("k")["acerto_300"]
    for k in JANELAS:
        t = boot[boot["t"] == k].join(area_t[["ipo", "ido", "imo"]], on=["area", "t"])
        sem_area[k] = int(t["ido"].isna().sum())
        # dentro do ciclo, ordenar pelo percentil é ordenar pela contagem (IMO da própria armadilha) = persistência
        assert abs(acerto_topo_empates(t["y"], t["pct_t"].to_numpy(), 300) - pers[k]) < 0.01, k
        for ind in ("ipo", "ido", "imo"):
            s = t[ind].fillna(t[ind].median()).to_numpy()  # armadilha sem área lida em t: mediana do ciclo
            linhas.append({"modelo": f"{ind}_area", "k": k, "acerto_300": acerto_topo_empates(t["y"], s, 300),
                           "acerto_100": acerto_topo_empates(t["y"], s, 100), "auc": float(roc_auc_score(t["y"], s))})
    novos = pd.DataFrame(linhas)
    base = pd.concat([pd.read_csv(OUT / "etapas3_4_janelas.csv"), pd.read_csv(OUT / "regra_simples_janelas.csv")])
    res = pd.concat([novos, base[base["modelo"].isin(["persistencia", "floresta", "media4"])]], ignore_index=True)
    novos.to_csv(OUT / "indices_janelas.csv", index=False)
    comp = pd.DataFrame([comparar(res, "persistencia", f"{i}_area", m) for i in ("ipo", "ido", "imo")
                         for m in ("acerto_300", "auc")])
    comp.to_csv(OUT / "indices_comparacoes.csv", index=False)

    resumo = {"confere_gevacz": conf, "eta2_log_ovos_ciclo": eta_ciclo, "eta2_log_ovos_area": eta_area,
              "ipo_cidade_min_max": [float(cidade["ipo"].min()), float(cidade["ipo"].max())],
              "ido_cidade_min_max": [float(cidade["ido"].min()), float(cidade["ido"].max())],
              "imo_cidade_min_max": [float(cidade["imo"].min()), float(cidade["imo"].max())],
              "acima_100_por_ciclo_min_max": [float(acima100.min()), float(acima100.max())],
              "ipo_area_ciclo_frac_100": float((area_t["ipo"] == 100).mean()),
              "ciclos": int(cidade["t"].nunique()), "eta2_log_ovos_area_ciclo": eta_area_ciclo,
              "linhas_sem_area_por_janela_max": max(sem_area.values())}
    pd.Series(resumo).to_json(OUT / "indices_resumo.json", force_ascii=False, indent=1)
    print(pd.Series(resumo).to_string())
    print(res.groupby("modelo")[["acerto_300", "acerto_100", "auc"]].mean().round(4).to_string())
    print(comp.round(4).to_string(index=False))


if __name__ == "__main__":
    # autoteste do desempate: 4 linhas, 2 empatadas na fronteira do topo 2
    assert acerto_topo_empates([1, 0, 1, 0], [3, 2, 2, 1], 2) == 0.75
    main()
