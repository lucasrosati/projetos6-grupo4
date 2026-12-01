"""Coletor digital simulado: reproduz, leitura a leitura, os ciclos reais da GEVACZ e publica em MQTT.

Faz o papel do agente em campo e do laboratório registrando a contagem no dia em que ela é feita (hoje a
leitura leva ~15 dias até ser digitada). Não inventa números: lê data/processed/painel.csv em ordem de data.
Tópico de leitura: ovitrampa/<DS>/<id>, QoS 1, payload JSON sem nome, matrícula nem endereço.
Ao terminar um ciclo publica ovitrampa/controle/ciclo_fechado; é o sinal que o Airflow usa para rankear.
Uso: python -m pipeline.coletor   (DE_T=56 ATE_T=59 POR_SEGUNDO=300 PAUSA_CICLO_S=90)
"""
import json
import os
import time

import paho.mqtt.client as mqtt
import pandas as pd

from pipeline.comum import RAIZ

BROKER = os.environ.get("MQTT_HOST", "localhost")
DE_T, ATE_T = int(os.environ.get("DE_T", "56")), int(os.environ.get("ATE_T", "59"))
POR_SEGUNDO = float(os.environ.get("POR_SEGUNDO", "300"))
PAUSA_CICLO_S = float(os.environ.get("PAUSA_CICLO_S", "90"))


def payload(r):
    return {"id": r.id, "ano": int(r.ano), "ciclo": int(r.ciclo), "t": int(r.t), "ds": r.ds,
            "dt_coleta": None if pd.isna(r.dt_coleta) else r.dt_coleta.isoformat(),
            "n_ovos": None if pd.isna(r.n_ovos) else float(r.n_ovos), "obs": None if pd.isna(r.obs) else r.obs,
            "leitura_valida": bool(r.leitura_valida)}


def main():
    painel = pd.read_csv(RAIZ / "data" / "processed" / "painel.csv", parse_dates=["dt_coleta"], low_memory=False)
    painel = painel[painel["t"].between(DE_T, ATE_T)].sort_values(["t", "dt_coleta", "id"])
    cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="coletor-simulado")
    for tentativa in range(30):
        try:
            cli.connect(BROKER, 1883)
            break
        except OSError:
            time.sleep(2)
    cli.loop_start()
    for t, g in painel.groupby("t", sort=True):
        for r in g.itertuples():
            cli.publish(f"ovitrampa/{r.ds}/{r.id}", json.dumps(payload(r)), qos=1).wait_for_publish()
            time.sleep(1 / POR_SEGUNDO)
        ano, ciclo = int(g["ano"].iloc[0]), int(g["ciclo"].iloc[0])
        cli.publish("ovitrampa/controle/ciclo_fechado", json.dumps({"t": int(t), "ano": ano, "ciclo": ciclo}),
                    qos=1).wait_for_publish()
        print(f"ciclo t={t} ({ano}/{ciclo}) publicado: {len(g)} leituras", flush=True)
        time.sleep(PAUSA_CICLO_S)
    cli.loop_stop()
    cli.disconnect()


if __name__ == "__main__":
    main()
