"""Gera relatorios/explicacao_projeto_grupo4.pdf: o projeto explicado de forma simples para o professor.

Todos os números de resultado vêm dos CSVs de resultados/ e dos JSONs de data/processed/, nunca
digitados aqui; rodar de novo depois de uma nova avaliação atualiza o PDF.
Uso: uv run python relatorios/explicacao_professor.py
"""
import json
from datetime import date
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

RES, PROC = Path("resultados"), Path("data/processed")
SAIDA = Path("relatorios/explicacao_projeto_grupo4.pdf")
TERRACOTA, AREIA, CREME, TINTA, CINZA = (colors.HexColor(c) for c in
                                         ("#B55510", "#FAD29E", "#FFEBDA", "#1f1f1e", "#5f5e58"))
NOME = {"logistica": "Regressão logística (baseline)", "floresta": "Floresta aleatória",
        "gradient_boosting": "Gradient boosting", "arvore": "Árvore de decisão",
        "persistencia": "Persistência (referência)"}
BLOCO = {"vizinhanca": "vizinhança", "edl": "EDL", "operacao": "operação", "espaco": "espaço"}

base = getSampleStyleSheet()
S = {
    "titulo": ParagraphStyle("t", parent=base["Title"], fontName="Helvetica-Bold", fontSize=20, leading=24,
                             textColor=TINTA, alignment=TA_LEFT, spaceAfter=4),
    "sub": ParagraphStyle("s", parent=base["Normal"], fontSize=10.5, textColor=CINZA, spaceAfter=14),
    "h1": ParagraphStyle("h1", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=14, leading=18,
                         textColor=TERRACOTA, spaceBefore=14, spaceAfter=6),
    "p": ParagraphStyle("p", parent=base["Normal"], fontSize=10.5, leading=15, textColor=TINTA, spaceAfter=7),
    "nota": ParagraphStyle("n", parent=base["Normal"], fontSize=9, leading=12, textColor=CINZA, spaceAfter=8),
    "cel": ParagraphStyle("c", parent=base["Normal"], fontSize=9, leading=11.5, textColor=TINTA),
    "celb": ParagraphStyle("cb", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=9, leading=11.5,
                           textColor=TINTA),
}


def br(x, casas=3, sinal=False):
    if sinal and round(x, casas) == 0:
        x = 0.0  # evita '-0,000'
    s = f"{x:+.{casas}f}" if sinal and x != 0 else f"{x:.{casas}f}"
    return s.replace(".", ",")  # hífen, não '−': a Helvetica padrão do PDF não tem esse glifo


def mil(n):
    return f"{n:,}".replace(",", ".")


def P(texto, estilo="p"):
    return Paragraph(texto, S[estilo])


def lista(itens):
    return ListFlowable([ListItem(P(i), leftIndent=12, value="•") for i in itens], bulletType="bullet",
                        start="•", leftIndent=12, bulletFontSize=9)


def tabela(cab, linhas, larguras, destaque=None):
    dados = [[P(c, "celb") for c in cab]] + [[P(str(c), "cel") for c in ln] for ln in linhas]
    t = Table(dados, colWidths=larguras, repeatRows=1)
    estilo = [("BACKGROUND", (0, 0), (-1, 0), AREIA), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#e6e5e0")),
              ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if destaque is not None:
        estilo.append(("BACKGROUND", (0, destaque + 1), (-1, destaque + 1), CREME))
    t.setStyle(TableStyle(estilo))
    return t


def figura(arquivo, largura_cm):
    img = Image(str(arquivo))
    escala = largura_cm * cm / img.imageWidth
    img.drawWidth, img.drawHeight = img.imageWidth * escala, img.imageHeight * escala
    return img


def dados():
    jan = pd.read_csv(RES / "etapas3_4_janelas.csv")
    comp = pd.read_csv(RES / "etapas3_4_comparacoes.csv")
    rel = json.loads((PROC / "relatorio_etl.json").read_text())
    ficha = json.loads((PROC / "bootstrap_ficha.json").read_text())
    abl = {m: pd.read_csv(RES / f"ablacao_{m}_comparacoes.csv") for m in ("cumulativa", "isolada")}
    return jan, comp, rel, ficha, abl


def tabela_modelos(jan, comp):
    nj = jan["k"].nunique()
    g = jan.groupby("modelo").agg(a=("acerto_300", "mean"), dp=("acerto_300", "std"), auc=("auc", "mean"),
                                   tr=("auc_treino", "mean")).sort_values("a", ascending=False)
    vs = comp[(comp.base == "persistencia") & (comp.metrica == "acerto_300")].set_index("alvo")
    linhas = []
    for m, r in g.iterrows():
        v = f"{int(vs.loc[m, 'vitorias'])} de {nj}" if m in vs.index else "·"
        linhas.append([NOME[m], f"{br(r.a)} ± {br(r.dp)}", v, br(r.auc), br(r.tr - r.auc, sinal=True)])
    return g, nj, tabela(["Modelo", "Acerto nas 300 (média ± desvio)", "Vence a persistência", "AUC",
                          "Treino menos teste (AUC)"], linhas, [5.2 * cm, 3.6 * cm, 2.7 * cm, 1.6 * cm, 3.0 * cm],
                         destaque=list(g.index).index("logistica"))


def tabela_ablacao(abl):
    linhas = []
    for modo, df in abl.items():
        d = df[df.metrica == "acerto_300"].copy()
        d["modelo"] = d.base.str.split("|").str[0]
        d["conf"] = d.alvo.str.split("|").str[1]
        for conf in dict.fromkeys(d.conf):
            blocos = conf.removeprefix("sem_").split("_")
            nome = ("Sem " + ", ".join(BLOCO.get(b, b) for b in blocos)) if modo == "cumulativa" else \
                f"Sem {BLOCO.get(blocos[0], blocos[0])} (isolado)"
            if modo == "cumulativa" and len(blocos) == 4:
                nome = "Só histórico próprio e tempo"
            cel = []
            for m in ("logistica", "floresta"):
                r = d[(d.conf == conf) & (d.modelo == m)].iloc[0]
                perd = int(r.janelas - r.vitorias - r.empates)
                cel += [br(r.dif_media, sinal=True), f"{perd} de {int(r.janelas)}"]
            linhas.append([nome] + cel)
    return tabela(["Configuração", "Logística: diferença", "Logística: janelas piores",
                   "Floresta: diferença", "Floresta: janelas piores"], linhas,
                  [5.4 * cm, 2.8 * cm, 2.6 * cm, 2.8 * cm, 2.6 * cm])


def montar():
    jan, comp, rel, ficha, abl = dados()
    c = abl["cumulativa"]
    viz = c[(c.metrica == "acerto_300") & (c.alvo == "floresta|sem_vizinhanca")].iloc[0].copy()
    viz["piores"] = int(viz.janelas - viz.vitorias - viz.empates)
    viz["janelas"] = int(viz.janelas)
    g, nj, t_mod = tabela_modelos(jan, comp)
    melhor, ref = g.index[0], g.loc["persistencia"]
    ganho = (g.drop("persistencia").a - ref.a)
    lat = rel["latencia_dias_2026"]
    st = []

    st += [P("Priorização de ovitrampas no Recife", "titulo"),
           P(f"Grupo 4 · Projetos 6 · CESAR School · {date.today().strftime('%d/%m/%Y')}", "sub")]

    st += [P("1. A pergunta do projeto", "h1"),
           P("A Prefeitura do Recife monitora o mosquito <i>Aedes aegypti</i> com cerca de 2.900 armadilhas de ovos "
             "(ovitrampas), lidas a cada 15 dias. Com o resultado, a GEVACZ decide onde instalar Estações "
             "Disseminadoras de Larvicida (EDLs). Essa escolha hoje é manual. Nosso projeto responde a uma pergunta "
             "só: <b>quais armadilhas priorizar no próximo ciclo de coleta</b>, usando aprendizado de máquina.")]

    st += [P("2. Como chegamos a essa pergunta", "h1"),
           lista(["<b>Agosto:</b> começamos com autômatos celulares aplicados a epidemias e delimitamos o tema "
                  "pela pesquisa bibliográfica.",
                  "<b>Setembro:</b> a entrevista com o pesquisador Jones Albuquerque (iLIKA-UFPE) mostrou que dados de "
                  "casos notificados medem o atraso do sistema de saúde, não a doença. Com a orientação, trocamos o "
                  "dado: em vez de casos, a contagem de ovos, que mede o mosquito diretamente.",
                  "<b>Outubro:</b> recebemos os dados da GEVACZ e passamos à parte prática: base de dados, "
                  "formulação do problema, comparação de modelos e análise das variáveis."])]

    st += [P("3. Os dados", "h1"),
           P(f"São {mil(rel['leituras_validas'])} leituras de {mil(rel['ovitrampas_com_leitura'])} armadilhas, em "
             f"{rel['ciclos_t']} ciclos de 2024 a 2026. Três fatos medidos nesses dados orientaram o projeto:"),
           lista([f"<b>O limiar oficial de 100 ovos não serve para priorizar:</b> {br(rel['pct_leituras_acima_100'], 1)}% "
                  "das leituras passam dele. Por isso usamos uma posição relativa: estar entre os 25% piores do ciclo.",
                  f"<b>O dado chega atrasado:</b> da coleta à digitação passam {lat['coleta_digitacao_mediana']:.0f} "
                  "dias, o tamanho de um ciclo inteiro. Por isso a previsão mira <b>dois ciclos à frente</b>.",
                  "<b>Os códigos mudaram em 2026:</b> alguns bairros trocaram o prefixo das armadilhas. Ligamos a "
                  "mesma armadilha entre os anos para não perder o histórico."])]

    st += [P("4. Como formulamos o problema", "h1"),
           tabela(["Elemento", "Escolha", "Por quê"], [
               ["Unidade", "Uma armadilha em um ciclo", "É o que a vigilância observa e decide"],
               ["Alvo", "Estar entre os 25% piores dois ciclos depois", "Neutraliza a estação do ano e respeita o atraso"],
               ["Métrica principal", "Acerto nas 300 primeiras da lista",
                "A equipe visita um número limitado de pontos; o que importa é acertar o topo"],
               ["Variáveis", f"{ficha['n_features']}, em 6 grupos", "Histórico próprio, vizinhança a 500 m, operação, "
                "EDL, espaço e tempo, todas com informação disponível no momento"],
               ["Referência", "Persistência", "Supor que quem está ruim agora continua ruim; o modelo precisa vencer isso"],
           ], [3.0 * cm, 5.0 * cm, 7.6 * cm])]

    st += [P("5. Como validamos", "h1"),
           P("Não usamos o k-fold comum. Ele sorteia linhas e colocaria a mesma armadilha no treino e no teste em "
             "ciclos vizinhos, o que deixaria o resultado otimista. Usamos <b>validação em blocos de tempo</b>: "
             f"cada janela treina com o passado e mede num ciclo futuro, com uma folga de dois ciclos. São {nj} janelas, "
             f"do ciclo {jan['k'].min()} ao {jan['k'].max()}."),
           P("<b>Teste final guardado:</b> os ciclos 50 a 57 ficam fora de toda escolha de modelo, de variáveis e de "
             "parâmetros. Eles serão medidos uma única vez, no fim. O código bloqueia o uso desses ciclos e tem testes "
             "automáticos para isso. Os próximos ciclos de 2026 servirão como um segundo teste, nunca visto.")]

    st += [P("6. Resultados", "h1"),
           P(f"Todos os modelos superam a referência. O melhor, {NOME[melhor].lower()}, acerta "
             f"{br(g.loc[melhor].a)} nas 300 primeiras, contra {br(ref.a)} da persistência. Em palavras simples: de cada "
             f"100 armadilhas apontadas, cerca de {round(g.loc[melhor].a * 100)} estão de fato entre as piores dois "
             f"ciclos depois; a persistência acerta {round(ref.a * 100)}, e o acaso acertaria 25."),
           t_mod, Spacer(1, 4),
           P("A linha destacada é o modelo baseline exigido pela disciplina. \"Treino menos teste\" mede sobreajuste: "
             "quanto maior, mais o modelo decorou o treino.", "nota"),
           P(f"<b>Leitura crítica.</b> O ganho sobre a persistência fica entre {br(ganho.min() * 100, 1)} e "
             f"{br(ganho.max() * 100, 1)} pontos percentuais. É pequeno, mas se repete em quase todas as janelas. "
             "Os três melhores modelos empatam na prática, porque a diferença entre eles é menor que a variação de uma "
             "janela para outra. A floresta decora um pouco o treino, sem perder no teste; a logística não decora "
             "nada e é a mais fácil de explicar."),
           KeepTogether([figura(RES / "graficos" / "acerto300_por_janela.png", 16),
                         P("Acerto nas 300 primeiras em cada janela. Os modelos ficam acima da persistência (rosa) em "
                           "quase todos os ciclos.", "nota")])]

    st += [P("7. O que cada grupo de variáveis acrescenta", "h1"),
           P("Retiramos grupos de variáveis e medimos a diferença no acerto nas 300, janela a janela, contra o "
             "modelo completo. Diferença perto de zero quer dizer que o grupo não faz falta."),
           KeepTogether([tabela_ablacao(abl), Spacer(1, 6)]),
           P("<b>Conclusão.</b> O histórico da própria armadilha carrega quase todo o sinal. A vizinhança de 500 "
             "metros, que era a ideia de origem do autômato celular, não acrescenta nada na regressão logística. "
             f"Na floresta, que captaria efeitos combinados, tirá-la custa {br(-viz.dif_media * 100, 1)} ponto e piora "
             f"{viz.piores} de {viz.janelas} janelas: um efeito pequeno, dentro da variação entre janelas. É um "
             "resultado negativo bem medido: ele não encerra a questão espacial, mas define o que testar a seguir.")]

    st += [PageBreak(), P("8. O que melhoramos nesta rodada", "h1"),
           lista(["Todo o caminho, das planilhas brutas aos resultados, roda por comando e tem testes automáticos.",
                  "Os experimentos ficam registrados no MLflow, com parâmetros, métricas, modelos salvos e gráficos.",
                  "Cada modelo também é medido numa partição de validação separada, com curva ROC e matriz de confusão.",
                  "A análise das variáveis passou a usar também a floresta aleatória, além da regressão logística.",
                  "O teste final ficou guardado no código, fora de toda escolha."])]

    st += [P("9. Requisitos de Machine Learning da disciplina", "h1"),
           tabela(["Requisito", "Situação"], [
               ["Bootstrap dataset, coletor simulado e MQTT", "Parcial: base pronta; falta o coletor com MQTT"],
               ["Pipeline com Airflow e notebook de EDA", "Parcial: preparação em scripts; faltam Airflow e notebook"],
               ["Modelo baseline com MLflow", "Atendido"],
               ["Três ou mais modelos com visualizações", "Atendido"],
               ["Otimização de hiperparâmetros", "A iniciar (Optuna, só nas janelas de seleção)"],
               ["Validação cruzada e sobreajuste", "Atendido, com validação em blocos de tempo"],
               ["Integração, Docker Compose e dashboard", "A iniciar"],
           ], [8.0 * cm, 7.6 * cm])]

    st += [P("10. Próximos passos", "h1"),
           lista(["Ligar o ranking das armadilhas aos 379 pontos onde as EDLs são instaladas.",
                  "Testar outros raios de vizinhança e incluir chuva e temperatura.",
                  "Otimizar os hiperparâmetros com Optuna, só nas janelas de seleção, e medir o teste final uma vez.",
                  "Montar o notebook de EDA e a orquestração com Airflow.",
                  "Simular o coletor digital com MQTT, integrar o modelo, subir tudo com Docker Compose e fazer o painel.",
                  "Validar o ranking de um ciclo com a GEVACZ."])]

    st += [P("11. Perguntas para o professor", "h1"),
           lista(["Um resultado negativo bem medido, como a vizinhança que não contribui, conta como entrega?",
                  "A validação em blocos de tempo atende ao requisito de validação cruzada?",
                  "O tempo restante deve ir mais para experimentos ou para a infraestrutura (MQTT, Airflow, Docker, painel)?"])]
    return st


def rodape(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(CINZA)
    canvas.drawString(2 * cm, 1.2 * cm, "Grupo 4 · Priorização de ovitrampas no Recife")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"página {doc.page}")
    canvas.restoreState()


if __name__ == "__main__":
    SAIDA.parent.mkdir(exist_ok=True)
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="Priorização de ovitrampas no Recife", author="Grupo 4")
    doc.build(montar(), onFirstPage=rodape, onLaterPages=rodape)
    print(SAIDA)
