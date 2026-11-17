"""Consolida os dados brutos da GEVACZ (2024-2026) em tabelas limpas.

Entrada: data/raw/gevacz/ (conteúdo do .rar da GEVACZ).
Saída em data/processed/:
  painel.csv       uma linha por ovitrampa x ciclo (leitura ou falha de coleta)
  ovitrampas.csv   cadastro: DS, bairro declarado, coordenadas, bairro oficial
  edl.csv          pontos estratégicos com EDL
  relatorio_etl.json  contagens para conferência

Nomes de agentes, técnicos e endereços ficam de fora das saídas (dado pessoal).
Uso: uv run python etl/consolida.py
"""
import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
import shapefile
from pyproj import Transformer
from shapely import STRtree
from shapely.geometry import Point, shape

RAW = Path("data/raw/gevacz")
OUT = Path("data/processed")
SHP_BAIRROS = RAW / "BASE Distritos sanitários shapefile" / "Distrito_Sanitário 24-09-14.shp"

# Prefixos que mudaram em 2026; o cadastro de 2026 é a referência.
ID_RENAME = {"EM": "EME", "IR": "IRE", "MC": "MCN", "MG": "MGR", "ND": "NDT", "VG": "VGM", "ZU": "ZUM"}
OBS_CODES = {"F", "E", "R", "D", "REC"}
TO_UTM = Transformer.from_crs("EPSG:4674", "EPSG:31985", always_xy=True)  # SIRGAS 2000 -> UTM 25S
MARGEM_M = 300  # tolerância fora dos polígonos de bairro (pontos na divisa)


def canon_id(v):
    """Normaliza o ID da ovitrampa para o padrão do cadastro 2026 (ex.: 'ROS/2001' -> 'ROS2001')."""
    s = re.sub(r"[^A-Z0-9]", "", str(v).upper())
    m = re.fullmatch(r"([A-Z]{2,3})(\d{4,5})", s)
    if not m:
        return None
    p, n = m.groups()
    if p == "VAR" and len(n) == 5 and n.startswith("74"):
        n = n[1:]  # V. UR-7 era digitado 'VAR7 4145'; em 2026 é VAR4145
    if len(n) != 4:
        return None
    if p == "MCX" and "7026" <= n <= "7030":
        p = "MCZ"  # em 2026 essas cinco da Macaxeira ganharam prefixo próprio
    return ID_RENAME.get(p, p) + n


_DMS = re.compile(r"(\d+)\s*[º°]\s*(\d+)\s*['’′]\s*([\d.,]+)")


def parse_coord(v, kind):
    """Converte as grafias de coordenada da GEVACZ em graus decimais (negativos: Recife é S/W).

    Aceita decimal com vírgula ou espaço, sinal ausente, ponto decimal perdido
    (80137209 -> 8.0137209) e grau/minuto/segundo. Retorna NaN se não reconhecer.
    """
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return math.nan
    if isinstance(v, (int, float, np.integer, np.floating)):
        x = abs(float(v))
    else:
        s = str(v).strip()
        m = _DMS.search(s)
        if m:
            d, mi, se = m.groups()
            return -(int(d) + int(mi) / 60 + float(se.replace(",", ".")) / 3600)
        s = re.sub(r"\s+", "", s).replace(",", ".").lstrip("-")
        try:
            x = float(s)
        except ValueError:
            return math.nan
    if x > (90 if kind == "lat" else 180):
        digits = str(int(round(x))) if x == int(x) else str(x).replace(".", "")
        k = 1 if kind == "lat" else 2  # parte inteira: 7/8 para latitude, 34/35 para longitude
        x = float(digits[:k] + "." + digits[k:])
    return -x


def parse_pair(a, b):
    """Par (lat, lon) de uma linha, tratando célula única 'lat, lon' e colunas trocadas."""
    if isinstance(a, str) and (m := re.fullmatch(r"\s*(-?\d+\.\d+)\s*[,;]\s*(-?\d+\.\d+)\s*", a)):
        a, b = m.groups()
    lat, lon = parse_coord(a, "lat"), parse_coord(b, "lon")
    if lat < -30 and -10 < lon < 0:
        lat, lon = lon, lat
    return lat, lon


def _norm_obs(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    s = re.sub(r"\s+", "", str(v).upper()).strip(".")
    if not s:
        return None
    if s.startswith("REC"):
        return "REC"  # 'REC-2026', 'REC-2025': recuperada, com o ano anotado
    return s if s in OBS_CODES else "OUTRO"


def _ovos(v):
    """Contagem de ovos; códigos de ocorrência digitados na coluna de ovos voltam como obs."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return math.nan, None
    if isinstance(v, (int, float, np.integer, np.floating)):
        return (float(v), None) if v >= 0 else (math.nan, None)
    s = str(v).strip().upper()
    if _norm_obs(s) in OBS_CODES:
        return math.nan, _norm_obs(s)
    s = s.replace(".", "").replace(",", "")
    return (float(s), None) if s.isdigit() else (math.nan, None)


def _find_row(df, pred, limit=40):
    for i in range(min(limit, len(df))):
        cells = df.iloc[i].fillna("").astype(str).str.strip().str.upper()
        if pred(cells):
            return i
    raise ValueError("cabeçalho não encontrado")


def ler_planilhas_antigas(ano):
    """Planilhas 2024/2025: uma aba por área, cada ciclo em 3 colunas (DATA, NÚMERO OVOS, OBS)."""
    linhas = []
    for f in sorted((RAW / f"OVITRAMPAS {ano}").glob("Planilha OVT DS-*.xls")):
        ds = f.stem.split("DS-")[1]
        for aba, df in pd.read_excel(f, sheet_name=None, header=None, engine="calamine").items():
            h = _find_row(df, lambda c: (c == "DATA").any() and c.str.contains("OVOS").any())
            hdr = df.iloc[h].fillna("").astype(str).str.strip().str.upper()
            idc = next(c for c, v in hdr.items() if "OVT" in v)
            ciclos = {
                c: int(re.search(r"\d+", str(v)).group())
                for c, v in df.iloc[h - 1].items()
                if re.match(r"\s*CICLO\s*\d+", str(v), re.I)
            }
            cols = sorted(ciclos)
            # Há rótulos em branco em algumas abas; o que não pode mudar é o bloco de 3 colunas.
            if any(b - a != 3 for a, b in zip(cols, cols[1:])) or any(
                hdr[c] not in ("DATA", "") or hdr[c + 1] not in ("", "NÚMERO OVOS") for c in cols
            ):
                raise ValueError(f"layout inesperado em {f.name}/{aba}")
            for _, row in df.iloc[h + 1 :].iterrows():
                oid = canon_id(row[idc])
                if not oid:
                    continue
                for c, ciclo in ciclos.items():
                    dt, (ov, obs_ov), obs = row[c], _ovos(row[c + 1]), _norm_obs(row[c + 2])
                    if pd.isna(dt) and math.isnan(ov) and not obs and not obs_ov:
                        continue
                    linhas.append(dict(id=oid, ano=ano, ciclo=ciclo, ds=ds, area_operacional=aba.strip(),
                                       dt_coleta=dt, n_ovos=ov, obs=obs or obs_ov, fonte=f"{ano}/{f.name}"))
    return pd.DataFrame(linhas)


def ler_planilha_2026():
    """Planilha geral 2026: uma linha por leitura, com a cadeia completa de datas."""
    f = next((RAW / "OVITRAMPAS 2026").glob("*.xlsx"))
    df = pd.read_excel(f, sheet_name="CICLO 1", engine="calamine")
    obs_col = next(c for c in df.columns if str(c).startswith("OBS"))
    ov = df["N_OVOS"].map(_ovos)
    out = pd.DataFrame({
        "id": df["ID_OVT"].map(canon_id),
        "ano": df["Ano"],
        "ciclo": df["CICLOS"],
        "ds": df["DS"].astype(str).str.strip(),
        "area_operacional": df["BAIRRO_AREA"].astype(str).str.strip(),
        "dt_coleta": df["DT_COLETA"],
        "n_ovos": ov.map(lambda t: t[0]),
        "obs": [_norm_obs(o) or t[1] for o, t in zip(df[obs_col], ov)],
        "fonte": f"2026/{f.name}",
    })
    for c in ["DT_ENTREGA_APOIO", "DT_ENTREGA_LAB", "DT_LEITURA", "DT_DIG", "DT_ENVIO_DS"]:
        out[c.lower()] = pd.to_datetime(df[c], errors="coerce")
    return out[out["id"].notna() & out["ciclo"].notna()]


def corrigir_ano(dt, ano):
    """Ano digitado errado nos últimos ciclos de 2024 e 2025 (ex.: '2026-11-27' no ciclo 21 de 2025).

    Só o ciclo 24 atravessa a virada (coleta em janeiro do ano seguinte); uma data do ano seguinte a partir de
    março não cabe em nenhum ciclo e volta um ano. Devolve (datas corrigidas, máscara do que mudou).
    """
    errado = (dt.dt.year == ano + 1) & (dt.dt.month >= 3)
    return dt.where(~errado, dt - pd.DateOffset(years=1)), errado


def montar_painel():
    p = pd.concat([ler_planilhas_antigas(2024), ler_planilhas_antigas(2025), ler_planilha_2026()], ignore_index=True)
    p["ano"], p["ciclo"] = p["ano"].astype(int), p["ciclo"].astype(int)
    p["dt_coleta"] = pd.to_datetime(p["dt_coleta"], errors="coerce", dayfirst=True)
    p["dt_coleta"], p["dt_ano_corrigido"] = corrigir_ano(p["dt_coleta"], p["ano"])
    # O tempo vem de (ano, ciclo); a data serve para cruzar com a instalação das EDLs e com o clima.
    p["dt_suspeita"] = (p["dt_coleta"].dt.year - p["ano"]).isin([0, 1]).eq(False) & p["dt_coleta"].notna()
    p["leitura_valida"] = p["n_ovos"].notna()
    # Mesma armadilha repetida no mesmo ciclo (aba duplicada): fica a linha com leitura.
    n0 = len(p)
    p = p.sort_values("leitura_valida", ascending=False).drop_duplicates(["id", "ano", "ciclo"]).copy()
    duplicadas = n0 - len(p)
    # Índice global de tempo: ciclos com ao menos uma leitura, em ordem.
    ciclos = p.loc[p["leitura_valida"], ["ano", "ciclo"]].drop_duplicates().sort_values(["ano", "ciclo"])
    ciclos["t"] = range(len(ciclos))
    p = p.merge(ciclos, on=["ano", "ciclo"], how="inner").sort_values(["t", "id"]).reset_index(drop=True)
    return p, duplicadas


def carregar_bairros():
    r = shapefile.Reader(str(SHP_BAIRROS), encoding="latin1")
    geoms = [shape(s.__geo_interface__) for s in r.shapes()]
    recs = [rec.as_dict() for rec in r.records()]
    return geoms, recs


def georreferenciar(df, geoms, recs):
    """Projeta lat/lon em UTM 25S, valida contra o município e atribui o bairro oficial."""
    x, y = TO_UTM.transform(df["lon"].to_numpy(), df["lat"].to_numpy())
    df["x"], df["y"] = np.round(x, 1), np.round(y, 1)
    tree = STRtree(geoms)
    ok, cod, nome, rpa = [], [], [], []
    for xi, yi in zip(x, y):
        if not (np.isfinite(xi) and np.isfinite(yi)):
            ok.append(False), cod.append(None), nome.append(None), rpa.append(None)
            continue
        pt = Point(xi, yi)
        hits = [i for i in tree.query(pt) if geoms[i].contains(pt)]
        if not hits:
            j = tree.nearest(pt)
            hits = [j] if geoms[j].distance(pt) <= MARGEM_M else []
        ok.append(bool(hits))
        rec = recs[hits[0]] if hits else {}
        cod.append(rec.get("CBAIRRCODI")), nome.append(rec.get("EBAIRRNOME")), rpa.append(rec.get("CRPAAACODI"))
    df["coord_ok"], df["cod_bairro"], df["bairro_oficial"], df["rpa"] = ok, cod, nome, rpa
    df.loc[~df["coord_ok"], ["x", "y"]] = np.nan
    return df


def montar_ovitrampas(painel, geoms, recs):
    linhas = []
    for aba, df in pd.read_excel(RAW / "Georreferenciamento OVT 2026 ATUALIZAÇÃO.xlsx", sheet_name=None,
                                 header=None, engine="calamine").items():
        h = _find_row(df, lambda c: c.str.contains("ID OVT").any())
        hdr = df.iloc[h].fillna("").astype(str).str.strip().str.upper()
        col = {k: next(c for c, v in hdr.items() if v.startswith(k)) for k in ["BAIRRO", "ID OVT", "LATITUDE", "LONGITUDE"]}
        ds = aba.split("-")[0].replace("DS", "").strip()
        for _, row in df.iloc[h + 1 :].iterrows():
            oid = canon_id(row[col["ID OVT"]])
            if oid:
                lat, lon = parse_pair(row[col["LATITUDE"]], row[col["LONGITUDE"]])
                linhas.append(dict(id=oid, ds=ds, bairro_gevacz=str(row[col["BAIRRO"]]).strip(), lat=lat, lon=lon))
    geo = pd.DataFrame(linhas).drop_duplicates("id")
    # Armadilhas que só existem no painel (retiradas antes de 2026) entram sem coordenada.
    ult = painel.sort_values("t").groupby("id").last()[["ds", "area_operacional"]]
    extra = ult[~ult.index.isin(geo["id"])].reset_index().rename(columns={"area_operacional": "bairro_gevacz"})
    ovt = pd.concat([geo, extra.assign(lat=np.nan, lon=np.nan)], ignore_index=True)
    ovt["no_cadastro_2026"] = ovt["id"].isin(geo["id"])
    return georreferenciar(ovt, geoms, recs)


_MESES = {m: i for i, m in enumerate(["JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO", "JULHO",
                                       "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO"], 1)}


def parse_instalacao(v):
    """Data de instalação anotada na planilha de EDL: data, 'instalada em dd/mm/aaaa' ou 'JULHO DE 2026'.

    Devolve (data, exata): exata=False quando só o mês é conhecido (assume o dia 1) ou não há data.
    """
    if isinstance(v, (pd.Timestamp, np.datetime64)) or hasattr(v, "year"):
        return pd.Timestamp(v).normalize(), True
    s = str(v).upper()
    if m := re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", s):
        return pd.Timestamp(int(m[3]), int(m[2]), int(m[1])), True
    if m := re.search(r"(" + "|".join(_MESES) + r")\s+DE\s+(\d{4})", s):
        return pd.Timestamp(int(m[2]), _MESES[m[1]], 1), False
    return pd.NaT, False


def montar_edl(geoms, recs):
    """Planilha de EDL: seções por tipo de local, com total por DS e, depois dele, os PEs retirados."""
    linhas = []
    for aba, df in pd.read_excel(RAW / "TOTAL DE EDL POR DS.xlsx", sheet_name=None, header=None, engine="calamine").items():
        if not aba.startswith("DS"):
            continue  # a aba resumo 'TOTAL DE PE E EDL' serve só para conferência
        h = _find_row(df, lambda c: c.str.contains("COORDENADAS").any())
        hdr = df.iloc[h].fillna("").astype(str).str.strip().str.upper()
        cc = next(c for c, v in hdr.items() if "COORDENADAS" in v)
        real = next(c for c, v in hdr.items() if "EDL REAL" in v)
        tipo, nome, bairro, logr = (next(c for c, v in hdr.items() if v.startswith(k))
                                    for k in ["TIPO", "NOME", "BAIRRO", "LOGRADOURO"])
        ds = re.search(r"DS\s*(\d)", aba).group(1)
        secao, depois_total = "PONTO ESTRATÉGICO GEVACZ", False
        for _, row in df.iloc[h + 1 :].iterrows():
            vals = [str(v).strip().upper() for v in row.tolist() if pd.notna(v)]
            if len(vals) == 1 and vals[0].startswith("EDL -"):
                secao = vals[0][5:].strip()
                continue
            if "TOTAL" in vals:
                depois_total = True
                continue
            n_edl = pd.to_numeric(row[real], errors="coerce")
            if pd.isna(n_edl) or row[[nome, tipo, logr]].isna().all():
                continue
            lat, lon = parse_pair(row[cc], row[cc + 1])
            nota = row.iloc[real + 1] if real + 1 < len(row) else None
            dt_inst, exata = parse_instalacao(nota) if pd.notna(nota) else (pd.NaT, False)
            linhas.append(dict(ds=ds, secao=secao, tipo_pe=str(row[tipo]).strip(), nome_pe=str(row[nome]).strip(),
                               bairro_gevacz=str(row[bairro]).strip(), n_edl=int(n_edl), lat=lat, lon=lon,
                               retirada=depois_total or "RETIRAD" in " ".join(vals),
                               dt_instalacao=dt_inst, dt_instalacao_exata=exata))
    edl = pd.DataFrame(linhas)
    edl.insert(0, "id_pe", [f"DS{d}-{i:03d}" for d, i in zip(edl["ds"], edl.groupby("ds").cumcount() + 1)])
    return georreferenciar(edl, geoms, recs)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    geoms, recs = carregar_bairros()
    painel, duplicadas = montar_painel()
    ovt = montar_ovitrampas(painel, geoms, recs)
    edl = montar_edl(geoms, recs)

    painel.to_csv(OUT / "painel.csv", index=False)
    ovt.to_csv(OUT / "ovitrampas.csv", index=False)
    edl.to_csv(OUT / "edl.csv", index=False)

    v = painel[painel["leitura_valida"]]
    rel = {
        "registros_painel": len(painel),
        "leituras_validas": len(v),
        "falhas_coleta": int((~painel["leitura_valida"]).sum()),
        "obs": painel["obs"].value_counts().to_dict(),
        "linhas_duplicadas_descartadas": duplicadas,
        "datas_suspeitas": int(painel["dt_suspeita"].sum()),
        "datas_ano_corrigido": int(painel["dt_ano_corrigido"].sum()),
        "ovitrampas_com_leitura": int(v["id"].nunique()),
        "ovitrampas_por_ano": v.groupby("ano")["id"].nunique().to_dict(),
        "ciclos_t": int(painel["t"].nunique()),
        "ciclos_por_ano": painel.groupby("ano")["ciclo"].nunique().to_dict(),
        "pct_leituras_acima_100": round(float((v["n_ovos"] > 100).mean()) * 100, 1),
        "mediana_ovos": float(v["n_ovos"].median()),
        "ovitrampas_cadastro": len(ovt),
        "ovitrampas_cadastro_2026": int(ovt["no_cadastro_2026"].sum()),
        "coord_ok": int(ovt["coord_ok"].sum()),
        "coord_invalida_por_ds": ovt[ovt["no_cadastro_2026"] & ~ovt["coord_ok"]].groupby("ds").size().to_dict(),
        "bairros_oficiais_cobertos": int(ovt["cod_bairro"].nunique()),
        "pe_edl": len(edl),
        "pe_ativos": int((~edl["retirada"]).sum()),
        "edl_total_ativas": int(edl.loc[~edl["retirada"], "n_edl"].sum()),
        "pe_coord_ok": int(edl["coord_ok"].sum()),
    }
    lat = painel.dropna(subset=["dt_leitura", "dt_dig"])
    if len(lat):
        rel["latencia_dias_2026"] = {
            "coleta_leitura_mediana": float((lat["dt_leitura"] - lat["dt_coleta"]).dt.days.median()),
            "coleta_digitacao_mediana": float((lat["dt_dig"] - lat["dt_coleta"]).dt.days.median()),
            "coleta_digitacao_p90": float((lat["dt_dig"] - lat["dt_coleta"]).dt.days.quantile(0.9)),
            "n": len(lat),
        }
    (OUT / "relatorio_etl.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2, default=str))
    print(json.dumps(rel, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
