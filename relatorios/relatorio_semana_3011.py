"""Gera relatorios/relatorio_semana_2026-11-30.pdf: o que mudou de 24/11 a 30/11 e o que a reunião pediu.

Números de modelo lidos de resultados/; os do repositório vêm do GitHub em 30/11 (partes 3 e 4 no main, 34 testes).
As notas da reunião vieram de uma transcrição automática; os números errados dela estão corrigidos na seção 4.
Uso: uv run python relatorios/relatorio_semana_3011.py
"""
import json
import sys
from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import CondPageBreak, SimpleDocTemplate

sys.path.insert(0, str(Path(__file__).resolve().parent))
from explicacao_professor import S, P, br, lista, rodape  # noqa: E402
from relatorio_semana_2411 import conferencias, tabela  # noqa: E402
S["h1"].keepWithNext = True

SAIDA = Path("relatorios/relatorio_semana_2026-11-30.pdf")
TESTES_MAIN = 34  # check "pytest" do main depois do merge da parte 4 (30/11)


def montar():
    tm = json.loads(Path("resultados/teste_final.json").read_text())["modelos"]
    fl, pr = tm["floresta"], tm["persistencia"]
    ind = json.loads(Path("resultados/indices_resumo.json").read_text())
    jan = pd.read_csv("resultados/indices_janelas.csv").groupby("modelo")["acerto_300"].mean()
    per = pd.read_csv("resultados/etapas3_4_janelas.csv").query("modelo == 'persistencia'")["acerto_300"].mean()
    ok, difere = conferencias()
    assert difere == 0
    ipo0, ipo1 = ind["ipo_cidade_min_max"]

    st = [P("Relatório da semana: de 24/11 a 30/11/2026", "titulo"),
          P("Grupo 4 · Projetos 6 · CESAR School · Priorização de ovitrampas no Recife · 30/11/2026", "sub")]

    st += [P("Resumo", "h1"),
           lista([
               f"<b>Mais duas partes do código entraram no repositório.</b> Em 30/11 o main recebeu a parte 3 (protocolo temporal e "
               f"modelos) e a parte 4 (experimentos da etapa 5). São quatro de sete, com {TESTES_MAIN} testes passando no GitHub Actions.",
               "<b>Atendemos o pedido de métricas da reunião.</b> O documento indices_entomologicos_2026-11-30.pdf descreve "
               "formalmente a métrica do projeto e a compara com IPO, IDO e IMO, calculados com a nossa base.",
               f"<b>O que a comparação mostrou:</b> o IDO calculado aqui reproduz a planilha da GEVACZ nas células pareadas; o IPO fica entre "
               f"{br(ipo0, 1)}% e {br(ipo1, 1)}% e não distingue áreas no Recife; usar o IDO da área como lista de prioridade acerta "
               f"{br(jan['ido_area'])} nas 300, contra {br(per)} da persistência.",
               "<b>Explicamos as métricas de avaliação num documento próprio</b> (metricas_projeto_2026-11-24.pdf): como o escore é "
               "atribuído, quem vira 0 e 1, para que serve a ROC e o acerto nas 300.",
               f"<b>Nenhum modelo mudou nesta semana.</b> No teste final, acerto nas 300 de {br(fl['acerto_300'])} para a floresta e "
               f"{br(pr['acerto_300'])} para a persistência, como em 16/11."])]

    st += [P("1. O que estava planejado e o que foi feito", "h1"),
           P("Próximos passos do relatório de 24/11 e pedidos da reunião desta semana."),
           tabela(["Item", "Origem", "Situação em 30/11"], [
               ["Enviar as partes 3 a 7 ao repositório, na ordem", "Relatório 24/11", "Partes 3 e 4 no main; faltam 5, 6 e 7"],
               ["Documentar a métrica do projeto e comparar com IPO, IDO e o terceiro índice", "Reunião", "Feito: documento de 30/11"],
               ["Notebook de EDA no repositório", "Relatório 24/11", "Pronto fora do repositório; entra depois da parte 7"],
               ["Consolidação no PostgreSQL com MinIO", "Reunião 18/11", "Não iniciado; a decidir se entra na parte 6 ou depois da 7"],
               ["Condensar a apresentação para no máximo 10 slides", "Reunião", "A fazer (hoje são 15)"],
               ["Relatório escrito com pipeline de testes e EDA discutida", "Reunião", "A fazer"],
               ["Mapa do painel por armadilha ou por bairro", "Relatório 24/11", "A decidir"],
               ["DAG do ETL, mudança dos dados e teste do Compose", "Relatório 16/11", "Não iniciado"],
               ["Respostas da GEVACZ", "Relatório 16/11", "Sem resposta registrada"],
           ], [6.4 * cm, 3.0 * cm, 7.6 * cm])]

    st += [CondPageBreak(9 * cm), P("2. Repositório e testes automáticos", "h1"),
           tabela(["Parte", "Conteúdo", "Situação", "Testes no total"], [
               ["1", "Base: dependências, README, guia de contribuição", "No main (17/11)", "·"],
               ["2", "ETL e bootstrap", "No main (17/11)", "24"],
               ["·", "GitHub Actions, com as versões das ações fixadas", "No main (18/11)", "24"],
               ["3", "Protocolo temporal e modelos", "No main (30/11)", "29"],
               ["4", "Experimentos da etapa 5", "No main (30/11)", str(TESTES_MAIN)],
               ["5", "Teste final", "Próxima da fila", "35 *"],
               ["6", "Etapa 6: MQTT, Airflow, API e painel", "Aguarda a parte 5", "37 *"],
               ["7", "Relatórios e figuras", "Aguarda a parte 6", "37 *"],
           ], [1.5 * cm, 8.3 * cm, 4.2 * cm, 3.0 * cm]),
           P("* Esperado pela simulação das partes em ordem. Nas partes 3 e 4 o número real bateu com o esperado. Cada parte entrou "
             "pela conta de quem responde por ela, com os arquivos idênticos aos da pasta compartilhada.", "nota")]

    st += [CondPageBreak(7 * cm), P("3. Métricas de infestação", "h1"),
           P("A reunião pediu que a métrica do projeto fosse descrita formalmente e comparada com os índices padrão. O documento "
             "de 30/11 faz isso. Em resumo:"),
           lista([
               "<b>IPO</b> (armadilhas positivas sobre examinadas), <b>IDO</b> (ovos por armadilha positiva) e <b>IMO</b> (ovos por "
               "armadilha examinada) descrevem uma área num ciclo. IPO e IDO estão no treinamento da GEVACZ; o IMO vem da literatura.",
               "A métrica do projeto tem três peças: o estado (percentil da armadilha no ciclo), o alvo (acima do percentil 75 da cidade "
               "dois ciclos depois) e a avaliação (acerto nas 300).",
               "Os índices descrevem bem a área e são comparáveis entre cidades. Como lista de prioridade, perdem para a contagem da "
               "própria armadilha em todas as 13 janelas: cerca de 85% da variação está entre armadilhas da mesma área no mesmo ciclo.",
               "Proposta: os índices ficam como situação da área no relatório e no painel; a lista do modelo fica como prioridade de campo."])]

    st += [CondPageBreak(8 * cm), P("4. Reunião desta semana", "h1"),
           lista([
               "<b>Apresentação final:</b> no máximo 10 slides, de 5 a 7 minutos. Menos slides dão mais controle e mais tempo para "
               "discussão. O apresentador já está definido.",
               "<b>Relatório escrito:</b> mínimo de 15 páginas, sem máximo. Não omitir detalhes. Descrever bem o pipeline do GitHub "
               "Actions (estrutura, tipos de teste, funções validadas) e discutir no texto os gráficos da EDA, não só deixá-los no "
               "notebook.",
               "<b>Métricas:</b> descrever a métrica do projeto e compará-la com IPO, IDO e o terceiro índice (feito, seção 3).",
               "<b>Prazos:</b> pelas notas, a apresentação final é na semana do dia 11 (11/12); o prazo final fica em cerca de 15 dias."]),
           P("Correções às notas, que vieram de transcrição automática:"),
           lista([
               f"\"152,8 e 48,6\" são o acerto nas 300 do teste final: {br(fl['acerto_300'])} para a floresta e "
               f"{br(pr['acerto_300'])} para a persistência.",
               f"\"2 partes e 24 testes\" era o estado no dia da reunião. Em 30/11 são 4 partes e {TESTES_MAIN} testes; com as sete, "
               "37.",
               "\"VTRAP\" e \"UV Trap\" foram lidos como \"ovitrap\"; o terceiro índice calculável é o IMO.",
               f"As \"42 verificações\" são as conferências do notebook de EDA; recontadas em 30/11, {ok} de {ok} sem divergência."])]

    st += [CondPageBreak(8 * cm), P("5. Requisitos da disciplina", "h1"),
           tabela(["Requisito", "Situação em 30/11"], [
               ["Bootstrap dataset, coletor simulado, MQTT e persistência", "Atendido"],
               ["Pipeline em Airflow e notebook de EDA e preparação", "Em parte: DAGs de inferência e treino rodam; notebook pronto, "
                "fora do repositório; ETL fora do Airflow"],
               ["Baseline com MLflow", "Atendido"],
               ["Três ou mais modelos com visualizações", "Atendido"],
               ["Otimização de hiperparâmetros", "Atendido"],
               ["Validação cruzada e sobreajuste", "Atendido, com 13 blocos no tempo"],
               ["Integração do modelo e inferência sobre dados novos", "Atendido"],
               ["Docker Compose num comando", "Atendido (conferido à mão em 16/11; falta teste automatizado)"],
               ["Dashboard com inferências e monitoramento", "Atendido"],
               ["Apresentação da solução completa", "Roteiro pronto; slides a reduzir de 15 para 10"],
           ], [8.2 * cm, 8.8 * cm])]

    st += [CondPageBreak(6 * cm), P("6. Próximos passos", "h1"),
           lista(["Enviar as partes 5, 6 e 7 ao repositório, na ordem, e depois o notebook de EDA.",
                  "Reduzir a apresentação para 10 slides e ensaiar em 5 a 7 minutos.",
                  "Escrever o relatório final (15 páginas ou mais), com seções para o pipeline de testes, a EDA com os gráficos "
                  "discutidos e a comparação com IPO, IDO e IMO.",
                  "Decidir a consolidação no PostgreSQL com MinIO e o mapa do painel.",
                  "DAG do ETL, monitoramento da mudança dos dados e teste do Compose, se couber no prazo."])]
    st += [CondPageBreak(4 * cm), P("7. Perguntas ao orientador", "h1"),
           lista(["O relatório escrito tem modelo ou estrutura de seções esperada?",
                  "Os índices da área (IPO, IDO, IMO) devem aparecer também no painel, ao lado da lista do modelo?",
                  "O notebook que confere a preparação, sem rodar o ETL dentro dele, atende ao requisito de EDA e preparação?"])]
    return st


if __name__ == "__main__":
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="Relatório da semana · Grupo 4", author="Grupo 4")
    doc.build(montar(), onFirstPage=rodape, onLaterPages=rodape)
    print(SAIDA)
