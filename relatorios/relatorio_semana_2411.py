"""Gera relatorios/relatorio_semana_2026-11-24.pdf: o que mudou de 17/11 a 24/11.

Números de modelo lidos de resultados/. Os da EDA vêm das saídas de notebooks/eda_preparacao.ipynb (42 conferências) e
os do repositório, do GitHub em 24/11. Uso: uv run python relatorios/relatorio_semana_2411.py
"""
import json
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import CondPageBreak, SimpleDocTemplate

sys.path.insert(0, str(Path(__file__).resolve().parent))
from explicacao_professor import S, P, br, lista, rodape  # noqa: E402
from explicacao_professor import tabela as _tabela  # noqa: E402
S["h1"].keepWithNext = True

SAIDA = Path("relatorios/relatorio_semana_2026-11-24.pdf")
NOTEBOOK = Path("notebooks/eda_preparacao.ipynb")


def tabela(*a, **k):
    t = _tabela(*a, **k)
    t.spaceAfter = 8
    return t


def conferencias():
    """(conferências ok, divergências) impressas por confere() no notebook executado."""
    saidas = [ln for c in json.loads(NOTEBOOK.read_text())["cells"] for o in c.get("outputs", [])
              for ln in "".join(o.get("text", [])).splitlines()]
    return sum(ln.startswith("ok ") for ln in saidas), sum(ln.startswith("DIFERE") for ln in saidas)


def montar():
    tm = json.loads(Path("resultados/teste_final.json").read_text())["modelos"]
    fl, pr = tm["floresta"], tm["persistencia"]
    ok, difere = conferencias()
    assert difere == 0
    st = [P("Relatório da semana: de 17/11 a 24/11/2026", "titulo"),
          P("Grupo 4 · Projetos 6 · CESAR School · Priorização de ovitrampas no Recife · 24/11/2026", "sub")]

    st += [P("Resumo", "h1"),
           lista([
               "<b>O código foi para o GitHub.</b> O repositório privado do grupo recebe o projeto em sete partes, cada uma "
               "enviada por quem responde por ela. As duas primeiras (base e ETL) estão no main; faltam cinco.",
               "<b>Os testes rodam sozinhos.</b> Atendendo ao pedido de 18/11, o GitHub Actions executa a suíte a cada PR. Hoje são "
               "24 testes no main, todos passando.",
               f"<b>O notebook de EDA e preparação ficou pronto para revisão.</b> Ele recalcula os números da base e confere com os "
               f"registros do ETL: {ok} de {ok} conferências bateram. Ainda não está no repositório.",
               "<b>A apresentação final tem roteiro e primeira versão dos slides</b> (15 slides), a revisar pelo grupo.",
               "<b>Explicamos as métricas num documento próprio</b> (metricas_projeto_2026-11-24.pdf): para que serve e como usamos a ROC, o "
               "acerto nas 300 e as outras.",
               f"<b>Nenhum modelo mudou nesta semana.</b> O resultado segue o de 16/11: no teste final, acerto nas 300 de "
               f"{br(fl['acerto_300'])} para a floresta e {br(pr['acerto_300'])} para a persistência."])]

    st += [P("1. O que estava planejado e o que foi feito", "h1"),
           P("Itens da próxima sprint no relatório de 16/11 e pedidos da reunião de 18/11."),
           tabela(["Item", "Origem", "Situação em 24/11"], [
               ["Notebook de EDA e preparação", "Relatório 16/11", "Escrito e executado sem erro. Falta entrar no repositório e "
                "confirmar com o professor se atende ao requisito"],
               ["Testes automatizados com GitHub Actions", "Reunião 18/11", "Feito em 18/11: roda em todo PR e no main"],
               ["Um dado só: tirar a duplicidade entre CSV e PostgreSQL", "Reunião 18/11", "Não iniciado. O treino de produção já lê do "
                "PostgreSQL; o ETL, a carga inicial e os experimentos ainda usam CSV"],
               ["Guardar o dado bruto num bucket", "Reunião 18/11", "Não iniciado. O bruto tem nome de agente e endereço, então "
                "a opção é um MinIO local. Nuvem externa só com decisão explícita"],
               ["DAG do ETL no Airflow", "Relatório 16/11", "Não iniciado"],
               ["Monitorar a mudança dos dados por ciclo", "Relatório 16/11", "Não iniciado (o acerto por ciclo já é monitorado)"],
               ["Teste automatizado do Compose", "Relatório 16/11", "Não iniciado"],
               ["Segundo teste, com ciclos novos de 2026", "Relatório 16/11", "Depende de a GEVACZ enviar dados"],
               ["Respostas da GEVACZ", "Relatório 16/11", "Sem resposta registrada: datas das EDLs, coordenadas do DS II, lacuna do DS IV e "
                "capacidade de campo"],
               ["Apresentar o MVP à Elevax", "Reunião 18/11", "A decidir no grupo"],
           ], [5.4 * cm, 2.8 * cm, 8.8 * cm])]

    st += [CondPageBreak(9 * cm), P("2. Repositório e testes automáticos", "h1"),
           P("O código vivia numa pasta local. Agora entra no repositório em sete partes, na ordem em que um arquivo depende do outro. "
             "Cada pessoa envia a própria parte pela própria conta. As planilhas da GEVACZ e as bases geradas delas ficam de fora, "
             "porque têm informação pessoal; o banco do MLflow também não entra."),
           tabela(["Parte", "Conteúdo", "Situação", "Testes no total"], [
               ["1", "Base: dependências, README, guia de contribuição", "No main (17/11)", "·"],
               ["2", "ETL e bootstrap", "No main (17/11)", "24"],
               ["·", "GitHub Actions, com as versões das ações fixadas", "No main (18/11)", "24"],
               ["3", "Protocolo temporal e modelos", "Próxima da fila", "29 *"],
               ["4", "Experimentos da etapa 5", "Aguarda a parte 3", "34 *"],
               ["5", "Teste final", "Aguarda a parte 4", "35 *"],
               ["6", "Etapa 6: MQTT, Airflow, API e painel", "Aguarda a parte 5", "37 *"],
               ["7", "Relatórios e figuras", "Aguarda a parte 6", "37 *"],
           ], [1.5 * cm, 8.3 * cm, 4.2 * cm, 3.0 * cm]),
           P("* Esperado: todas as partes foram simuladas em ordem, com a suíte inteira, e passaram. Desde 18/11 não entrou nada novo no "
             "main. Quem tinha convite pendente já aceitou. Os testes não dependem dos dados da GEVACZ.", "nota")]

    st += [CondPageBreak(6 * cm), P("3. Notebook de EDA e preparação", "h1"),
           P("O notebook calcula de novo cada número da base e compara com o que o ETL registrou. Se algum divergir, aparece na tela. "
             "O que ele mostra de mais útil:"),
           lista(["<b>Por que percentil, e não o limiar de 100 ovos.</b> A parcela de leituras acima de 100 vai de 47,1% a 79,8% conforme o "
                  "ciclo. Com tanta armadilha acima dele, o limiar separa mal; o percentil compara cada uma com as outras do mesmo ciclo.",
                  "<b>A diferença está entre armadilhas.</b> O ciclo sozinho explica 3,1% da variância de log(1 + ovos).",
                  "<b>Por que prever dois ciclos à frente.</b> Só 53,4% das palhetas estão digitadas em até 15 dias; em até 30 dias, 91,7%.",
                  "<b>O passado recente carrega o sinal.</b> A correlação do percentil de hoje com o de um ciclo depois é 0,40 e cai "
                  "para 0,29 em seis ciclos. A média dos últimos quatro ciclos, sozinha, tem AUC de 0,728 no treino."]),
           P("A conferência corrigiu dois números da nossa documentação: são 85 bairros oficiais com armadilha de coordenada válida (estava "
             "88) e 0,23% de armadilhas sem vizinha a 500 m (estava 0,5%).")]

    st += [P("4. Reunião de 18/11 com o orientador", "h1"),
           lista(["A floresta em produção e o teste final foram apresentados e não houve objeção.",
                  "<b>Resultado ruim é aceitável se for bem justificado.</b> Entendemos que isso vale para o autômato celular: a vizinhança "
                  "não melhorou a previsão no formato testado, e isso entra como resultado medido.",
                  "Pedidos: testes com GitHub Actions (feito), um lugar só para o dado e bucket para o bruto (a fazer).",
                  "Dados novos da Prefeitura são pouco prováveis agora, pela troca de gestão. A sugestão foi mostrar o MVP à Elevax.",
                  "Uma correção às notas da reunião: são 13 janelas de seleção, não 3."])]

    st += [CondPageBreak(8 * cm), P("5. Requisitos da disciplina", "h1"),
           tabela(["Requisito", "Situação em 24/11"], [
               ["Bootstrap dataset, coletor simulado, MQTT e persistência", "Atendido"],
               ["Pipeline em Airflow e notebook de EDA e preparação", "Em parte: DAGs de inferência e treino rodam; notebook escrito, "
                "a confirmar; ETL fora do Airflow"],
               ["Baseline com MLflow", "Atendido"],
               ["Três ou mais modelos com visualizações", "Atendido"],
               ["Otimização de hiperparâmetros", "Atendido"],
               ["Validação cruzada e sobreajuste", "Atendido, com 13 blocos no tempo"],
               ["Integração do modelo e inferência sobre dados novos", "Atendido"],
               ["Docker Compose num comando", "Atendido (conferido à mão em 16/11; falta teste automatizado)"],
               ["Dashboard com inferências e monitoramento", "Atendido"],
               ["Apresentação da solução completa", "Roteiro e slides em primeira versão"],
           ], [8.2 * cm, 8.8 * cm])]

    st += [CondPageBreak(6 * cm), P("6. Próximos passos", "h1"),
           lista(["Enviar as partes 3 a 7 ao repositório, na ordem, e depois o notebook de EDA.",
                  "Decidir se a consolidação no PostgreSQL com MinIO entra na parte 6 ou depois da 7.",
                  "Revisar os slides, confirmar a duração e ensaiar.",
                  "Decidir o mapa do painel. Hoje ele mostra cada armadilha, que fica em residência; a alternativa é agregar por bairro.",
                  "DAG do ETL, monitoramento da mudança dos dados e teste do Compose."])]
    st += [CondPageBreak(5 * cm), P("7. Perguntas ao orientador", "h1"),
           lista(["O notebook que confere a preparação, sem rodar o ETL dentro dele, atende ao requisito de EDA e preparação?",
                  "A consolidação no PostgreSQL com bucket é prioridade para a entrega, ou basta descrever como evolução?",
                  "A comparação por vitórias nas 13 janelas e teste de sinais é rigor suficiente?",
                  "Qual é a duração da apresentação final?"])]
    return st


if __name__ == "__main__":
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="Relatório da semana · Grupo 4", author="Grupo 4")
    doc.build(montar(), onFirstPage=rodape, onLaterPages=rodape)
    print(SAIDA)
