# Imagem única dos serviços Python (coletor, assinante, MLflow, API, painel, carga, treino).
# Mesmas versões do uv.lock; o código entra por volume (docker-compose.yml), o dado também, nunca na imagem.
FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.9.5 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/app UV_COMPILE_BYTECODE=1 PATH=/opt/app/bin:$PATH PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 MLFLOW_DISABLE_AGENT_HINT=1
COPY pyproject.toml uv.lock /tmp/proj/
RUN cd /tmp/proj && uv sync --frozen --no-dev --no-install-project && rm -rf /root/.cache/uv
WORKDIR /opt/projeto
