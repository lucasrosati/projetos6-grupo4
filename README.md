# OviRadar: onde agir primeiro contra o *Aedes* no Recife

Priorização de ovitrampas no Recife · Grupo 4 · Projetos 6 · CESAR School · Ciência da Computação · 2026

Site do projeto: <https://sites.google.com/view/projetos-6-grupo-4/in%C3%ADcio>

O projeto responde à pergunta **"onde agir primeiro?"** no combate ao *Aedes aegypti* no Recife. A partir do histórico
de contagem de ovos das ovitrampas da GEVACZ (Prefeitura do Recife), o modelo prevê quais armadilhas vão estar entre
as 25% com mais ovos daqui a dois ciclos (cerca de um mês). O ranking das armadilhas vira um ranking dos Pontos
Estratégicos onde se instalam as Estações Disseminadoras de Larvicida (EDLs).

## Equipe

| Nome | GitHub |
|---|---|
| Gustavo Carneiro | |
| Ícaro Sampaio | |
| Kaique Alves | [@Kaiquegb](https://github.com/Kaiquegb) |
| Letícia Lopes | [@leticialopesm](https://github.com/leticialopesm) |
| Lucas Rosati | [@lucasrosati](https://github.com/lucasrosati) |
| Maria Fernanda Ordonho | [@nandaord](https://github.com/nandaord) |
| Vinícius Beltrão | [@vinigbeltrao](https://github.com/vinigbeltrao) |

## Resultado

Teste final nos ciclos 50 a 57, medido uma única vez em 16/11/2026. A métrica principal é o acerto nas 300 primeiras
da lista: a fração das 300 armadilhas de maior escore que de fato ficaram acima do p75 do ciclo.

| Modelo | Acerto nas 300 |
|---|---|
| gradient boosting | 0,529 |
| floresta aleatória (produção) | 0,528 |
| regressão logística (baseline) | 0,520 |
| árvore de decisão | 0,513 |
| persistência (o ciclo atual se repete) | 0,486 |

A floresta tem AUC de 0,728 e fica acima da persistência em 7 dos 8 ciclos. Uma árvore de 3 níveis ajustada ao
escore da floresta (`modelagem/arvore_explicativa.py`) mostra que o sinal principal é a média do percentil da
armadilha nos últimos 4 ciclos.

## Preparar o ambiente

Requer Python 3.14 e [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest tests -q
```

Os dados da GEVACZ **não** ficam no repositório: as planilhas têm nome e matrícula de agentes e endereços de imóveis.
Baixe o `.rar` do Drive do grupo e extraia o conteúdo em `data/raw/gevacz/`. Depois rode o ETL:

```bash
uv run python etl/consolida.py    # planilhas -> data/processed/{painel,ovitrampas,edl}.csv
uv run python etl/bootstrap.py    # -> data/processed/bootstrap.csv (18 variáveis, alvo em t+2)
```

## Comandos

| O que faz | Comando |
|---|---|
| Etapas 3 e 4: 4 modelos e persistência em 13 janelas temporais | `uv run python modelagem/avaliacao.py` |
| Baseline (regressão logística) em experimento próprio do MLflow, `baseline-logistica` | `uv run python modelagem/baseline.py` |
| KNN, AdaBoost e MLP nas mesmas 13 janelas (camada adicional, fora do teste final e da produção) | `uv run python modelagem/modelos_disciplina.py` |
| Ablação cumulativa e isolada | `uv run python modelagem/ablacao.py` e `... ablacao.py isolada` |
| Ranking de Pontos Estratégicos | `uv run python modelagem/pe.py` |
| Raio da vizinhança (250, 500 e 1.000 m) | `uv run python modelagem/vizinhanca.py` |
| Cenários de data de instalação das EDLs | `uv run python modelagem/cenarios_edl.py` |
| Clima (precisa de rede) | `uv run python etl/clima.py` e `uv run python modelagem/clima_exp.py` |
| Vizinhança onde o histórico é curto | `uv run python modelagem/historico_curto.py` |
| Optuna com validação aninhada (cerca de 15 min) | `uv run python modelagem/otimizacao.py` |
| Árvore explicativa e regra simples | `uv run python modelagem/arvore_explicativa.py` e `... regra_simples.py` |
| Interface do MLflow | `uv run mlflow ui --backend-store-uri sqlite:///mlflow.db` |

`modelagem/teste_final.py` **já rodou** e se recusa a rodar de novo enquanto existir `resultados/teste_final.json`.
Não apague esse arquivo.

## Etapa 6: pipeline completo com Docker

Coletor → MQTT (Mosquitto) → assinante → PostgreSQL → Airflow (com o modelo `champion` do MLflow) → FastAPI →
Streamlit. Precisa de cerca de 6 GB de memória para o Docker.

Um único comando sobe tudo a partir de um clone limpo:

```bash
./subir.sh "caminho/do/arquivo da GEVACZ.rar"
```

O script extrai os dados em `data/raw/gevacz/`, roda o ETL, cria `infra/.env` a partir de `infra/.env.example` e
executa `docker compose -f infra/docker-compose.yml up -d --build`. Cada passo é pulado se já estiver feito, então
nas próximas vezes basta `./subir.sh`. O `.rar` entra como argumento porque os dados não ficam no repositório.
Requer uv, Docker e `bsdtar` (já vem no macOS; no Linux, pacote `libarchive-tools`). Para desligar:
`docker compose -f infra/docker-compose.yml down`.

Painel em <http://127.0.0.1:8501>, Airflow em <http://127.0.0.1:8081>, MLflow em <http://127.0.0.1:5001> e API em
<http://127.0.0.1:8000/docs>.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `etl/` | leitura das planilhas, correção de IDs, coordenadas e datas, montagem do bootstrap, clima |
| `modelagem/` | protocolo de blocos temporais, modelos, ablação, experimentos da etapa 5, teste final |
| `pipeline/`, `dags/` | carga, coletor MQTT, assinante, treino e inferência, DAGs do Airflow |
| `api/`, `painel/` | FastAPI só leitura e painel em Streamlit |
| `infra/` | Docker Compose, Dockerfiles, Mosquitto e esquema do banco |
| `relatorios/` | scripts dos PDFs e figuras |
| `reports/` | relatório final no template de artigos da SBC: `.tex`, `sbc-template.sty` e PDF |
| `resultados/` | métricas por janela, comparações e gráficos |
| `tests/` | testes do ETL, do protocolo, da etapa 5, do teste final e do pipeline |

## Regras do projeto

- **Validação sempre temporal**, com lacuna de 2 ciclos entre treino e teste. Nunca sortear linhas: o k-fold comum
  vaza informação pelo rótulo.
- **Seleção só até o ciclo 48.** Escolha de modelo, de variáveis e de hiperparâmetros usa só as 13 janelas de
  seleção (ciclos 24 a 48). O próximo teste honesto são os ciclos novos de 2026.
- **Dado pessoal não entra no repositório**: nada de `data/`, nome de agente, matrícula ou endereço.
- Toda mudança entra por PR revisado por outra pessoa do grupo. Ver [CONTRIBUINDO.md](CONTRIBUINDO.md).
