"""API só de leitura (FastAPI) sobre o banco: serve o painel. Não participa da coleta, que é MQTT.

Uso: uvicorn api.main:app --port 8000   (docs em /docs)
"""
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from sqlalchemy import text

from pipeline.comum import engine

app = FastAPI(title="Ovitrampas Recife · Grupo 4", version="0.1")
ENG = engine()


def _registros(df):
    return df.astype(object).where(df.notna(), None).to_dict(orient="records")


def consulta(sql, **params):
    return _registros(pd.read_sql(text(sql), ENG, params=params))


@app.get("/saude")
def saude():
    return consulta("SELECT (SELECT count(*) FROM leitura) AS leituras, (SELECT max(t) FROM ciclo_fechado) AS ultimo_ciclo,"
                    " (SELECT max(t) FROM ranking) AS ultimo_ranking")[0]


@app.get("/ciclos")
def ciclos():
    return consulta("SELECT f.t, f.ano, f.ciclo, f.fechado_em, count(r.id) AS rankeadas FROM ciclo_fechado f "
                    "LEFT JOIN ranking r ON r.t = f.t GROUP BY f.t, f.ano, f.ciclo, f.fechado_em ORDER BY f.t")


MIN_MAPA = 5  # bairro com menos armadilhas georreferenciadas: o centro delas aponta para poucas casas
SEM_BAIRRO = "(sem bairro)"


def por_bairro(lista, ovt, minimo=MIN_MAPA):
    """Armadilhas da lista por bairro. O ponto é o centro de TODAS as armadilhas do bairro, não das listadas,
    para o mapa não revelar onde fica cada armadilha (as armadilhas ficam em residências)."""
    ovt = ovt.assign(bairro_oficial=ovt["bairro_oficial"].fillna(SEM_BAIRRO))
    lista = lista.assign(bairro_oficial=lista["bairro_oficial"].fillna(SEM_BAIRRO))
    total = ovt.groupby("bairro_oficial").agg(ds=("ds", lambda s: ", ".join(sorted(s.dropna().unique()))),
                                              armadilhas=("id", "size"))
    geo = ovt[ovt["coord_ok"].fillna(False).astype(bool)].groupby("bairro_oficial").agg(
        lat=("lat", "mean"), lon=("lon", "mean"), georref=("id", "size"))
    b = lista.groupby("bairro_oficial").size().rename("na_lista").to_frame().join(total).join(geo)
    esconde = (b["georref"].fillna(0) < minimo) | (b.index == SEM_BAIRRO)
    b[["lat", "lon"]] = b[["lat", "lon"]].astype(float).mask(esconde)
    b["pct_do_bairro"] = (100 * b["na_lista"] / b["armadilhas"]).round(1)
    return b.drop(columns="georref").reset_index().sort_values(["na_lista", "bairro_oficial"], ascending=[False, True])


def _lista(t, n):
    df = pd.read_sql(text("SELECT r.posicao, r.id, o.ds, o.bairro_oficial, r.escore, r.modelo_versao FROM ranking r "
                          "JOIN ovitrampa o USING (id) WHERE r.t = :t AND r.posicao <= :n ORDER BY r.posicao"),
                     ENG, params={"t": t, "n": n})
    if df.empty:
        raise HTTPException(404, f"sem ranking para o ciclo t={t}")
    return df


@app.get("/ranking/{t}")
def ranking(t: int, n: int = Query(300, ge=1, le=3000)):
    # sem coordenadas: a armadilha fica numa residência; o mapa usa /ranking/{t}/bairros
    return _registros(_lista(t, n))


@app.get("/ranking/{t}/bairros")
def ranking_bairros(t: int, n: int = Query(300, ge=1, le=3000)):
    ovt = pd.read_sql(text("SELECT id, ds, bairro_oficial, lat, lon, coord_ok FROM ovitrampa"), ENG)
    return _registros(por_bairro(_lista(t, n), ovt))


@app.get("/pe/{t}")
def ranking_pe(t: int, n: int = Query(50, ge=1, le=400)):
    # sem nome_pe nem coordenadas: os dois identificam o imóvel
    return consulta("SELECT r.posicao, r.id_pe, p.ds, p.tipo_pe, p.n_edl, r.escore, r.n_armadilhas "
                    "FROM ranking_pe r JOIN pe p USING (id_pe) WHERE r.t = :t AND r.posicao <= :n ORDER BY r.posicao",
                    t=t, n=n)


@app.get("/monitoramento")
def monitoramento():
    return consulta("SELECT * FROM monitoramento ORDER BY t")


@app.get("/leituras/recentes")
def leituras_recentes(limite: int = Query(30, ge=1, le=500)):
    return consulta("SELECT id, ds, t, dt_coleta, n_ovos, obs, recebido_em FROM leitura WHERE origem = 'mqtt' "
                    "ORDER BY recebido_em DESC LIMIT :l", l=limite)


@app.get("/leituras/por_ciclo")
def leituras_por_ciclo():
    return consulta("SELECT t, origem, count(*) AS leituras FROM leitura WHERE t >= (SELECT max(t) - 7 FROM leitura) "
                    "GROUP BY t, origem ORDER BY t")
