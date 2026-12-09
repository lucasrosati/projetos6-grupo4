#!/usr/bin/env bash
# Sobe a etapa 6 inteira a partir de um clone limpo: dados, ETL, infra/.env e Docker Compose.
#
#   ./subir.sh "caminho/INFORMAÇÕES - GEVACZ.rar"   # primeira vez (o .rar vem do Drive do grupo)
#   ./subir.sh                                       # depois: pula o que já existe
#
# Os dados da GEVACZ têm dado pessoal e não ficam no repositório, por isso o .rar entra como argumento.
set -euo pipefail
cd "$(dirname "$0")"

RAW="data/raw/gevacz"
MARCA="$RAW/OVITRAMPAS 2026"   # pasta que o ETL exige; serve de sinal de que os dados estão no lugar
COMPOSE=(docker compose -f infra/docker-compose.yml)

for cmd in uv docker bsdtar; do
  command -v "$cmd" >/dev/null || { echo "erro: '$cmd' não está instalado" >&2; exit 1; }
done

echo "[1/4] dados brutos"
if [ -d "$MARCA" ]; then
  echo "      já estão em $RAW"
else
  rar="${1:-}"
  if [ ! -f "$rar" ]; then
    echo "erro: $RAW está vazio. Peça o .rar da GEVACZ (README, seção Para avaliar) e rode: ./subir.sh caminho/do/arquivo.rar" >&2
    exit 1
  fi
  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' EXIT
  bsdtar -xf "$rar" -C "$tmp"
  # o .rar pode ter ou não uma pasta por fora; acha a pasta que contém as planilhas
  origem="$(find "$tmp" -type d -name "OVITRAMPAS 2026" -print -quit)"
  [ -n "$origem" ] || { echo "erro: o arquivo não tem a pasta 'OVITRAMPAS 2026'" >&2; exit 1; }
  mkdir -p "$RAW"
  cp -R "$(dirname "$origem")"/. "$RAW"/
  echo "      extraídos em $RAW"
fi

echo "[2/4] ETL"
if [ -f data/processed/bootstrap.csv ]; then
  echo "      data/processed/bootstrap.csv já existe"
else
  uv run python etl/consolida.py
  uv run python etl/bootstrap.py
fi

echo "[3/4] infra/.env"
if [ -f infra/.env ]; then
  echo "      já existe"
else
  cp infra/.env.example infra/.env
  echo "      criado a partir de infra/.env.example (senha padrão; troque se for expor a máquina)"
fi

echo "[4/4] Docker Compose"
"${COMPOSE[@]}" up -d --build

cat <<'FIM'

No ar (o Airflow leva alguns minutos para terminar a carga e o treino):
  Painel   http://127.0.0.1:8501
  Airflow  http://127.0.0.1:8081
  MLflow   http://127.0.0.1:5001
  API      http://127.0.0.1:8000/docs
Para desligar: docker compose -f infra/docker-compose.yml down
FIM
