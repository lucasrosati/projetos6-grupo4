"""Gera relatorios/indices_entomologicos_2026-11-30.pdf: a métrica do projeto comparada com IPO, IDO e IMO.

Pedido da reunião de 30/11: descrever formalmente a métrica do projeto e comparar com os índices da epidemiologia.
Números lidos de resultados/indices_* (gerados por modelagem/indices_entomologicos.py) e de resultados/etapas3_4_*.
Uso: uv run python relatorios/indices_entomologicos.py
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
from explicacao_professor import tabela as _tabela  # noqa: E402
S["h1"].keepWithNext = True

RES = Path("resultados")
SAIDA = Path("relatorios/indices_entomologicos_2026-11-30.pdf")


def tabela(*a, **k):
    t = _tabela(*a, **k)
    t.spaceAfter = 8
    if len(a[1]) <= 7:
        t.setStyle([("NOSPLIT", (0, 0), (-1, -1))])
    return t


def pct(x, casas=1):
    return br(100 * x, casas) + "%"


def montar():
    r = json.loads((RES / "indices_resumo.json").read_text())
    jan = pd.concat([pd.read_csv(RES / "indices_janelas.csv"), pd.read_csv(RES / "etapas3_4_janelas.csv"),
                     pd.read_csv(RES / "regra_simples_janelas.csv")])
    jan = jan[jan["k"].isin(pd.read_csv(RES / "indices_janelas.csv")["k"].unique())]
    m = jan.groupby("modelo")[["acerto_300", "acerto_100", "auc"]].mean()
    comp = pd.read_csv(RES / "indices_comparacoes.csv").set_index(["alvo", "metrica"])
    nj = jan["k"].nunique()
    c24, c25 = r["confere_gevacz"]["2024"], r["confere_gevacz"]["2025"]
    ipo0, ipo1 = r["ipo_cidade_min_max"]
    ido0, ido1 = r["ido_cidade_min_max"]
    imo0, imo1 = r["imo_cidade_min_max"]
    a0, a1 = r["acima_100_por_ciclo_min_max"]
    p, ido = m.loc["persistencia"], m.loc["ido_area"]
    assert comp.loc[("ido_area", "acerto_300"), "vitorias"] == 0  # o texto diz que a área perde em todas as janelas

    st = [P("Métricas de infestação: o que o projeto mede e o que medem IPO, IDO e IMO", "titulo"),
          P("Grupo 4 · Projetos 6 · CESAR School · Priorização de ovitrampas no Recife · 30/11/2026", "sub")]

    st += [P("Resumo", "h1"),
           lista([
               "A vigilância usa três índices calculados com os dados da ovitrampa: <b>IPO</b> (quantas armadilhas têm ovos), "
               "<b>IDO</b> (quantos ovos há nas que têm) e <b>IMO</b> (quantos ovos há por armadilha examinada). Os três descrevem "
               "uma área num ciclo.",
               "O projeto mede outra coisa: <b>qual armadilha vai estar entre as 25% piores da cidade daqui a dois ciclos</b>. A "
               "unidade é a armadilha, a comparação é dentro do ciclo e o horizonte é o futuro.",
               f"Calculamos os três índices com a nossa base. Nas células que conseguimos parear, o IDO reproduz a planilha consolidada "
               f"da GEVACZ em {pct(c24['ido_igual'])} (2024) e {pct(c25['ido_igual'])} (2025).",
               f"No Recife o IPO fica entre {br(ipo0, 1)}% e {br(ipo1, 1)}% em todos os ciclos: quase toda armadilha tem ovo, então ele "
               "não distingue áreas.",
               f"Usar o IDO da área como lista de prioridade acerta {br(ido['acerto_300'])} nas 300 primeiras, contra "
               f"{br(p['acerto_300'])} da persistência (a contagem da própria armadilha) e perde nas {nj} janelas. Os índices descrevem "
               "bem a área, mas não escolhem armadilhas dentro dela.",
               "Conclusão: as abordagens se completam. Os índices servem para o boletim e para comparar com outras cidades; a métrica "
               "do projeto serve para montar a lista de onde agir primeiro."])]

    st += [P("1. Os três índices", "h1"),
           P("IPO e IDO são os índices do treinamento da GEVACZ (Treinamento OVT 2026). O IMO aparece na literatura sobre ovitrampas "
             f"(por exemplo, numa dissertação da Faculdade de Saúde Pública da USP). Nas notas da reunião os termos saíram como \"VTRAP\" e \"UV Trap\"; lemos como transcrição de "
             "\"ovitrap\", o nome da ovitrampa em inglês. O terceiro índice que se calcula com os dados existentes é o IMO."),
           tabela(["Índice", "Fórmula", "O que mede", "Unidade"], [
               ["IPO", "armadilhas positivas / armadilhas examinadas x 100", "Presença do vetor: em quantos pontos houve postura",
                "Área e ciclo"],
               ["IDO", "ovos / armadilhas positivas", "Intensidade onde há vetor", "Área e ciclo"],
               ["IMO", "ovos / armadilhas examinadas", "Intensidade média, contando as armadilhas sem ovo", "Área e ciclo"],
           ], [1.6 * cm, 5.4 * cm, 6.2 * cm, 3.8 * cm]),
           P("O slide do treinamento escreve o IDO com \"x 100\". A planilha consolidada da GEVACZ não multiplica (os valores são "
             "ovos por armadilha positiva), e seguimos a planilha.", "nota")]

    st += [CondPageBreak(8 * cm), P("2. Conferência com a planilha da GEVACZ", "h1"),
           P("A planilha \"Consolidados Distritos\" de 2024 e 2025 traz uma coluna por ciclo com o índice de cada área operacional. "
             "Calculamos IDO e IMO por área e ciclo com as leituras válidas do ETL (coleta não realizada fica de fora, nunca vira zero) "
             "e comparamos célula a célula."),
           tabela(["Ano", "Células na planilha", "Células pareadas", "Iguais ao nosso IDO", "Iguais ao nosso IMO"], [
               ["2024", c24["celulas_planilha"], c24["celulas"], pct(c24["ido_igual"]), pct(c24["imo_igual"])],
               ["2025", c25["celulas_planilha"], c25["celulas"], pct(c25["ido_igual"]), pct(c25["imo_igual"])],
           ], [1.8 * cm, 3.6 * cm, 3.4 * cm, 4.1 * cm, 4.1 * cm]),
           P(f"Confirma que o índice da planilha é o IDO (ovos por armadilha positiva). {len(c24['areas_sem_par'])} áreas da planilha "
             "(Recife, Ibura I a III, Cohab I a IV e outras) têm nome diferente no ETL e ficaram fora; não as pareamos à mão. Área "
             "sem armadilha positiva conta como 0, como na planilha. As células pareadas que não batem não foram "
             "investigadas uma a uma. O ETL corrige datas de coleta e reconcilia IDs de armadilha, e isso pode mudar a contagem de uma "
             "área num ciclo. Igual quer dizer diferença menor que 0,01.", "nota")]

    st += [CondPageBreak(8 * cm), P("3. A métrica do projeto, por extenso", "h1"),
           P("São três peças diferentes, e só as duas primeiras se comparam com os índices:"),
           lista([
               "<b>Estado da armadilha em t:</b> o percentil da contagem de ovos da armadilha entre todas as leituras válidas da cidade "
               "no ciclo t. Vai de 0 a 1 e não depende da época do ano.",
               "<b>Alvo:</b> y = 1 se a contagem da armadilha no ciclo t+2 ficar acima do percentil 75 da cidade em t+2; y = 0 se ficar "
               "abaixo; sem leitura em t+2, sem alvo. Por construção, cerca de 25% das armadilhas lidas são positivas em todo ciclo.",
               "<b>Avaliação:</b> acerto nas 300, a fração de armadilhas com y = 1 entre as 300 de maior escore em cada ciclo (300 é a "
               "capacidade de campo suposta). A AUC é a métrica secundária.",
           ]),
           P("Por que dois ciclos: a contagem leva cerca de 15 dias da coleta à digitação (p90 de 28 dias), e o ciclo dura 15. Por que percentil e não "
             f"um número fixo de ovos: a parcela de leituras acima de 100 ovos vai de {pct(a0)} a {pct(a1)} conforme o ciclo, então "
             "um limiar fixo marca metade da cidade num ciclo e quatro quintos em outro.")]

    st += [P("4. Os índices na nossa base", "h1"),
           tabela(["Índice", "Cidade, menor e maior ciclo", "Leitura"], [
               ["IPO", f"{br(ipo0, 1)}% a {br(ipo1, 1)}%",
                f"Saturado. Em {pct(r['ipo_area_ciclo_frac_100'])} das combinações área e ciclo, todas as armadilhas tinham ovo"],
               ["IDO", f"{br(ido0, 0)} a {br(ido1, 0)} ovos", "Varia com a época: a mesma área muda de nível de um ciclo para outro"],
               ["IMO", f"{br(imo0, 0)} a {br(imo1, 0)} ovos", "Quase igual ao IDO, porque quase toda armadilha é positiva"],
           ], [1.6 * cm, 4.6 * cm, 10.8 * cm]),
           P(f"Período: {r['ciclos']} ciclos, de 2024 a 2026. É uma descrição da base, não escolhe modelo nem variável.", "nota")]

    nome = {"floresta": "Floresta (modelo em produção)", "media4": "Média do percentil em 4 ciclos (sem treino)",
            "persistencia": "Persistência: contagem da armadilha em t", "ido_area": "IDO da área em t",
            "imo_area": "IMO da área em t", "ipo_area": "IPO da área em t"}
    linhas = []
    for k in ["floresta", "media4", "persistencia", "ido_area", "imo_area", "ipo_area"]:
        v = (f"{int(comp.loc[(k, 'acerto_300'), 'vitorias'])}/{nj}" if k.endswith("_area") else "·")
        linhas.append([nome[k], br(m.loc[k, "acerto_300"]), br(m.loc[k, "acerto_100"]), br(m.loc[k, "auc"]), v])
    st += [CondPageBreak(9 * cm), P("5. E se o índice da área fosse a lista de prioridade?", "h1"),
           P(f"Testamos nas mesmas {nj} janelas de seleção (ciclos 24 a 48) usadas para escolher os modelos. Cada armadilha recebe "
             "o índice da sua área no ciclo t, e as 300 de maior valor são marcadas. Armadilhas da mesma área empatam; no empate, "
             "contamos o valor esperado de um sorteio. O teste final (ciclos 50 a 57) não foi usado."),
           tabela(["Lista de prioridade", "Acerto nas 300", "Acerto nas 100", "AUC", "Vence a persistência"], linhas,
                  [6.4 * cm, 2.6 * cm, 2.6 * cm, 1.8 * cm, 3.6 * cm]),
           P(f"O IMO da própria armadilha no ciclo é a persistência: dentro de um ciclo, ordenar pela contagem ou pelo percentil dá a "
             f"mesma lista. A diferença entre as abordagens está na unidade: a combinação área e ciclo explica "
             f"{pct(r['eta2_log_ovos_area_ciclo'])} da variação de log(1 + ovos); o resto, {pct(1 - r['eta2_log_ovos_area_ciclo'], 0)}, "
             "está entre armadilhas da mesma área no mesmo ciclo, e é isso que o índice da área não enxerga. Com o IPO a lista fica perto do acaso "
             "(cerca de 25%), porque a maioria das áreas tem IPO de 100% em quase todo ciclo. Conferido no script: ordenar pelo "
             "percentil reproduz a persistência em todas as janelas, e toda armadilha teve o índice da sua área em t.", "nota")]

    st += [CondPageBreak(9 * cm), P("6. O que cada abordagem ganha", "h1"),
           tabela(["Abordagem", "Pergunta que responde", "Ganho", "Limite"], [
               ["IPO", "Onde há vetor?", "Simples, padrão nacional; bom para detectar reinfestação onde a infestação é baixa",
                "No Recife quase toda armadilha é positiva: não separa áreas"],
               ["IDO", "Quanto vetor há onde ele existe?", "Padrão nacional, comparável entre cidades e anos; é o que a GEVACZ já calcula",
                "Absoluto: sobe e desce com a época. Descreve a área, não ordena armadilhas"],
               ["IMO", "Quanto vetor há, em média, na área?", "Conta as armadilhas sem ovo, o que o IDO esconde",
                "Aqui fica quase igual ao IDO"],
               ["Métrica do projeto", "Qual armadilha estará entre as piores daqui a dois ciclos?",
                "Ordena pontos dentro da área, olha o futuro e não depende da época; vira uma lista de ação",
                "Relativa: não diz se a cidade piorou nem se compara com outra cidade"],
           ], [2.6 * cm, 4.1 * cm, 5.2 * cm, 5.1 * cm]),
           P("Proposta: manter os índices no relatório e no painel como situação da área (o mesmo número que a GEVACZ já usa) e a "
             "lista do modelo como prioridade de campo. Um não substitui o outro.")]

    st += [P("7. Limites", "h1"),
           lista(["Os índices foram calculados por área operacional da GEVACZ, que nem sempre coincide com o bairro oficial.",
                  "O acerto nas 300 pressupõe 300 visitas por ciclo; a capacidade real de campo ainda não foi informada pela GEVACZ."])]
    return st


if __name__ == "__main__":
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="Métricas de infestação · Grupo 4", author="Grupo 4")
    doc.build(montar(), onFirstPage=rodape, onLaterPages=rodape)
    print(SAIDA)
