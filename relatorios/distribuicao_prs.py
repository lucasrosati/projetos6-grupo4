"""Gera relatorios/distribuicao_prs_grupo4.pdf: quem abre qual PR no repositório novo, e em que ordem.

A ordem segue os imports: teste_final.py importa pe.py (etapa 5) e o pipeline importa teste_final.PRODUCAO.
Uso: uv run python relatorios/distribuicao_prs.py
"""
import sys
from datetime import date
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import CondPageBreak, SimpleDocTemplate

sys.path.insert(0, str(Path(__file__).resolve().parent))
from explicacao_professor import P, lista, rodape, tabela  # noqa: E402

SAIDA = Path("relatorios/distribuicao_prs_grupo4.pdf")


def c(txt):
    return f'<font face="Courier" size="8">{txt}</font>'


PRS = [  # (nº, quem, título, arquivos, conferência, revisor)
    (1, "Lucas", "Base do projeto",
     c("pyproject.toml, uv.lock, .gitignore, README.md, CONTRIBUINDO.md"), c("uv sync"), "Letícia"),
    (2, "Kaique", "ETL e bootstrap",
     c("etl/consolida.py, etl/bootstrap.py, tests/test_etl.py"), c("uv run pytest<br/>tests/test_etl.py"), "Vinícius"),
    (3, "Vinícius", "Protocolo temporal e modelos (etapas 3 e 4)",
     c("modelagem/avaliacao.py, graficos.py, regra_simples.py, arvore_explicativa.py; "
       "tests/test_avaliacao.py; resultados/etapas3_4_*, regra_simples_*, "
       "arvore_explicativa.json, graficos/"),
     c("uv run pytest<br/>tests/test_avaliacao.py"), "Kaique"),
    (4, "Letícia", "Experimentos da etapa 5",
     c("modelagem/ablacao.py, vizinhanca.py, pe.py, cenarios_edl.py, historico_curto.py, otimizacao.py, "
       "clima_exp.py; etl/clima.py; tests/test_etapa5.py; resultados/ desses experimentos"),
     c("uv run pytest<br/>tests/test_etapa5.py"), "Lucas"),
    (5, "Vinícius", "Teste final (medido em 16/11)",
     c("modelagem/teste_final.py, tests/test_teste_final.py, resultados/teste_final*"),
     c("uv run pytest<br/>tests/test_teste_final.py"), "Letícia"),
    (6, "Lucas", "Etapa 6: MQTT, Airflow, API e painel",
     c("infra/ (só .env.example), pipeline/, dags/, api/, painel/, .dockerignore, tests/test_pipeline.py, "
       "resultados/pipeline_demo.json"),
     c("uv run pytest<br/>tests/test_pipeline.py"), "Kaique"),
    (7, "Letícia", "Relatórios e figuras",
     c("relatorios/*.py, panorama_ferramentas.js, numeros_semana.json, relatorios/figuras/"), c("uv run python relatorios/<br/>diagrama_arquitetura.py"), "Vinícius"),
]


def montar():
    st = [P("Distribuição de PRs do repositório do Grupo 4", "titulo"),
          P(f"Projetos 6 · CESAR School · {date.today().strftime('%d/%m/%Y')}", "sub"),
          P("Cada pessoa abre os próprios PRs, da própria máquina e com a própria conta do GitHub. Os PRs entram na "
            "ordem abaixo porque cada um depende do anterior: assim o <b>main</b> roda em todo ponto da história.")]

    st += [P("Resumo por membro", "h1"),
           tabela(["Membro", "PRs", "Área"],
                  [["Lucas", "1 e 6", "base do projeto e etapa 6 (infraestrutura e pipeline)"],
                   ["Letícia", "4 e 7", "experimentos da etapa 5 (ablação, vizinhança, PE, EDL, clima, Optuna) e relatórios"],
                   ["Vinícius", "3 e 5", "protocolo temporal, modelos e teste final"],
                   ["Kaique", "2", "ETL e bootstrap"]],
                  [2.6 * cm, 1.6 * cm, 12.8 * cm])]

    st += [P("Ordem dos PRs", "h1"),
           tabela(["#", "Quem", "PR e arquivos", "Antes de abrir", "Revisa"],
                  [[n, q, f"<b>{t}</b><br/>{a}", conf, r] for n, q, t, a, conf, r in PRS],
                  [0.7 * cm, 1.7 * cm, 7.9 * cm, 4.7 * cm, 2.0 * cm])]

    st += [CondPageBreak(5 * cm), P("Como cada PR é feito", "h1"),
           lista([f"Clonar o repositório, criar uma branch ({c('git switch -c etl')}) e copiar os arquivos da sua "
                  "linha da pasta compartilhada.",
                  "Fazer de 2 a 4 commits pequenos, com mensagem que diga o que o código faz.",
                  "Rodar a conferência da coluna \"Antes de abrir\" e abrir o PR para o <b>main</b>. Quem está na "
                  "coluna \"Revisa\" aprova antes do merge.",
                  f"A lista exata de arquivos de cada PR está no {c('CONTRIBUINDO.md')}.",
                  f"Não usar {c('--author')} com o nome de outra pessoa nem data retroativa. O GitHub mostra quem "
                  "fez o commit."])]

    st += [P("Fica fora do repositório", "h1"),
           P(f"{c('data/')} (dados da GEVACZ, com nome de agentes e endereços), {c('mlflow.db')}, {c('mlruns/')}, "
             f"{c('.venv/')}, {c('.env')} e arquivos locais. Os dados seguem pelo Drive: quem clonar coloca o .rar em "
             f"{c('data/raw/gevacz/')} e roda o ETL. O repositório é <b>privado</b>.")]

    st += [P("Em aberto", "h1"),
           lista(["Nome do repositório e dono (conta do Lucas ou organização do grupo).",
                  "Se os PDFs e o .docx entram no PR 7 ou ficam só no Drive.",
                  "Se Nanda, Ícaro e Gustavo também recebem PRs."])]
    return st


if __name__ == "__main__":
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="Distribuição de PRs do Grupo 4", author="Grupo 4")
    doc.build(montar(), onFirstPage=rodape, onLaterPages=rodape)
    print(SAIDA)
