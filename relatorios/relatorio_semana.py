"""Gera relatorios/relatorio_semana_2026-11-09.pdf: o que mudou de 03/11 para 09/11, com o contexto completo.

Os números desta semana vêm dos CSVs de resultados/ e dos JSONs de data/processed/. Os números da semana passada
(ANTES) são os medidos e registrados no CLAUDE.md em 27/10 e 03/11, antes da refatoração; os CSVs daquela rodada
foram sobrescritos. Também grava relatorios/numeros_semana.json, lido pelo gerador do panorama em .docx.
Uso: uv run python relatorios/relatorio_semana.py
"""
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import KeepTogether, PageBreak, SimpleDocTemplate, Spacer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from explicacao_professor import NOME, P, br, lista, mil, rodape, tabela  # noqa: E402

RES, PROC = Path("resultados"), Path("data/processed")
SAIDA = Path("relatorios/relatorio_semana_2026-11-09.pdf")
NUMEROS = Path("relatorios/numeros_semana.json")
CEN = {"primeira_contagem": "Primeira contagem (adotado)", "inicio_programa": "Início do programa",
       "mediana_conhecida": "Mediana das datas conhecidas", "sem_data_inativa": "PE sem data nunca conta",
       "primeira_contagem+flag": "Primeira contagem + flag como variável"}
# Medidos em 27/10 (etapas 3-4, ablação) e 03/11 (PE, raio), registrados no CLAUDE.md.
ANTES = {"acerto_300": {"floresta": 0.520, "logistica": 0.518, "gradient_boosting": 0.516, "arvore": 0.502,
                        "persistencia": 0.473},
         "auc": {"floresta": 0.733, "logistica": 0.733, "gradient_boosting": 0.733, "arvore": 0.726, "persistencia": 0.682},
         "pe_20": {"floresta": 0.615, "logistica": 0.612, "persistencia": 0.508, "edl_atual": 0.146},
         "pe_50": {"floresta": 0.482, "logistica": 0.483, "persistencia": 0.455, "edl_atual": 0.203},
         "pe_auc": {"floresta": 0.757, "logistica": 0.755, "persistencia": 0.708, "edl_atual": 0.449},
         "abl_floresta_sem_viz": -0.0033}


def ler():
    d = {"rel": json.loads((PROC / "relatorio_etl.json").read_text()),
         "ficha": json.loads((PROC / "bootstrap_ficha.json").read_text()),
         "jan": pd.read_csv(RES / "etapas3_4_janelas.csv"), "comp": pd.read_csv(RES / "etapas3_4_comparacoes.csv"),
         "pe": pd.read_csv(RES / "pe_janelas.csv"), "pe_comp": pd.read_csv(RES / "pe_comparacoes.csv"),
         "abl": pd.read_csv(RES / "ablacao_cumulativa_comparacoes.csv"),
         "abl_iso": pd.read_csv(RES / "ablacao_isolada_comparacoes.csv"),
         "raio": pd.read_csv(RES / "vizinhanca_raio_janelas.csv"),
         "cen": pd.read_csv(RES / "cenarios_edl_janelas.csv"), "cen_comp": pd.read_csv(RES / "cenarios_edl_comparacoes.csv"),
         "cen_pe": pd.read_csv(RES / "cenarios_edl_pe.csv"),
         "clima": pd.read_csv(RES / "clima_janelas.csv"), "clima_comp": pd.read_csv(RES / "clima_comparacoes.csv"),
         "clima_var": json.loads((RES / "clima_variancia_ciclo.json").read_text()),
         "opt": pd.read_csv(RES / "otimizacao_janelas.csv"), "opt_comp": pd.read_csv(RES / "otimizacao_comparacoes.csv"),
         "opt_best": json.loads((RES / "otimizacao_melhores.json").read_text()),
         "opt_tent": pd.read_csv(RES / "otimizacao_tentativas.csv"),
         "hc": pd.read_csv(RES / "historico_curto.csv"),
         "inst": pd.read_csv(PROC / "edl_instalacao.csv"), "edl": pd.read_csv(PROC / "edl.csv")}
    return d


def comp_linha(c, alvo, met="acerto_300", base=None):
    q = c[(c.alvo == alvo) & (c.metrica == met)]
    if base:
        q = q[q.base == base]
    r = q.iloc[0]
    perd = int(r.janelas - r.vitorias - r.empates)
    return r, f"{int(r.vitorias)}/{int(r.empates)}/{perd}"


def montar(d):
    rel, ficha, jan = d["rel"], d["ficha"], d["jan"]
    g = jan.groupby("modelo").agg(a=("acerto_300", "mean"), dp=("acerto_300", "std"), a100=("acerto_100", "mean"),
                                   auc=("auc", "mean"), tr=("auc_treino", "mean"))
    nj = jan["k"].nunique()
    vs = d["comp"][(d["comp"].base == "persistencia") & (d["comp"].metrica == "acerto_300")].set_index("alvo")
    pe = d["pe"].groupby("modelo")[["acerto_pe_50", "acerto_pe_20", "auc_pe"]].mean()
    edl, inst = d["edl"], d["inst"]
    ativos = edl[~edl["retirada"]]
    com_coord = ativos[ativos["coord_ok"]]
    n_sem_data = int(com_coord["dt_instalacao"].isna().sum())
    n_mes = int((com_coord["dt_instalacao"].notna() & ~com_coord["dt_instalacao_exata"].astype(bool)).sum())
    lat = rel["latencia_dias_2026"]
    st = []

    st += [P("Relatório da semana: de 03/11 a 09/11/2026", "titulo"),
           P(f"Grupo 4 · Projetos 6 · CESAR School · Priorização de ovitrampas no Recife · gerado em "
             f"{date.today().strftime('%d/%m/%Y')}", "sub")]

    st += [P("Resumo da semana", "h1"),
           lista([
               "<b>Acatamos a orientação sobre as datas de instalação das EDLs.</b> O PE sem data passa a usar a data da "
               "primeira contagem de ovos do seu entorno, ganha uma flag de imprecisão e a escolha virou um processo de "
               "simulação com quatro cenários. O código que dependia da regra antiga foi refatorado.",
               "<b>Ao validar a etapa, achamos e corrigimos um erro na base:</b> "
               f"{mil(rel['datas_ano_corrigido'])} datas de coleta dos últimos ciclos de 2024 e 2025 estavam com o ano "
               "seguinte digitado. Isso ativava, em 2025, EDLs que só foram instaladas em 2026.",
               "<b>Rodamos de novo todas as etapas</b> (comparação de modelos, ablação, ranking de PEs e raio). As "
               "conclusões se mantêm, com diferenças na terceira casa decimal.",
               "<b>Avançamos a etapa 5:</b> chuva e temperatura, vizinhança onde o histórico é curto e otimização de "
               "hiperparâmetros com Optuna (requisito da disciplina), tudo só nas janelas de seleção.",
           ])]

    st += [P("1. Contexto do projeto", "h1"),
           P("A Prefeitura do Recife monitora o <i>Aedes aegypti</i> com cerca de 2.900 ovitrampas, armadilhas de ovos "
             "lidas a cada 15 dias pela GEVACZ. Com esse resultado, a gerência decide onde instalar Estações "
             "Disseminadoras de Larvicida (EDLs), que ficam em pontos estratégicos (PEs) como borracharias, ferros-velhos "
             "e obras. Hoje essa escolha é feita à mão, em planilha. O projeto responde a uma pergunta: <b>onde agir "
             "primeiro</b>, ou seja, quais armadilhas e quais PEs estarão entre os piores daqui a dois ciclos."),
           P("<b>Histórico.</b> Começamos em agosto com autômatos celulares aplicados a epidemias. A imersão com o "
             "pesquisador Jones Albuquerque mostrou que casos notificados medem o atraso do sistema de saúde, não a "
             "doença; com a orientação, trocamos o dado de casos pela contagem de ovos, que mede o vetor. Em outubro "
             "recebemos os dados da GEVACZ e fizemos as etapas 1 a 4 da trilha (dados, preparação, referência, "
             "comparação). Estamos na etapa 5 de 6 (ajuste); a 6 é a integração com infraestrutura e painel."),
           tabela(["Elemento", "Escolha", "Por quê"], [
               ["Dados", f"{mil(rel['leituras_validas'])} leituras de {mil(rel['ovitrampas_com_leitura'])} armadilhas em "
                f"{rel['ciclos_t']} ciclos (2024 a 2026)", "Planilhas da GEVACZ consolidadas pelo nosso ETL"],
               ["Alvo", "Estar acima do p75 do próprio ciclo dois ciclos depois (t+2)",
                f"Da coleta à digitação passam {lat['coleta_digitacao_mediana']:.0f} dias (p90 de "
                f"{lat['coleta_digitacao_p90']:.0f}); o limiar de 100 ovos é superado por "
                f"{br(rel['pct_leituras_acima_100'], 1)}% das leituras"],
               ["Variáveis", f"{ficha['n_features']} em 6 grupos", "Histórico próprio, vizinhança a 500 m, operação, EDL, "
                "espaço e tempo; só informação disponível em t"],
               ["Base de modelagem", f"{mil(ficha['linhas'])} linhas, {mil(ficha['ovitrampas'])} armadilhas com "
                f"coordenada, {br(ficha['taxa_positivos'] * 100, 1)}% de positivos", "Armadilhas sem coordenada válida não entram na grade"],
               ["Métrica", "Acerto nas 300 primeiras (e nas 100); AUC", "A equipe de campo visita um número limitado de pontos"],
               ["Validação", f"{nj} janelas temporais (ciclos {jan.k.min()} a {jan.k.max()}), treino até k-2",
                "Sortear linhas vazaria pelo rótulo t+2"],
               ["Teste final", "Ciclos 50 a 57 congelados", "Medidos uma única vez, depois da etapa 5"],
           ], [2.8 * cm, 6.2 * cm, 7.0 * cm])]

    # 2. orientação EDL
    cp = d["cen_pe"].set_index("cenario")
    st += [P("2. Orientação do professor: data de instalação das EDLs", "h1"),
           P("<b>Situação anterior.</b> A planilha de EDL da GEVACZ traz data de instalação para parte dos PEs. "
             f"Entre os {len(com_coord)} PEs ativos com coordenada válida (os que entram no modelo), {n_sem_data} não "
             f"têm data e {n_mes} têm só o mês. Até 03/11, o PE sem data era tratado como \"sempre ativo\", uma "
             "regra implícita escondida numa máscara do código."),
           P("<b>Orientação recebida e acatada.</b> (1) usar a data da primeira contagem como data de instalação; "
             "(2) marcar essas datas com uma flag de imprecisão; (3) tratar a escolha como processo de simulação. "
             "As três partes foram implementadas:"),
           lista([
               "<b>Data da primeira contagem:</b> o PE sem data passa a ser instalado na data da primeira contagem de "
               "ovos de alguma armadilha a até 500 m dele (o alcance de voo do Aedes usado no projeto). Sem armadilha "
               "no raio, vale a primeira contagem da série. A data passou a existir de forma explícita, em "
               "<font face='Courier'>data/processed/edl_instalacao.csv</font>.",
               f"<b>Flag de imprecisão:</b> {int(inst['instalacao_imprecisa'].sum())} dos {len(inst)} PEs ficam marcados "
               "(data imputada ou anotada só com o mês). A flag acompanha o ranking de PEs e cada linha do bootstrap "
               f"recebe a fração das EDLs a até 500 m com data imprecisa: {br(ficha['edl']['linhas_com_edl_imprecisa_pct'], 1)}% "
               "das linhas têm alguma. Essa fração não entra no modelo principal; ela é usada para separar as métricas "
               "e testada como variável num cenário.",
               "<b>Simulação:</b> cada hipótese de data é um cenário. O bootstrap é remontado com ela e roda no "
               "protocolo de seleção com logística e floresta. Assim se mede quanto a conclusão depende de uma data "
               "que não conhecemos.",
           ]),
           P("<b>O que foi refatorado.</b> O ETL passou a registrar se a data da planilha é exata; o bootstrap ganhou a "
             "função que data cada PE conforme o cenário e grava a data usada e a flag; a referência \"alocação atual\" "
             "do ranking de PEs passou a contar só as EDLs já instaladas em cada ciclo (antes contava a quantidade de "
             "hoje em todos os ciclos); testes novos cobrem a imputação, a flag e o cenário sem data."),
           ]
    cen = d["cen"].copy()
    cen["m"], cen["c"] = cen["modelo"].str.split("|").str[0], cen["modelo"].str.split("|").str[1]
    cg = cen.groupby(["c", "m"]).agg(a=("acerto_300", "mean"), auc=("auc", "mean"), ai=("auc_com_imprecisa", "mean"),
                                     ap=("auc_sem_imprecisa", "mean"))
    linhas = []
    for c in CEN:
        if c not in cg.index.get_level_values(0):
            continue
        cel = [CEN[c], str(int(cp.loc[c.split("+")[0], "pe_ativos_ate_k48"]))]
        for m in ("logistica", "floresta"):
            r = cg.loc[(c, m)]
            if c == "primeira_contagem":
                cel += [br(r.a), "referência"]
            else:
                rr, vde = comp_linha(d["cen_comp"], f"{m}|{c}", base=f"{m}|primeira_contagem")
                cel += [br(r.a), f"{br(rr.dif_media, 4, sinal=True)} ({vde})"]
        linhas.append(cel)
    dif_max = d["cen_comp"][d["cen_comp"].metrica == "acerto_300"]["dif_media"].abs().max()
    adot = cg.loc["primeira_contagem"]
    st += [KeepTogether([P("<b>Resultado da simulação</b> (13 janelas, acerto nas 300; V/E/D = janelas em que o cenário "
                           "venceu, empatou ou perdeu contra o adotado):"),
                         tabela(["Cenário para o PE sem data", "PEs ativos até o ciclo 48", "Logística", "Diferença (V/E/D)",
                                 "Floresta", "Diferença (V/E/D)"], linhas,
                                [4.4 * cm, 2.2 * cm, 1.9 * cm, 2.6 * cm, 1.9 * cm, 2.6 * cm], destaque=0)]),
           Spacer(1, 4),
           P(f"<b>Leitura.</b> A maior diferença entre cenários é de {br(dif_max * 100, 2)} ponto no acerto nas 300, "
             "abaixo da variação entre janelas. A conclusão do projeto não depende da data suposta para os PEs sem data, "
             "o que é coerente com a ablação (o bloco de EDL quase não pesa). A AUC no cenário adotado, separada pelas "
             f"linhas com e sem EDL imprecisa no raio, fica em {br(adot.loc['floresta'].ai)} e {br(adot.loc['floresta'].ap)} "
             f"na floresta ({br(adot.loc['logistica'].ai)} e {br(adot.loc['logistica'].ap)} na logística): o modelo não "
             "acerta pior onde a data é incerta, e usar a flag como variável não acrescenta nada. Os cenários \"mediana\" "
             "e \"nunca conta\" dão o mesmo número porque, nos dois, nenhum PE sem data está ativo até o ciclo 48. O que "
             "continua sem resposta é o efeito da EDL sobre os ovos, que só pode ser medido com as datas reais."),
           P("<b>Na prática</b>, a regra adotada coincide com a anterior para as armadilhas a até 500 m de um PE (a EDL "
             "está ativa sempre que alguma delas é lida); mudam a distância ao PE mais próximo para armadilhas mais "
             "longe e, sobretudo, a transparência: a data agora existe, tem origem registrada e é marcada.", "nota")]

    # 3. bug de datas
    st += [P("3. Erro encontrado na validação: ano digitado errado", "h1"),
           P(f"Ao conferir as datas por ciclo, vimos que {mil(rel['datas_ano_corrigido'])} coletas dos ciclos finais de "
             "2024 e de 2025 estavam com o ano seguinte (por exemplo, 27/11/2026 no ciclo 21 de 2025). A regra antiga "
             "aceitava o ano seguinte por causa da virada de ano do ciclo 24. Como a ativação da EDL compara a data de "
             "instalação com a data do ciclo, as EDLs instaladas até novembro de 2026 apareciam ativas nos ciclos 21 a "
             "23 de 2025: uma variável de t usando informação do futuro."),
           P("<b>Correção:</b> uma data do ano seguinte a partir de março não cabe em nenhum ciclo e volta um ano; "
             "janeiro e fevereiro seguem válidos para o ciclo 24. As datas por ciclo agora crescem sem saltos. A "
             "contagem de ovos e o índice de tempo não mudam (o tempo vem de ano e ciclo). Teste novo cobre a regra.")]

    # 4. revalidação
    linhas = []
    for m in ["floresta", "logistica", "gradient_boosting", "arvore", "persistencia"]:
        r = g.loc[m]
        v = f"{int(vs.loc[m, 'vitorias'])}/{nj}" if m in vs.index else "·"
        linhas.append([NOME[m], br(ANTES["acerto_300"][m]), f"{br(r.a)} ± {br(r.dp)}", br(r.a100), br(ANTES['auc'][m]),
                       br(r.auc), v, br(r.tr - r.auc, sinal=True)])
    rv, vde = comp_linha(d["abl"], "floresta|sem_vizinhanca")
    rl, vdl = comp_linha(d["abl"], "logistica|sem_vizinhanca")
    raio = d["raio"].groupby("modelo")["acerto_300"].mean()
    linhas_pe = [[NOME.get(m, "Alocação atual (EDLs ativas no ciclo)"), br(ANTES["pe_50"][m]), br(pe.loc[m, "acerto_pe_50"]),
                  br(ANTES["pe_20"][m]), br(pe.loc[m, "acerto_pe_20"]), br(ANTES["pe_auc"][m]), br(pe.loc[m, "auc_pe"])]
                 for m in ["floresta", "logistica", "persistencia", "edl_atual"]]
    st += [P("4. Revalidação da etapa atual depois da refatoração", "h1"),
           P("Com o ETL e o bootstrap refeitos, rodamos de novo todas as etapas concluídas. Antes = rodada de 27/10 e "
             "03/11; agora = 09/11, mesmas 13 janelas."),
           tabela(["Modelo", "Acerto 300 antes", "Acerto 300 agora", "Acerto 100", "AUC antes", "AUC agora",
                   "Vence persist.", "Treino menos teste"], linhas,
                  [3.6 * cm, 1.7 * cm, 2.6 * cm, 1.6 * cm, 1.5 * cm, 1.5 * cm, 1.6 * cm, 1.9 * cm], destaque=1),
           Spacer(1, 6),
           lista([f"<b>Modelos:</b> a ordem e as distâncias se mantêm. Floresta, logística e gradient boosting seguem "
                  "empatados na prática; todos vencem a persistência na AUC em todas as janelas.",
                  f"<b>Ablação:</b> tirar a vizinhança custa {br(rl.dif_media, 4, sinal=True)} na logística (V/E/D {vdl}) e "
                  f"{br(rv.dif_media, 4, sinal=True)} na floresta ({vde}); antes era {br(ANTES['abl_floresta_sem_viz'], 4, sinal=True)} "
                  "na floresta. Continua dentro do ruído. Na ablação isolada da floresta, tirar o bloco de operação "
                  f"passou de {br(-0.0005, 4, sinal=True)} para {br(d['abl_op_flor'].dif_media, 4, sinal=True)} "
                  f"({d['abl_op_flor_vde']}) sem que essas variáveis tenham mudado: só as de EDL mudaram. Isso dá a "
                  "escala do ruído da própria floresta entre rodadas (cerca de meio ponto) e reforça que diferenças "
                  "desse tamanho não sustentam conclusão.",
                  f"<b>Raio:</b> com 250, 500 e 1.000 m o acerto nas 300 fica entre {br(raio.min(), 3)} e {br(raio.max(), 3)}.",
                  ]),
           KeepTogether([P("<b>Ranking de PEs</b> (média das 13 janelas):"),
                         tabela(["Referência ou modelo", "Acerto 50 antes", "Acerto 50 agora", "Acerto 20 antes",
                                 "Acerto 20 agora", "AUC antes", "AUC agora"], linhas_pe,
                                [5.0 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm])]),
           P("A alocação atual mudou de leitura: agora conta só as EDLs instaladas até o ciclo, e nas janelas de seleção "
             "(até janeiro de 2026) a maior parte dos PEs com data ainda não tinha EDL. Ela segue apenas indicativa.", "nota")]

    # 5. avanço etapa 5
    cl = d["clima"].groupby("modelo")[["acerto_300", "auc"]].mean()
    linhas_cl = []
    for m in ("logistica", "floresta"):
        r, v = comp_linha(d["clima_comp"], f"{m}|completo+clima")
        ra, va = comp_linha(d["clima_comp"], f"{m}|completo+clima", "auc")
        linhas_cl.append([NOME[m], br(cl.loc[f"{m}|completo", "acerto_300"]), br(cl.loc[f"{m}|completo+clima", "acerto_300"]),
                          f"{br(r.dif_media, 4, sinal=True)} ({v})", f"{br(ra.dif_media, 4, sinal=True)} ({va})"])
    cv = d["clima_var"]
    st += [P("5. Avanço da semana na etapa 5 (ajuste)", "h1"),
           P("5.1 Chuva e temperatura", "h1"),
           P("Baixamos chuva e temperatura diárias da reanálise histórica do Open-Meteo, um ponto por Distrito "
             "Sanitário, e criamos três variáveis: chuva acumulada em 15 e 30 dias e temperatura média em 15 dias, "
             "sempre terminando na data de coleta (sem informação do futuro). A reanálise tem grade de cerca de 10 km, e o "
             "Recife cai em três células."),
           tabela(["Modelo", "Sem clima", "Com clima", "Diferença no acerto 300 (V/E/D)", "Diferença na AUC (V/E/D)"],
                  linhas_cl, [3.8 * cm, 2.0 * cm, 2.0 * cm, 4.2 * cm, 4.0 * cm]),
           Spacer(1, 4),
           P(f"<b>Leitura.</b> O ciclo explica {br(cv['chuva_15d'] * 100, 0)}% da variação da chuva de 15 dias e "
             f"{br(cv['temp_15d'] * 100, 0)}% da temperatura: o clima é quase o mesmo para a cidade inteira em cada ciclo. "
             "Como o alvo é relativo ao próprio ciclo, um clima comum a todos não muda a ordem das armadilhas. O "
             "resultado confirma a hipótese que tínhamos registrado antes de rodar. O clima continua útil para prever o "
             "nível geral de infestação, que é outra pergunta.")]

    hc = d["hc"]
    linhas_hc = [[f"até {int(r.corte)} leituras" if r.estrato == "curto" else f"mais de {int(r.corte)}", NOME[r.modelo],
                  mil(int(r.linhas)), br(r.auc_completo), br(r.auc_sem_vizinhanca), br(r.dif_auc, 4, sinal=True),
                  f"{br(r.dif_ic95_inf, 3, sinal=True)} a {br(r.dif_ic95_sup, 3, sinal=True)}" if r.estrato == "curto" else "·"]
                 for r in hc.itertuples()]
    st += [P("5.2 Vizinhança onde o histórico é curto", "h1"),
           P("A hipótese do autômato celular é que os vizinhos ajudam quando a armadilha tem pouco histórico. Juntamos as "
             "previsões das 13 janelas e comparamos a AUC com e sem o bloco de vizinhança nas linhas com histórico curto."),
           tabela(["Histórico", "Modelo", "Linhas", "AUC com viz.", "AUC sem viz.", "Diferença", "IC 95% (bootstrap)"],
                  linhas_hc, [2.4 * cm, 3.4 * cm, 1.6 * cm, 1.8 * cm, 1.8 * cm, 1.9 * cm, 3.1 * cm]),
           Spacer(1, 4),
           P("<b>Leitura.</b> As primeiras medições indicam o sentido que a hipótese previa: com histórico curto, a "
             "vizinhança acrescenta mais à AUC do que com histórico longo. Mas nas janelas de seleção quase não há "
             "armadilhas novas, porque a rede cresceu em 2026, depois do ciclo 48. Com tão poucas linhas, o intervalo "
             "inclui o zero e não permite concluir. Esse teste fica para os "
             "ciclos novos de 2026, que serão o segundo teste. O intervalo é um bootstrap de linhas e ignora a "
             "dependência entre linhas da mesma armadilha, então é otimista.", "p")]

    oc = d["opt_comp"]
    linhas_opt = []
    for m in ("logistica", "floresta", "gradient_boosting"):
        b = d["opt_best"][m]
        re_, ve = comp_linha(oc[oc.janelas_usadas == "externas"], f"{m}|otimizado")
        ra, va = comp_linha(oc[oc.janelas_usadas == "externas"], f"{m}|otimizado", "auc")
        params = ", ".join(f"{k}={br(v, 3) if isinstance(v, float) else v}" for k, v in b["params"].items())
        linhas_opt.append([NOME[m], params, br(b["padrao_acerto_300_externas"]), br(b["otimizado_acerto_300_externas"]),
                           f"{br(re_.dif_media, 4, sinal=True)} ({ve})", f"{br(ra.dif_media, 4, sinal=True)} ({va})"])
    nt = d["opt_tent"].groupby("modelo").size()
    st += [P("5.3 Otimização de hiperparâmetros com Optuna", "h1"),
           P("Requisito da disciplina. Para não medir o ganho nas mesmas janelas que escolheram, usamos validação aninhada "
             "dentro da seleção: o Optuna (amostrador TPE, semente fixa) escolhe pela média do acerto nas 300 nas janelas "
             "26, 30, 34 e 38, e o escolhido é comparado com o padrão nas janelas 40 a 48, que ele nunca viu. "
             f"Foram {nt.get('logistica', 0)} tentativas na logística, {nt.get('floresta', 0)} na floresta e "
             f"{nt.get('gradient_boosting', 0)} no gradient boosting, todas registradas no MLflow (experimento etapa5-optuna)."),
           tabela(["Modelo", "Melhores hiperparâmetros", "Padrão (40 a 48)", "Otimizado (40 a 48)", "Diferença acerto 300 (V/E/D)",
                   "Diferença AUC (V/E/D)"], linhas_opt, [2.6 * cm, 5.0 * cm, 1.6 * cm, 1.8 * cm, 2.6 * cm, 2.4 * cm]),
           Spacer(1, 4),
           P(d["frase_opt"])]

    st += [PageBreak(), P("6. O que mudou de uma semana para a outra", "h1"),
           tabela(["Tema", "Até 03/11", "Em 09/11"], [
               ["Data de instalação da EDL", "PE sem data \"sempre ativo\", regra implícita no código",
                "Data da primeira contagem do entorno, explícita, com flag de imprecisão e 4 cenários de simulação (orientação do professor)"],
               ["Datas de coleta", "Ano errado em parte dos ciclos finais de 2024 e 2025", f"{mil(rel['datas_ano_corrigido'])} datas corrigidas, com teste"],
               ["Alocação atual de EDL (ranking de PEs)", "Quantidade de hoje aplicada a todos os ciclos", "Só EDLs instaladas até o ciclo"],
               ["Clima", "Não incluído (script fora do repositório)", "Baixado, 3 variáveis, experimento medido"],
               ["Vizinhança e histórico curto", "Pendente", "Medido: sinal positivo pequeno, inconclusivo por falta de armadilhas novas antes do ciclo 49"],
               ["Otimização de hiperparâmetros", "Não iniciada", "Optuna com validação aninhada, registrada no MLflow"],
               ["Testes automáticos", "28", f"{d['n_testes']}"],
               ["Etapa 5", "Agregação para PE e raio feitos", "Itens de ajuste concluídos; falta a medição única no teste final"],
           ], [4.0 * cm, 5.0 * cm, 7.0 * cm])]

    st += [P("7. Arquivos novos e alterados", "h1"),
           lista(["<font face='Courier'>etl/consolida.py</font>: correção do ano, data de instalação com indicação de exatidão.",
                  "<font face='Courier'>etl/bootstrap.py</font>: datação dos PEs por cenário, flag de imprecisão, saída edl_instalacao.csv.",
                  "<font face='Courier'>etl/clima.py</font> (novo): chuva e temperatura por DS.",
                  "<font face='Courier'>modelagem/cenarios_edl.py</font> (novo): simulação das datas de instalação.",
                  "<font face='Courier'>modelagem/clima_exp.py</font>, <font face='Courier'>historico_curto.py</font>, "
                  "<font face='Courier'>otimizacao.py</font> (novos): experimentos da etapa 5.",
                  "<font face='Courier'>modelagem/pe.py</font>, <font face='Courier'>vizinhanca.py</font>: adaptados à nova datação.",
                  "<font face='Courier'>tests/</font>: testes de imputação, flag, cenário sem data, correção do ano e clima sem vazamento."])]

    st += [P("8. Situação dos requisitos de ML da disciplina", "h1"),
           tabela(["Requisito", "Situação"], [
               ["Bootstrap dataset, coletor simulado, MQTT e persistência", "Base pronta e refeita; coletor e MQTT na etapa 6"],
               ["Pipeline com Airflow e notebook de EDA", "Preparação em scripts; Airflow e notebook na etapa 6"],
               ["Baseline com MLflow", "Atendido"],
               ["Três ou mais modelos com visualizações", "Atendido"],
               ["Otimização de hiperparâmetros", "Atendido nesta semana (Optuna, validação aninhada)"],
               ["Validação cruzada e sobreajuste", "Atendido (blocos temporais, AUC treino × teste)"],
               ["Integração, Docker Compose, dashboard", "Etapa 6 (ver panorama de ferramentas em anexo)"],
           ], [8.0 * cm, 8.0 * cm])]

    st += [P("9. Próximos passos e perguntas", "h1"),
           lista(["Validar com o professor o panorama de ferramentas da etapa 6 (documento .docx enviado junto).",
                  "Rodar a medição única no teste final (ciclos 50 a 57) com o modelo e os hiperparâmetros escolhidos.",
                  "Começar a etapa 6 pelo Docker Compose, pelo coletor com MQTT e pela DAG do Airflow.",
                  "Pendências com a GEVACZ: datas reais de instalação das EDLs, coordenadas do DS II, lacuna do DS IV e "
                  "capacidade de campo por quinzena."]),
           P("<b>Perguntas:</b> a simulação por cenários atende ao que foi pedido sobre as datas das EDLs? Podemos "
             "fechar a etapa 5 com a medição final logo depois desta validação?")]
    return st


def frase_opt(d):
    oc = d["opt_comp"]
    ext = oc[(oc.janelas_usadas == "externas") & (oc.metrica == "acerto_300")].set_index("alvo")
    melhor = ext["dif_media"].idxmax()
    m = melhor.split("|")[0]
    r = ext.loc[melhor]
    b = d["opt_best"]
    gb = b["gradient_boosting"]
    return (f"<b>Leitura.</b> O maior ganho nas janelas que o Optuna não viu foi da {NOME[m].lower()}: "
            f"{br(r.dif_media * 100, 2, sinal=True)} ponto no acerto nas 300, com {int(r.vitorias)} vitórias em "
            f"{int(r.janelas)} janelas, com o C escolhido ({br(b['logistica']['params']['C'], 4)}) no limite inferior do "
            "espaço de busca, ou seja, regularização forte. A floresta não mudou. O gradient boosting mostra por que a "
            f"validação aninhada é necessária: nas janelas usadas para escolher ele subiu de "
            f"{br(gb['padrao_acerto_300_internas_recalc'])} para {br(gb['otimizado_acerto_300_internas_recalc'])}, e nas "
            f"janelas novas caiu de {br(gb['padrao_acerto_300_externas'])} para {br(gb['otimizado_acerto_300_externas'])}. "
            "Medido nas mesmas janelas, o ajuste teria parecido um ganho de mais de 2 pontos. Comparado com o desvio entre "
            "janelas (cerca de 4 pontos), nenhum ajuste muda a conclusão das etapas 3 e 4. Proposta: levar à medição final "
            "a logística com C ajustado (o ganho é pequeno, mas regular) e os outros dois com o padrão; a escolha do modelo "
            "de produção continua aberta entre os três empatados.")


def numeros(d):
    jan, pe = d["jan"], d["pe"].groupby("modelo")[["acerto_pe_20"]].mean()
    g = jan.groupby("modelo")["acerto_300"].mean()
    rel, ficha = d["rel"], d["ficha"]
    cc = d["clima_comp"]
    dcl = cc[cc.metrica == "acerto_300"]["dif_media"]
    oc = d["opt_comp"]
    opt_log = oc[(oc.janelas_usadas == "externas") & (oc.metrica == "acerto_300") & (oc.alvo == "logistica|otimizado")]["dif_media"].iloc[0]
    return {"data": date.today().strftime("%d/%m/%Y"),
            "base": {"leituras": mil(rel["leituras_validas"]), "ovitrampas": mil(rel["ovitrampas_com_leitura"]),
                     "ciclos": rel["ciclos_t"], "latencia": int(rel["latencia_dias_2026"]["coleta_digitacao_mediana"]),
                     "n_features": ficha["n_features"]},
            "modelos": {m: br(g[m]) for m in g.index},
            "pe": {"floresta20": br(pe.loc["floresta", "acerto_pe_20"]), "persist20": br(pe.loc["persistencia", "acerto_pe_20"])},
            "clima": {"frase": f"mudou o acerto nas 300 em {br(dcl.abs().max() * 100, 2)} ponto ou menos, dentro do ruído"},
            "optuna": {"frase": f"deu à logística {br(opt_log * 100, 1, sinal=True)} ponto nas janelas que não viu e "
                                "nada aos outros dois modelos",
                       "status": "feito nesta semana: validação aninhada (escolhe em 26 a 38, confere em 40 a 48), tentativas "
                                 "registradas no MLflow; ganho dentro da variação entre janelas."}}


if __name__ == "__main__":
    d = ler()
    d["frase_opt"] = frase_opt(d)
    d["abl_op_flor"], d["abl_op_flor_vde"] = comp_linha(d["abl_iso"], "floresta|sem_operacao")
    d["n_testes"] = int(sys.argv[1]) if len(sys.argv) > 1 else "ver pytest"
    NUMEROS.write_text(json.dumps(numeros(d), ensure_ascii=False, indent=2))
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="Relatório da semana · Grupo 4", author="Grupo 4")
    doc.build(montar(d), onFirstPage=rodape, onLaterPages=rodape)
    print(SAIDA, NUMEROS)
