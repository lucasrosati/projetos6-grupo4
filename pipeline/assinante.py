"""Assinante MQTT: grava cada leitura publicada pelo coletor no PostgreSQL.

QoS 1 pode entregar a mesma mensagem duas vezes; a chave (id, ano, ciclo) com ON CONFLICT torna a gravação
idempotente. A mensagem de controle ciclo_fechado marca o ciclo como pronto para o ranking.
Uso: python -m pipeline.assinante
"""
import json
import os
import time

import paho.mqtt.client as mqtt
from sqlalchemy import text

from pipeline.comum import criar_esquema, engine

BROKER = os.environ.get("MQTT_HOST", "localhost")
SQL_LEITURA = text("""
INSERT INTO leitura (id, ano, ciclo, t, ds, dt_coleta, n_ovos, obs, leitura_valida, origem)
VALUES (:id, :ano, :ciclo, :t, :ds, :dt_coleta, :n_ovos, :obs, :leitura_valida, 'mqtt')
ON CONFLICT (id, ano, ciclo) DO UPDATE SET n_ovos = EXCLUDED.n_ovos, obs = EXCLUDED.obs,
  leitura_valida = EXCLUDED.leitura_valida, dt_coleta = EXCLUDED.dt_coleta, recebido_em = now()""")
SQL_FECHADO = text("INSERT INTO ciclo_fechado (t, ano, ciclo) VALUES (:t, :ano, :ciclo) ON CONFLICT (t) DO NOTHING")
CAMPOS = ("id", "ano", "ciclo", "t", "ds", "dt_coleta", "n_ovos", "obs", "leitura_valida")


def validar(d):
    """Fronteira de confiança: só passa mensagem com todos os campos e tipos esperados."""
    if set(CAMPOS) - d.keys() or not isinstance(d["id"], str) or not isinstance(d["t"], int):
        raise ValueError(f"leitura malformada: {d}")
    return {k: d[k] for k in CAMPOS}


def main():
    eng = engine()
    criar_esquema(eng)

    def ao_receber(cli, _u, msg):
        try:
            d = json.loads(msg.payload)
            with eng.begin() as c:
                if msg.topic == "ovitrampa/controle/ciclo_fechado":
                    c.execute(SQL_FECHADO, {"t": int(d["t"]), "ano": int(d["ano"]), "ciclo": int(d["ciclo"])})
                    print(f"ciclo t={d['t']} fechado", flush=True)
                else:
                    c.execute(SQL_LEITURA, validar(d))
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            print(f"descartada ({msg.topic}): {e}", flush=True)

    cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="assinante-banco", clean_session=False)
    cli.on_connect = lambda c, *_: c.subscribe("ovitrampa/#", qos=1)
    cli.on_message = ao_receber
    for _ in range(30):
        try:
            cli.connect(BROKER, 1883)
            break
        except OSError:
            time.sleep(2)
    cli.loop_forever()


if __name__ == "__main__":
    main()
