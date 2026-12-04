"""Painel (Streamlit): ranking do ciclo, mapa, PEs, chegada das leituras via MQTT e monitoramento.

Lê tudo da API (FastAPI); não acessa o banco direto. Uso: streamlit run painel/app.py
"""
import os

import pandas as pd
import requests
import streamlit as st

API = os.environ.get("API_URL", "http://localhost:8000")
st.set_page_config(page_title="OviRadar · Onde agir primeiro", layout="wide")


def get(caminho, **params):
    r = requests.get(f"{API}{caminho}", params=params, timeout=10)
    return r.json() if r.ok else []


st.title("OviRadar: onde agir primeiro")
st.caption("Previsão das armadilhas que estarão entre as 25% piores daqui a dois ciclos (t+2). Grupo 4 · Projetos 6")

ciclos = pd.DataFrame(get("/ciclos"))
rankeados = ciclos[ciclos["rankeadas"] > 0] if not ciclos.empty else ciclos
if rankeados.empty:
    st.info("Ainda não há ranking. Rode a DAG ovitrampa_treino e espere um ciclo fechar.")
    st.stop()

c1, c2 = st.columns([1, 1])
rotulo = {int(r.t): f"t={r.t} · {r.ano}, ciclo {r.ciclo}" for r in rankeados.itertuples()}
t = c1.selectbox("Ciclo da previsão", list(rotulo)[::-1], format_func=rotulo.get)
n = c2.slider("Capacidade de campo (armadilhas na lista)", 50, 600, 300, 50)

rk = pd.DataFrame(get(f"/ranking/{t}", n=n))
bairros = pd.DataFrame(get(f"/ranking/{t}/bairros", n=n))
pe = pd.DataFrame(get(f"/pe/{t}", n=50))
s = get("/saude")
m1, m2, m3 = st.columns(3)
m1.metric("Leituras no banco", f"{s.get('leituras', 0):,}".replace(",", "."))
m2.metric("Último ciclo fechado", s.get("ultimo_ciclo"))
m3.metric("Modelo", rk["modelo_versao"].iloc[0] if not rk.empty else "-")

esq, dir_ = st.columns([3, 2])
with esq:
    st.subheader(f"As {n} armadilhas de maior risco, por bairro")
    if not bairros.empty:
        mapa = bairros.dropna(subset=["lat", "lon"]).assign(raio=lambda d: 120 * d["na_lista"] ** 0.5)
        st.map(mapa, latitude="lat", longitude="lon", size="raio", color="#B55510")
        st.caption("Cada círculo é um bairro, no centro de todas as armadilhas dele; o tamanho cresce com quantas estão "
                   "na lista. Bairros com menos de 5 armadilhas georreferenciadas ficam só na tabela.")
        st.dataframe(bairros[["bairro_oficial", "ds", "na_lista", "armadilhas", "pct_do_bairro"]], hide_index=True,
                     height=240, column_config={"bairro_oficial": "bairro", "na_lista": "na lista",
                                                "armadilhas": "armadilhas no bairro", "pct_do_bairro": "% do bairro"})
with dir_:
    st.subheader("Lista")
    st.dataframe(rk[["posicao", "id", "ds", "bairro_oficial", "escore"]], hide_index=True, height=420)

st.subheader("Pontos estratégicos (onde instalar EDLs): 50 primeiros")
st.dataframe(pe[["posicao", "id_pe", "ds", "tipo_pe", "n_edl", "n_armadilhas", "escore"]], hide_index=True)

mon = pd.DataFrame(get("/monitoramento"))
st.subheader("Monitoramento: o ranking acertou?")
if mon.empty:
    st.caption("O rótulo de um ranking chega dois ciclos depois; ainda não há ciclo avaliado.")
else:
    st.caption("Acerto nas 300 = fração das 300 primeiras que de fato ficaram entre as 25% piores. Ao acaso: cerca de 0,25.")
    st.line_chart(mon.set_index("t")[["acerto_300", "auc"]])
    st.dataframe(mon[["t", "acerto_300", "acerto_100", "auc", "n"]], hide_index=True)


@st.fragment(run_every=5)
def chegada():
    st.subheader("Leituras chegando pelo coletor (MQTT)")
    rec = pd.DataFrame(get("/leituras/recentes", limite=15))
    st.dataframe(rec, hide_index=True) if not rec.empty else st.caption("Nenhuma leitura via MQTT ainda.")


chegada()
