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

## Para avaliar

Roteiro para rodar o projeto do zero e abrir o painel. Foi conferido no macOS; no Linux muda só a instalação do
`bsdtar`.

**1. Peça os dados.** As planilhas da GEVACZ (Prefeitura do Recife) não estão no repositório porque têm nome e
matrícula de agentes e endereços de imóveis. Peça o arquivo `INFORMAÇÕES - GEVACZ(2).rar` (cerca de 5 MB) a Lucas
Rosati ([@lucasrosati](https://github.com/lucasrosati)) ou a qualquer pessoa da tabela [Equipe](#equipe), pelo canal
da disciplina. O arquivo é enviado de forma privada: não peça nem compartilhe os dados em issue, PR ou link público.
Use-o só para avaliar o projeto e apague-o depois.

**2. Instale as ferramentas.**

- Git e [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`); o uv baixa o
  Python 3.14 sozinho.
- Docker com pelo menos **6 GB de memória** para os containers. No Docker Desktop: Settings > Resources > Memory.
  Com menos, o Airflow cai por falta de memória (código 137).
- `bsdtar`, que abre o `.rar`: já vem no macOS; no Linux, pacote `libarchive-tools`.

**3. Suba tudo com um comando.** Com o Docker aberto:

```bash
git clone https://github.com/lucasrosati/projetos6-grupo4.git
cd projetos6-grupo4
./subir.sh "caminho/para/INFORMAÇÕES - GEVACZ(2).rar"
```

O script extrai as planilhas em `data/raw/gevacz/`, roda o ETL, cria `infra/.env` e sobe o Docker Compose. Na
primeira vez o ETL e o build das imagens levam vários minutos.

**4. Abra o painel** em <http://127.0.0.1:8501>. Depois que o Compose sobe, o Airflow ainda faz a carga inicial e o
treino; se o painel abrir sem ranking, espere alguns minutos e recarregue. Também ficam no ar o Airflow
(<http://127.0.0.1:8081>), o MLflow com o modelo de produção `ovitrampa-risco@champion` (<http://127.0.0.1:5001>) e
a API (<http://127.0.0.1:8000/docs>).

**5. Desligue** com `docker compose -f infra/docker-compose.yml down`.

**Sem os dados**, dá para rodar os testes (`uv sync` e `uv run pytest tests -q`); eles não leem `data/`. O relatório
completo está em [`reports/relatorio_grupo4_sbc.pdf`](reports/relatorio_grupo4_sbc.pdf), e as métricas por janela
estão nos CSVs de `resultados/`. O MLflow do Docker guarda só o modelo de produção. Para ver a comparação de
modelos no MLflow, rode `uv run python modelagem/avaliacao.py` depois do ETL e abra
`uv run mlflow ui --backend-store-uri sqlite:///mlflow.db`.

## Preparar o ambiente

Requer Python 3.14 e [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest tests -q
```

Os dados da GEVACZ **não** ficam no repositório: as planilhas têm nome e matrícula de agentes e endereços de imóveis.
Baixe o `.rar` do Drive do grupo (quem é de fora do grupo: ver [Para avaliar](#para-avaliar)) e extraia o conteúdo em `data/raw/gevacz/`. Depois rode o ETL:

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
