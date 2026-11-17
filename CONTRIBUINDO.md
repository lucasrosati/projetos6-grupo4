# Como contribuir

O repositório é montado em 7 PRs, um bloco de código por vez. Cada pessoa abre os próprios PRs, da própria máquina e
com a própria conta do GitHub. A ordem importa: cada PR usa código do anterior (o teste final importa `pe.py` da
etapa 5, e o pipeline usa o modelo de produção definido no teste final). Seguindo a ordem, o `main` roda em todo
ponto da história.

| # | Autor | Branch | PR | Revisa |
|---|---|---|---|---|
| 1 | Lucas | `main` | Base do projeto | Letícia |
| 2 | Kaique | `etl` | ETL e bootstrap | Vinícius |
| 3 | Vinícius | `modelos` | Protocolo temporal e modelos (etapas 3 e 4) | Kaique |
| 4 | Letícia | `etapa5` | Experimentos da etapa 5 | Lucas |
| 5 | Vinícius | `teste-final` | Teste final (medido em 16/11) | Letícia |
| 6 | Lucas | `etapa6` | Etapa 6: MQTT, Airflow, API e painel | Kaique |
| 7 | Letícia | `relatorios` | Relatórios e figuras | Vinícius |

Só abra o seu PR depois que o anterior estiver no `main`.

## Passo a passo

O PR 1 é a exceção: o repositório começa vazio, então o Lucas cria o repositório privado e faz o primeiro push
direto no `main`. A Letícia confere depois. Do PR 2 em diante:

```bash
# 1. clone (ou atualize) e crie a branch do seu PR
git clone <url-do-repositorio> grupo4 && cd grupo4      # quem já clonou: git switch main && git pull
git switch -c etl                                       # use a branch da tabela

# 2. copie os arquivos do seu PR da pasta compartilhada, mantendo os caminhos
cd <pasta-compartilhada>
rsync -R etl/consolida.py etl/bootstrap.py tests/test_etl.py <caminho-do-clone>/
cd <caminho-do-clone>

# 3. confira, commite e envie
uv sync
uv run pytest tests/test_etl.py                         # a conferência do seu PR
git add etl tests/test_etl.py
git commit -m "ETL: consolida as planilhas da GEVACZ"
git push -u origin etl
```

Depois abra o PR para o `main` no GitHub (ou `gh pr create --base main`) e marque quem revisa. O exemplo acima é o
PR 2; troque a branch, os arquivos e a conferência pelos do seu PR.

**Regras:**

- Faça de 2 a 4 commits pequenos, com mensagem que diga o que o código faz. Exemplo para o PR 2: um commit para
  `consolida.py`, um para `bootstrap.py` e um para os testes.
- Não use `--author` com o nome de outra pessoa nem data retroativa. O GitHub mostra quem fez o commit.
- Antes de commitar, rode `git status` e confira que não entrou nada de `data/`, `mlflow.db`, `mlruns/` nem `.env`.
- Leia os arquivos do seu PR antes de commitar. O professor pode perguntar sobre a sua parte.
- Depois dos 7 PRs, toda mudança nova entra por branch e PR revisado por outra pessoa.

## Arquivos de cada PR

Cada arquivo do repositório está em exatamente um PR. A lista foi gerada a partir da pasta compartilhada.

### PR 1 · Base do projeto

Autor: **Lucas** · branch `main` · revisa: **Letícia** · antes de abrir: `uv sync`

```text
.gitignore
CONTRIBUINDO.md
README.md
pyproject.toml
uv.lock
```

### PR 2 · ETL e bootstrap

Autor: **Kaique** · branch `etl` · revisa: **Vinícius** · antes de abrir: `uv run pytest tests/test_etl.py`

```text
etl/bootstrap.py
etl/consolida.py
tests/test_etl.py
```

### PR 3 · Protocolo temporal e modelos (etapas 3 e 4)

Autor: **Vinícius** · branch `modelos` · revisa: **Kaique** · antes de abrir: `uv run pytest tests/test_avaliacao.py`

```text
modelagem/arvore_explicativa.py
modelagem/avaliacao.py
modelagem/graficos.py
modelagem/regra_simples.py
resultados/arvore_explicativa.json
resultados/etapas3_4_comparacoes.csv
resultados/etapas3_4_janelas.csv
resultados/etapas3_4_resumo.csv
resultados/graficos/acerto300_por_janela.png
resultados/graficos/arvore_explicativa.png
resultados/graficos/matrizes_confusao_validacao.png
resultados/graficos/roc_validacao.png
resultados/graficos/sobreajuste_auc_treino_teste.png
resultados/regra_simples_comparacoes.csv
resultados/regra_simples_janelas.csv
tests/test_avaliacao.py
```

### PR 4 · Experimentos da etapa 5

Autor: **Letícia** · branch `etapa5` · revisa: **Lucas** · antes de abrir: `uv run pytest tests/test_etapa5.py`

```text
etl/clima.py
modelagem/ablacao.py
modelagem/cenarios_edl.py
modelagem/clima_exp.py
modelagem/historico_curto.py
modelagem/otimizacao.py
modelagem/pe.py
modelagem/vizinhanca.py
resultados/ablacao_cumulativa_comparacoes.csv
resultados/ablacao_cumulativa_janelas.csv
resultados/ablacao_isolada_comparacoes.csv
resultados/ablacao_isolada_janelas.csv
resultados/cenarios_edl_comparacoes.csv
resultados/cenarios_edl_janelas.csv
resultados/cenarios_edl_pe.csv
resultados/clima_comparacoes.csv
resultados/clima_janelas.csv
resultados/clima_variancia_ciclo.json
resultados/historico_curto.csv
resultados/otimizacao_comparacoes.csv
resultados/otimizacao_janelas.csv
resultados/otimizacao_melhores.json
resultados/otimizacao_tentativas.csv
resultados/pe_comparacoes.csv
resultados/pe_janelas.csv
resultados/pe_ranking_k48.csv
resultados/vizinhanca_raio_comparacoes.csv
resultados/vizinhanca_raio_janelas.csv
tests/test_etapa5.py
```

### PR 5 · Teste final (medido em 16/11)

Autor: **Vinícius** · branch `teste-final` · revisa: **Letícia** · antes de abrir: `uv run pytest tests/test_teste_final.py`

```text
modelagem/teste_final.py
resultados/teste_final.json
resultados/teste_final_ciclos.csv
resultados/teste_final_pe.csv
tests/test_teste_final.py
```

### PR 6 · Etapa 6: MQTT, Airflow, API e painel

Autor: **Lucas** · branch `etapa6` · revisa: **Kaique** · antes de abrir: `uv run pytest tests/test_pipeline.py`

```text
.dockerignore
api/main.py
dags/ovitrampa.py
infra/.env.example
infra/Dockerfile.airflow
infra/Dockerfile.app
infra/docker-compose.yml
infra/init-db.sql
infra/mosquitto.conf
painel/app.py
pipeline/__init__.py
pipeline/assinante.py
pipeline/carga_inicial.py
pipeline/coletor.py
pipeline/comum.py
pipeline/inferencia.py
pipeline/treino.py
resultados/pipeline_demo.json
tests/test_pipeline.py
```

### PR 7 · Relatórios e figuras

Autor: **Letícia** · branch `relatorios` · revisa: **Vinícius** · antes de abrir: `uv run python relatorios/diagrama_arquitetura.py`

```text
relatorios/diagrama_arquitetura.py
relatorios/distribuicao_prs.py
relatorios/explicacao_professor.py
relatorios/figuras/arquitetura.png
relatorios/figuras/arquitetura_vertical.png
relatorios/figuras/janelas_temporais.png
relatorios/figuras/linha_do_tempo.png
relatorios/figuras/tela_airflow.png
relatorios/figuras/tela_mlflow.png
relatorios/figuras/tela_painel.png
relatorios/figuras/tela_painel_monitoramento.png
relatorios/figuras/teste_final_ciclos.png
relatorios/figuras_sprint.py
relatorios/guia_grupo.py
relatorios/numeros_semana.json
relatorios/panorama_ferramentas.js
relatorios/relatorio_semana.py
relatorios/relatorio_sprint.py
```

## Fora do repositório

- `data/`: os dados da GEVACZ têm nome e matrícula de agentes e endereços. Ficam no Drive do grupo.
- `mlflow.db`, `mlruns/`: são recriados quando os scripts de `modelagem/` rodam.
- `infra/.env`: cada um cria o seu a partir de `infra/.env.example`.
- Os PDFs e o `.docx` de `relatorios/`: o grupo ainda vai decidir se entram no PR 7 ou ficam só no Drive.
