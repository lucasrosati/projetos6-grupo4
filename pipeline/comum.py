"""Peças comuns da etapa 6: banco, esquema e leitura das tabelas no formato que etl/bootstrap.py espera.

O banco é a fronteira entre os serviços: o assinante MQTT grava leituras, o Airflow grava rankings e
monitoramento, a API só lê. Nenhuma tabela guarda nome de agente, matrícula, endereço ou nome do PE.
"""
import os
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "etl"), str(RAIZ / "modelagem")]

DB_URL = os.environ.get("DB_URL", "postgresql+psycopg://ovitrampa:ovitrampa@localhost:5435/ovitrampa")
MODELO = "ovitrampa-risco"
ALIAS = "champion"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS ovitrampa (
  id text PRIMARY KEY, ds text, bairro_oficial text, lat double precision, lon double precision,
  x double precision, y double precision, coord_ok boolean);
CREATE TABLE IF NOT EXISTS pe (
  id_pe text PRIMARY KEY, ds text, tipo_pe text, n_edl integer, lat double precision, lon double precision,
  x double precision, y double precision, coord_ok boolean, retirada boolean, dt_instalacao timestamp,
  dt_instalacao_exata boolean);
CREATE TABLE IF NOT EXISTS leitura (
  id text, ano integer, ciclo integer, t integer, ds text, dt_coleta timestamp, n_ovos double precision,
  obs text, leitura_valida boolean, origem text, recebido_em timestamptz DEFAULT now(),
  PRIMARY KEY (id, ano, ciclo));
CREATE TABLE IF NOT EXISTS ciclo_fechado (t integer PRIMARY KEY, ano integer, ciclo integer, fechado_em timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS ranking (
  t integer, id text, escore double precision, posicao integer, modelo_versao text, gerado_em timestamptz DEFAULT now(),
  PRIMARY KEY (t, id));
CREATE TABLE IF NOT EXISTS ranking_pe (
  t integer, id_pe text, escore double precision, n_armadilhas integer, posicao integer, PRIMARY KEY (t, id_pe));
CREATE TABLE IF NOT EXISTS monitoramento (
  t integer PRIMARY KEY, acerto_300 double precision, acerto_100 double precision, auc double precision,
  n integer, taxa_pos double precision, calculado_em timestamptz DEFAULT now());
"""


def engine():
    return create_engine(DB_URL, pool_pre_ping=True)


def criar_esquema(eng):
    with eng.begin() as c:
        for cmd in filter(str.strip, ESQUEMA.split(";")):
            c.execute(text(cmd))


def tabelas(eng):
    """(painel, ovt, edl) lidos do banco, com as colunas que bootstrap.montar usa."""
    painel = pd.read_sql("SELECT * FROM leitura", eng, parse_dates=["dt_coleta"])
    ovt = pd.read_sql("SELECT * FROM ovitrampa", eng)
    edl = pd.read_sql("SELECT * FROM pe", eng, parse_dates=["dt_instalacao"])
    return painel, ovt, edl


def features():
    from bootstrap import FEATURES
    return [f for g in FEATURES.values() for f in g]
