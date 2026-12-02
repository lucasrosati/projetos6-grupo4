"""Gera relatorios/relatorio_final_grupo4.pdf: o relatório escrito da entrega final.

Números lidos de resultados/ (inclusive a conferência do Compose de 01/12), de data/processed/ (relatorio_etl.json e bootstrap_ficha.json) e das saídas salvas em
notebooks/eda_preparacao.ipynb; os gráficos da EDA saem do próprio notebook. A tabela de testes é conferida contra
o pytest --collect-only: teste novo sem descrição aqui faz o script falhar. Não roda o teste final.
Uso: uv run python relatorios/relatorio_final.py
"""
import base64
import io
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import CondPageBreak, Image, KeepTogether, PageBreak, SimpleDocTemplate

sys.path.insert(0, str(Path(__file__).resolve().parent))
from explicacao_professor import (NOME, S, TINTA, P, br, dados, figura, lista, mil, rodape,  # noqa: E402
                                  tabela, tabela_ablacao, tabela_modelos)
from relatorio_semana_2411 import conferencias  # noqa: E402
from relatorio_sprint import codigo, diagrama  # noqa: E402

S["h1"].keepWithNext = True
S["h2"] = ParagraphStyle("h2", parent=S["p"], fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=TINTA,
                         spaceBefore=8, spaceAfter=4, keepWithNext=True)
RES, FIG, GRAF = Path("resultados"), Path("relatorios/figuras"), Path("resultados/graficos")
SAIDA = Path("relatorios/relatorio_final_grupo4.pdf")
NB = json.loads(Path("notebooks/eda_preparacao.ipynb").read_text())


def saida(i):
    """Texto das saídas salvas da célula i do notebook."""
    partes = []
    for o in NB["cells"][i].get("outputs", []):
        partes.append("".join(o.get("text", "")))
        d = o.get("data", {})
        if "text/plain" in d and "image/png" not in d:
            partes.append("".join(d["text/plain"]))
    return "\n".join(partes)


def achar(i, padrao):
    m = re.search(padrao, saida(i))
    assert m, f"célula {i}: não achei {padrao!r} (o notebook mudou?)"
    return m.groups() if len(m.groups()) > 1 else m.group(1)


def grafico(i, largura_cm):
    """Gráfico salvo na célula i do notebook, lido direto do .ipynb."""
    png = next(o["data"]["image/png"] for o in NB["cells"][i]["outputs"] if "image/png" in o.get("data", {}))
    img = Image(io.BytesIO(base64.b64decode(png)))
    esc = largura_cm * cm / img.imageWidth
    img.drawWidth, img.drawHeight = img.imageWidth * esc, img.imageHeight * esc
    return img


def fig(img, legenda):
    return KeepTogether([img, P(legenda, "nota")])


# O que cada teste garante. As chaves têm de bater com o pytest --collect-only (conferido em testes()).
TESTES = {
    "test_etl.py": ("ETL e bootstrap", {
        "test_canon_id": "IDs da planilha viram o ID do cadastro de 2026 (prefixos que mudaram, barra, espaço, "
                         "dígito trocado) e linhas que não são armadilha viram vazio",
        "test_parse_coord": "coordenadas em formatos diferentes (vírgula, sem ponto decimal, grau, minuto e segundo) "
                            "viram o mesmo número",
        "test_parse_coord_invalido": "texto sem coordenada (S/I) vira ausente, nunca zero",
        "test_parse_pair_celula_unica_e_troca": "latitude e longitude na mesma célula ou trocadas de coluna",
        "test_parse_instalacao": "data de instalação da EDL em texto livre; só o mês fica marcado como imprecisa",
        "test_corrigir_ano_so_fora_da_virada": "o ano digitado errado é corrigido, mas a coleta legítima na virada "
                                               "do ano não",
        "test_rotulo_mira_t_mais_2_e_sem_vazamento": "o alvo é a posição em t+2 e mudar o futuro não altera nenhuma "
                                                     "variável do passado (sem vazamento)",
        "test_instalacao_primeira_contagem_e_flag": "a EDL sem data entra na primeira contagem a até 500 m, com a "
                                                    "marca de imprecisa, e o cenário alternativo a deixa inativa",
        "test_inferencia_mantem_ultimos_ciclos_sem_rotulo": "a base de inferência mantém os ciclos ainda sem rótulo, "
                                                            "com as mesmas variáveis da base de treino",
    }),
    "test_avaliacao.py": ("Protocolo de avaliação", {
        "test_acerto_topo": "a conta do acerto nas n primeiras, inclusive com empate",
        "test_janela_respeita_lacuna_do_rotulo": "o treino de cada janela termina dois ciclos antes do teste",
        "test_janelas_de_selecao_param_no_ciclo_48": "são 13 janelas de seleção, de 24 a 48",
        "test_janela_no_teste_final_e_recusada": "pedir uma janela dentro do teste final dá erro",
        "test_sem_teste_final_remove_a_particao_e_barra_sobreposicao": "os experimentos não enxergam a partição de "
                                                                        "teste, e uma partição sobreposta dá erro",
    }),
    "test_etapa5.py": ("Experimentos da etapa 5", {
        "test_ablacao_remove_blocos_de_forma_cumulativa": "a ablação cumulativa tira os blocos na ordem combinada",
        "test_ablacao_isolada_tira_um_bloco_por_vez": "a ablação isolada tira um bloco de cada vez",
        "test_pe_agrega_escore_e_fracao_real_das_armadilhas_no_raio": "o escore do PE é a média das armadilhas a até "
                                                                       "500 m, e PE sem armadilha fica sem escore",
        "test_pe_acerto_nas_primeiras_usa_corte_relativo": "PE crítico é o quarto pior do ciclo, e o escore perfeito "
                                                           "dá AUC 1",
        "test_clima_acumula_so_ate_a_coleta": "a chuva acumulada para até a data da coleta (chuva posterior não entra)",
    }),
    "test_teste_final.py": ("Teste final", {
        "test_teste_final_separa_com_lacuna": "o treino do teste final para no ciclo 48, o teste começa no 50, e "
                                              "partição sem lacuna dá erro",
    }),
    "test_pipeline.py": ("Etapa 6: pipeline", {
        "test_assinante_recusa_leitura_malformada": "o assinante MQTT descarta campo extra e recusa mensagem sem "
                                                    "contagem ou com tipo errado",
        "test_ranking_pe_media_das_armadilhas_no_raio": "o ranking de PEs da produção usa a mesma regra do raio de "
                                                        "500 m dos experimentos",
        "test_mapa_por_bairro_nao_expoe_armadilha": "o mapa do painel mostra o centro do bairro, não a armadilha, e "
                                                    "bairro com menos de 5 armadilhas fica fora do mapa",
    }),
}


def testes():
    out = subprocess.run(["uv", "run", "pytest", "tests", "--collect-only", "-q"], capture_output=True, text=True,
                         check=True).stdout
    ids = [ln for ln in out.splitlines() if "::" in ln]
    casos = Counter((Path(i.split("::")[0]).name, i.split("::")[1].split("[")[0]) for i in ids)
    esperado = {(a, t) for a, (_, ts) in TESTES.items() for t in ts}
    assert set(casos) == esperado, f"testes sem descrição ou sumidos: {set(casos) ^ esperado}"
    return casos


def montar():
    jan, comp, rel, ficha, abl = dados()
    tf = json.loads((RES / "teste_final.json").read_text())
    tm, pe_tf = tf["modelos"], tf["pe"]
    arv = json.loads((RES / "arvore_explicativa.json").read_text())
    demo = json.loads((RES / "pipeline_demo.json").read_text())
    c01 = json.loads((RES / "conferencia_compose_2026-12-01.json").read_text())
    assert c01["monitoramento_igual_16_11"] and c01["api"]["ranking_sem_coordenada"]
    ind = json.loads((RES / "indices_resumo.json").read_text())
    ind_jan = pd.read_csv(RES / "indices_janelas.csv")
    regra = pd.read_csv(RES / "regra_simples_janelas.csv")
    clima = pd.read_csv(RES / "clima_comparacoes.csv").set_index(["base", "metrica"])
    otim = json.loads((RES / "otimizacao_melhores.json").read_text())
    casos = testes()
    total = sum(casos.values())
    por_arq = {a: sum(n for (aa, _), n in casos.items() if aa == a) for a in TESTES}
    hc = pd.read_csv(RES / "historico_curto.csv").query("estrato == 'curto' and modelo == 'floresta'")
    hc = hc[hc["corte"] == hc["corte"].max()].iloc[0]
    n_conf, n_dif = conferencias()
    assert n_dif == 0
    sel = jan.groupby("modelo")["acerto_300"].mean()
    vs_pers = comp[(comp.base == "persistencia") & (comp.metrica == "acerto_300")].set_index("alvo")
    m4 = regra[regra.modelo == "media4"]["acerto_300"].mean()
    nj = jan["k"].nunique()
    fl, pr = tm["floresta"], tm["persistencia"]
    part = ficha["particoes"]
    st = []

    # ---------------------------------------------------------------- capa e resumo
    st += [P("Priorização de ovitrampas no Recife", "titulo"),
           P("Relatório final · Grupo 4 · Projetos 6 · CESAR School · dezembro de 2026", "sub"),
           P("Equipe: Gustavo Carneiro, Ícaro Sampaio, Kaique Alves, Letícia Lopes, Lucas Rosati, Maria Fernanda "
             "Ordonho e Vinícius Beltrão", "sub"),
           P("Resumo", "h1"),
           P(f"A vigilância ambiental do Recife (GEVACZ) mantém cerca de {mil(rel['ovitrampas_cadastro_2026'])} "
             "ovitrampas, armadilhas que contam os ovos de <i>Aedes aegypti</i> a cada ciclo de 15 dias. A equipe de "
             "campo não consegue agir em todas ao mesmo tempo. Este projeto responde a uma pergunta operacional: "
             "<b>quais armadilhas visitar primeiro</b>. O modelo ordena as armadilhas pela chance de estarem entre as "
             "25% piores da cidade dois ciclos depois, o tempo que a contagem leva para ficar disponível."),
           P(f"Com {mil(rel['registros_painel'])} coletas de 2024 a 2026, comparamos quatro modelos e uma referência "
             f"simples em {nj} janelas temporais e medimos o escolhido uma única vez num teste final de oito ciclos. "
             f"A floresta aleatória acertou {br(fl['acerto_300'])} nas 300 primeiras da lista, contra "
             f"{br(pr['acerto_300'])} de repetir a posição atual da armadilha (persistência) e cerca de 0,24 ao acaso. "
             "A solução roda num único Docker Compose: um coletor simulado publica as leituras por MQTT, o Airflow "
             "gera o ranking a cada ciclo fechado, o MLflow guarda o modelo em produção e um painel mostra a lista, o "
             f"mapa por bairro e o acerto de cada ranking. O código tem {total} testes automáticos que rodam no "
             "GitHub Actions em todo pull request."),
           P("O relatório segue o caminho do dado: a análise exploratória e a preparação (seção 2), a formulação e o "
             "protocolo de validação (3), os modelos (4), a comparação com os índices entomológicos IPO, IDO e IMO "
             "(5), o teste final (6), a arquitetura (7), o pipeline de testes (8), os requisitos da disciplina (9) e "
             "os limites e próximos passos (10).")]

    # ---------------------------------------------------------------- 1. introdução
    st += [P("1. O problema", "h1"),
           P("A ovitrampa é um recipiente com água e uma palheta onde a fêmea do mosquito põe ovos. A cada ciclo a "
             "palheta é recolhida, os ovos são contados na lupa e o número é digitado numa planilha por distrito "
             "sanitário (DS I a VIII). A GEVACZ usa essas contagens para calcular índices por bairro e para decidir "
             "onde intensificar o controle: visita casa a casa, mutirão, instalação de estações disseminadoras de "
             "larvicida (EDLs) em pontos estratégicos."),
           P("A pergunta inicial do grupo era prever quais armadilhas passariam de 100 ovos, o gatilho sanitário usado "
             "no programa. A análise exploratória (seção 2) mostrou que isso não separa nada: na maioria dos ciclos "
             "mais da metade das leituras passa de 100. A pergunta virou uma pergunta de <b>ordem</b>: dado que o "
             "campo só atende uma parte das armadilhas, quais estão mais à frente na fila de risco. Por isso a métrica "
             "principal é o acerto nas 300 primeiras da lista, e não a acurácia."),
           P("Três decisões de desenho atravessam o projeto:"),
           lista(["<b>O estado é relativo ao ciclo.</b> A armadilha é descrita pelo percentil da contagem dentro do "
                  "ciclo, e o alvo é ficar acima do percentil 75 da cidade. O efeito do clima, comum à cidade inteira, "
                  "sai do alvo.",
                  "<b>A previsão mira o ciclo t+2.</b> Quando a contagem do ciclo t fica pronta, o ciclo t+1 já está em "
                  "campo.",
                  "<b>A validação respeita o tempo.</b> O modelo só treina com o passado, com uma lacuna de dois ciclos "
                  "antes de cada teste, e o teste final foi medido uma única vez, com a regra de escolha fixada antes."])]

    # ---------------------------------------------------------------- 2. EDA
    sem0, sem1 = achar(4, r"de (\S+)% a (\S+)% das coletas")
    zero, p90, maxi = achar(6, r"zero ovos: (\S+)% · p90: (\S+) ovos · máximo: (\S+) ovos")
    a100_0, a100_1 = achar(7, r"acima de 100 ovos: de (\S+)% a (\S+)%")
    med0, med1 = achar(7, r"mediana por ciclo: de (\d+) a (\d+) ovos")
    menos_metade = achar(7, r"menos da metade acima de 100: (\d+) de")
    eta = achar(7, r"explica (\S+)% da variância")
    sp = dict(re.findall(r"k=(\d): (\S+?)(?: ·|$)", saida(9).strip()))
    ate15, ate30 = achar(12, r"em até 15 dias: (\S+)% · em até 30 dias: (\S+)%")
    nn_med, nn_p90 = achar(17, r"mediana de (\d+) m, p90 de (\d+) m")
    conectado = achar(17, r"maior grupo conectado a 500 m: (\S+)%")
    sp_viz = achar(18, r"vizinhos em t: (\S+)")
    edl_med, edl_max = achar(21, r"EDLs por PE ativo: mediana (\d+), máximo (\d+)")
    us = achar(21, r"UNIDADE DE SAÚDE\s+(\d+)")
    auc_m4 = achar(27, r"pct_media4 \(historico_proprio\), AUC (\S+)")
    pares = re.findall(r"(\w+) × (\w+): (-?\S+)", saida(29))
    sem_nulo = achar(29, r"variáveis sem nenhum ausente: (\d+) de")
    assert len(sp) == 6 and len(pares) == 4

    st += [PageBreak(), P("2. Análise exploratória e preparação dos dados", "h1"),
           P("A análise está no notebook <font face='Courier'>notebooks/eda_preparacao.ipynb</font>. Ele lê a base "
             f"já consolidada pelo ETL e confere cada contagem contra o registro do ETL e a ficha do bootstrap: as "
             f"{n_conf} conferências batem, nenhuma diverge. O fio do notebook é trocar cada suposição inicial por uma medida. "
             "Os gráficos abaixo são os do notebook."),
           P("2.1 A base", "h2"),
           P(f"Cada linha do painel é uma coleta de uma armadilha num ciclo: {mil(rel['registros_painel'])} coletas "
             f"em {rel['ciclos_t']} ciclos (24 em 2024, 24 em 2025 e 12 em 2026 até a data dos dados), numeradas de "
             f"0 a {rel['ciclos_t'] - 1} pelo índice t. Delas, {mil(rel['leituras_validas'])} têm contagem e "
             f"{mil(rel['falhas_coleta'])} não têm: a palheta não foi recolhida, a armadilha estava fechada ou "
             "extraviada, ou o morador recusou."),
           fig(grafico(4, 15.5), f"Figura 1. Coletas por ciclo, com e sem leitura. As linhas tracejadas marcam a virada "
                                 f"de ano. A parcela sem leitura fica entre {sem0}% e {sem1}% por ciclo; o salto em "
                                 "2026 é a entrada de bairros novos na rede."),
           P("O total de coletas é estável ao longo dos dois anos, o que permite comparar ciclos. A coleta sem leitura "
             "é tratada como <b>ausente</b>, e não como zero ovos: zero é uma medida (a armadilha estava lá e não teve "
             "postura), extravio não é. Tratar as duas coisas como iguais faria uma armadilha recusada parecer limpa."),
           P("2.2 A contagem de ovos e o limiar de 100", "h2"),
           P(f"A mediana é de {br(rel['mediana_ovos'], 0)} ovos por leitura; o p90 é {p90} e o máximo, {maxi}. Só "
             f"{zero}% das leituras têm zero ovos. A distribuição é assimétrica e fica legível em escala logarítmica "
             f"(Figura 2). A linha de 100 ovos corta a distribuição perto do meio: {br(rel['pct_leituras_acima_100'], 1)}% "
             "das leituras ficam acima dela."),
           fig(grafico(6, 13.5), "Figura 2. Distribuição da contagem de ovos por leitura, em escala logarítmica, com o "
                                 "limiar de 100 ovos."),
           P(f"A Figura 3 mostra o mesmo limiar ciclo a ciclo. A parcela acima de 100 varia de {a100_0}% a {a100_1}%, "
             f"e só {menos_metade} dos 60 ciclos ficam abaixo da metade. A mediana do ciclo vai de {med0} a {med1} "
             "ovos. Duas conclusões saem daqui. Primeiro, o "
             "limiar de 100 marca metade da cidade ou mais, então não ajuda a escolher onde agir primeiro; ele segue "
             "útil como gatilho sanitário. Segundo, o nível geral muda de um ciclo para outro, então 150 ovos num "
             "ciclo de mediana 100 não é o mesmo que 150 ovos num ciclo de mediana 230. Por isso o estado de cada "
             "armadilha passou a ser o <b>percentil dentro do ciclo</b>."),
           fig(grafico(7, 16), "Figura 3. Mediana de ovos por ciclo (esquerda) e parcela das leituras acima de 100 "
                               "ovos (direita)."),
           P(f"Quanto da variação é do ciclo? O ciclo sozinho explica {eta}% da variância de log(1 + ovos). O resto é "
             "diferença entre armadilhas dentro do mesmo ciclo, que é justamente a variação que um ranking usa. "
             "Variáveis de clima, que são iguais para a cidade inteira num ciclo, têm pouco a acrescentar a um alvo "
             "relativo ao ciclo; a seção 4 confirma isso."),
           P("2.3 Persistência: o passado da armadilha prevê o futuro dela?", "h2"),
           P("Se a posição relativa de uma armadilha mudasse ao acaso de um ciclo para outro, não haveria o que "
             "aprender. A Figura 4 mede a correlação de Spearman entre o percentil em t e o percentil em t+k, usando "
             "só ciclos anteriores ao teste final."),
           fig(grafico(9, 10), "Figura 4. Correlação de Spearman entre o percentil da armadilha em t e em t+k."),
           P(f"A posição se mantém em parte: a correlação é {sp['1']} para k=1, {sp['2']} para k=2 e cai devagar até "
             f"{sp['6']} para k=6. É um sinal moderado e estável. Isso justifica as variáveis de histórico próprio "
             "(percentil atual, defasagens, média e máximo dos últimos quatro ciclos) e define a referência que todo "
             "modelo precisa vencer: a <b>persistência</b>, que ordena as armadilhas pelo percentil atual."),
           P("2.4 Latência: por que o alvo é t+2", "h2"),
           P(f"A planilha de 2026 traz, para {mil(rel['latencia_dias_2026']['n'])} palhetas, a data da coleta, da "
             f"leitura na lupa e da digitação. A mediana da coleta à digitação é de "
             f"{br(rel['latencia_dias_2026']['coleta_digitacao_mediana'], 0)} dias e o p90, de "
             f"{br(rel['latencia_dias_2026']['coleta_digitacao_p90'], 0)} dias. Só {ate15}% das palhetas são digitadas "
             f"em até 15 dias, a duração de um ciclo; {ate30}% em até 30 dias."),
           fig(grafico(12, 13.5), "Figura 5. Dias entre a coleta e a digitação (2026), com as marcas de um e dois "
                                  "ciclos."),
           P("Quando a contagem do ciclo t chega ao sistema, o ciclo t+1 já está em campo. Uma previsão para t+1 "
             "chegaria tarde. O alvo do modelo é, portanto, a situação da armadilha em t+2. O grupo depois de 35 dias na "
             "Figura 5 são lotes digitados com atraso; para eles, nem dois ciclos bastam, mas são uma parcela pequena."),
           P("2.5 O que o ETL corrigiu", "h2"),
           P("Antes de modelar, o ETL corrigiu os problemas abaixo. Cada correção tem contagem própria:"),
           tabela(["Problema", "Correção", "Contagem"], [
               ["Prefixos de bairro mudaram em 2026 (por exemplo IR virou IRE)", "IDs reconciliados com o cadastro de "
                "2026; a mesma armadilha não conta duas vezes", f"{mil(rel['ovitrampas_com_leitura'])} armadilhas com "
                "leitura, nenhum ID fora do cadastro"],
               ["Ano digitado errado nas coletas do fim do ano", "Ano corrigido quando a data cai fora do ciclo; a "
                "virada de ano legítima fica", f"{mil(rel['datas_ano_corrigido'])} datas corrigidas; "
                f"{rel['datas_suspeitas']} suspeitas mantidas com marca"],
               ["Coleta sem leitura (armadilha fechada, extraviada, recusa)", "Fica ausente, nunca zero", f"{mil(rel['falhas_coleta'])} coletas"],
               ["Coordenada em formato errado (o DS II veio em grau sem ponto decimal)", "Ponto fora de qualquer "
                "bairro oficial, com folga de 300 m, fica sem posição", f"{mil(rel['coord_ok'])} coordenadas válidas; "
                f"{rel['coord_invalida_por_ds']['II']} inválidas no DS II"],
               ["Linhas duplicadas", "Descartadas", f"{rel['linhas_duplicadas_descartadas']} linhas"],
           ], [5.6 * cm, 6.2 * cm, 5.2 * cm]),
           P(f"As funções que fazem essas correções são as mais testadas do projeto (seção 8): "
             f"{por_arq['test_etl.py']} dos {total} testes automáticos são do ETL.", "nota"),
           P("2.6 A grade espacial e a vizinhança", "h2"),
           P(f"A hipótese de vizinhança trata as armadilhas como células de uma grade: o risco de uma armadilha pode "
             f"depender das vizinhas. O raio de {ficha['grade']['raio_m']} m vem do voo do <i>Aedes</i>, de 400 a 500 m. "
             f"A armadilha mais próxima fica, na mediana, a {nn_med} m (p90 de {nn_p90} m), e cada armadilha tem em "
             f"média {br(ficha['grade']['vizinhos_media'], 1)} vizinhas a até 500 m. Só "
             f"{br(ficha['grade']['isoladas_pct'], 2)}% não têm nenhuma, e {conectado}% das armadilhas formam um único "
             "grupo conectado. A rede é densa o bastante para a vizinhança ser calculada em quase toda a cidade."),
           fig(grafico(17, 15.5), "Figura 6. Distância até a armadilha mais próxima (esquerda) e número de vizinhas a "
                                  "até 500 m (direita)."),
           P(f"Ter vizinhas não garante que elas informem. A correlação de Spearman entre o percentil da armadilha e a "
             f"média do percentil das vizinhas no mesmo ciclo é {sp_viz}, fraca. Se o bloco de vizinhança acrescenta "
             "algo ao histórico próprio é a pergunta da ablação (seção 4)."),
           P("2.7 EDLs e pontos estratégicos", "h2"),
           P(f"As EDLs são instaladas em pontos estratégicos (PEs): borracharias, ferros-velhos, unidades de saúde. A "
             f"planilha tem {rel['pe_edl']} PEs, {rel['pe_ativos']} ativos, com {mil(rel['edl_total_ativas'])} EDLs "
             f"(mediana de {edl_med} por PE, máximo de {edl_max}); o tipo mais comum é unidade de saúde ({us}). Só "
             f"{rel['pe_coord_ok']} têm coordenada válida, e a data de instalação falta para "
             f"{ficha['edl']['pe_data_imprecisa']} dos {ficha['edl']['pe_ativos_com_coord']} usados no modelo. Por "
             "orientação do professor, o PE sem data é considerado instalado na primeira contagem de alguma armadilha "
             "a até 500 m dele, com a marca de data imprecisa."),
           fig(grafico(22, 15.5), "Figura 7. PEs com EDL ativa no modelo ao longo dos ciclos (esquerda) e distância de "
                                  "cada linha do treino até a EDL ativa mais próxima (direita)."),
           P(f"O degrau perto do ciclo 47 mostra mais PEs com EDL ativa a partir do fim de 2025. A imputação pesa: "
             f"{br(ficha['edl']['linhas_com_edl_imprecisa_pct'], 1)}% das linhas do bootstrap têm a EDL mais próxima "
             "com data imprecisa. Por isso o efeito das EDLs foi testado em cenários alternativos de data, e a "
             "comparação da alocação atual com o modelo (seção 6) é só indicativa."),
           P("2.8 O alvo e as partições no tempo", "h2"),
           P(f"O alvo vale 1 quando a contagem da armadilha em t+2 fica acima do percentil 75 do ciclo, calculado "
             f"sobre a cidade inteira. O bootstrap tem {mil(ficha['linhas'])} linhas de {mil(ficha['ovitrampas'])} "
             f"armadilhas, {ficha['n_features']} variáveis e {br(ficha['taxa_positivos'] * 100, 1)}% de positivos. "
             f"A partição é temporal: treino nos ciclos {part['treino']['t_min']} a {part['treino']['t_max']} "
             f"({mil(part['treino']['linhas'])} linhas), validação de {part['validacao']['t_min']} a "
             f"{part['validacao']['t_max']}, teste de {part['teste']['t_min']} a {part['teste']['t_max']} "
             f"({mil(part['teste']['linhas'])} linhas), com lacunas de dois ciclos entre elas. A validação fixa serve às "
             "matrizes de confusão e à curva ROC; a escolha do modelo usa as 13 janelas da seção 3, que vão até o "
             "ciclo 48 e nunca tocam o teste."),
           fig(grafico(25, 16), "Figura 8. Linhas por ciclo em cada partição (esquerda) e taxa de positivos por ciclo, "
                                "sem a partição de teste (direita)."),
           P("A taxa de positivos fica perto de 25% em todos os ciclos, por construção: o alvo é relativo ao ciclo. "
             "Isso tem duas consequências. O modelo não precisa prever a sazonalidade, que é comum à cidade inteira, "
             "e a métrica de acerto tem a mesma referência ao acaso em todo ciclo, perto de 0,24. A lacuna de dois "
             "ciclos existe porque o rótulo de t é medido em t+2: sem ela, o rótulo de uma linha de treino seria "
             "medido dentro do período de validação. Sortear linhas, como no k-fold comum, vazaria o futuro."),
           P("2.9 Onde está o sinal", "h2"),
           P("A Figura 9 mostra a AUC de cada variável sozinha no treino: a chance de uma linha positiva ter valor "
             "maior que uma negativa (0,5 é acaso). Não é o modelo, só uma primeira leitura de onde está o sinal."),
           fig(grafico(27, 12), "Figura 9. AUC de cada uma das 18 variáveis sozinha, no treino."),
           P(f"O bloco de histórico próprio domina: a média do percentil nos últimos quatro ciclos "
             f"(<font face='Courier'>pct_media4</font>) chega a AUC {auc_m4} sozinha, seguida do máximo nos quatro "
             "ciclos e do percentil atual. As variáveis de vizinhança ficam entre 0,52 e 0,57. EDL, espaço, operação e "
             "época do ano ficam perto de 0,5. Esse ordenamento antecipa o resultado da seção 4: uma média móvel do "
             "percentil carrega quase todo o sinal que os modelos encontram."),
           P("2.10 Ausentes e redundância", "h2"),
           P(f"Os ausentes vêm de coletas sem leitura nos ciclos anteriores (defasagens, até "
             f"{br(ficha['nulos_pct']['pct_lag2'], 1)}%) e de armadilhas sem vizinha lida "
             f"({br(ficha['nulos_pct']['viz_pct_media'], 1)}%); {sem_nulo} das 18 variáveis não têm nenhum. Os modelos "
             "imputam a mediana do treino, exceto o gradient boosting, que trata ausente nativamente. A Figura 10 "
             "mostra os blocos redundantes."),
           fig(grafico(29, 12), "Figura 10. Correlação de Spearman entre as 18 variáveis, no treino."),
           P("Quatro pares passam de 0,8 em módulo: " + "; ".join(f"{a} e {b} ({c})" for a, b, c in pares) + ". São "
             "pares esperados (o percentil é uma transformação da contagem; a média e o máximo de quatro ciclos "
             "andam juntos; mais EDLs perto significa menor distância até a mais próxima). A redundância não atrapalha "
             "a floresta, mas pesa na leitura dos coeficientes da logística, e foi um dos motivos para medir o valor "
             "de cada bloco por ablação, e não pelo coeficiente."),
           P("2.11 Resumo da análise", "h2"),
           tabela(["Suposição inicial", "Medida", "Escolha"], [
               ["O limiar de 100 ovos marca alerta", f"de {a100_0}% a {a100_1}% das leituras passam de 100",
                "estado = percentil no ciclo; alvo = acima do p75"],
               ["A posição da armadilha muda ao acaso", f"Spearman de {sp['1']} (k=1) a {sp['6']} (k=6)",
                "histórico próprio; persistência como referência"],
               ["O dado do ciclo chega logo", f"mediana de {br(rel['latencia_dias_2026']['coleta_digitacao_mediana'], 0)} "
                f"dias até a digitação, p90 de {br(rel['latencia_dias_2026']['coleta_digitacao_p90'], 0)}",
                "previsão para t+2"],
               ["Coleta sem leitura vale zero", f"{mil(rel['falhas_coleta'])} coletas sem leitura", "ausente, nunca zero"],
               ["A vizinhança de 500 m tem armadilhas", f"{br(ficha['grade']['vizinhos_media'], 1)} vizinhas em média",
                "bloco de vizinhança, testado na ablação"],
               ["A data de instalação da EDL é conhecida", f"{ficha['edl']['pe_data_imprecisa']} de "
                f"{ficha['edl']['pe_ativos_com_coord']} PEs com data imprecisa", "data imputada com marca e cenários"],
               ["Sortear linhas para validar", "o rótulo de t é medido em t+2", "partições no tempo com lacuna"],
           ], [5.0 * cm, 5.9 * cm, 6.1 * cm])]

    # ---------------------------------------------------------------- 3. formulação e protocolo
    feats = ficha["features"]
    st += [PageBreak(), P("3. Formulação, métrica e protocolo de validação", "h1"),
           P("3.1 Variáveis", "h2"),
           P(f"Cada linha é uma armadilha num ciclo t, descrita por {ficha['n_features']} variáveis calculadas só com "
             "informação disponível até t, em seis blocos:"),
           tabela(["Bloco", "Variáveis"], [[{"historico_proprio": "histórico próprio", "vizinhanca": "vizinhança",
                                              "operacao": "operação", "edl": "EDL", "espaco": "espaço"}.get(b, b), ", ".join(v)]
                                            for b, v in feats.items()],
                  [3.6 * cm, 13.4 * cm]),
           P("3.2 Métrica", "h2"),
           P("O modelo devolve um escore de 0 a 1 para cada armadilha. Ordenando pelo escore, a lista vai para o "
             "campo. A métrica principal é o <b>acerto nas 300</b>: das 300 primeiras armadilhas da lista, a fração "
             "que de fato ficou acima do percentil 75 dois ciclos depois (na literatura, <i>precision@k</i>). O "
             f"número 300 é {br(300 / ficha['ovitrampas'] * 100, 0)}% das {mil(ficha['ovitrampas'])} armadilhas do "
             "bootstrap e é uma suposição de capacidade de campo por ciclo; o painel deixa o usuário mudar esse número. Ao acaso, o acerto fica perto de 0,24. A métrica secundária é "
             "a <b>AUC</b>, que mede a ordenação da lista inteira. Acurácia não serve: com 25% de positivos, dizer "
             "que nenhuma armadilha é crítica já acerta 75%."),
           P("3.3 Protocolo", "h2"),
           P(f"A seleção usa {nj} janelas temporais, com o ciclo de teste k indo de {jan['k'].min()} a "
             f"{jan['k'].max()} de dois em dois. Em cada janela, o modelo treina com as linhas até k-2 e é avaliado "
             "no ciclo k. Comparar dois modelos é comparar as 13 diferenças: média, desvio, em quantas janelas um vence "
             "o outro e um teste de sinais. A regra de escolha do modelo de produção foi fixada antes de abrir o teste "
             "final: maior média do acerto nas 300 nas janelas de seleção."),
           P(f"O <b>teste final</b> são os ciclos {tf['ciclos_t'][0]} a {tf['ciclos_t'][-1]}, com rótulo nos ciclos "
             f"{tf['ciclos_t'][0] + 2} a {tf['ciclos_t'][-1] + 2}. Foi medido uma única vez, em 16/11/2026. O script "
             "se recusa a rodar quando o resultado já existe, e as funções de avaliação dão erro se uma janela de "
             "seleção tocar a partição de teste; esta segunda trava e a separação com lacuna do teste final têm "
             "teste automático (seção 8)."),
           codigo('''
ULTIMO_K_SELECAO = 48  # última janela usada para escolher; os ciclos 50-57 são o teste final
JANELAS = list(range(24, ULTIMO_K_SELECAO + 1, 2))

def janela(df, k):
    """Treino com t <= k - LACUNA e teste no ciclo k (só janelas de seleção, k <= ULTIMO_K_SELECAO)."""
    if k > ULTIMO_K_SELECAO:
        raise ValueError(f"janela k={k} entra no teste final congelado (limite {ULTIMO_K_SELECAO})")
    return df[df["t"] <= k - LACUNA], df[df["t"] == k]
'''),
           P("Trecho de <font face='Courier'>modelagem/avaliacao.py</font> (LACUNA = 2).", "nota")]

    # ---------------------------------------------------------------- 4. modelos
    g, _, tab_mod = tabela_modelos(jan, comp)
    dmax = max(-df[df.metrica == "acerto_300"]["dif_media"].min() for df in abl.values())
    cl = clima.loc[("floresta|completo", "acerto_300")]
    st += [P("4. Modelos e resultados na seleção", "h1"),
           P("Quatro modelos rodaram no mesmo pipeline, com as mesmas 18 variáveis e as mesmas janelas: regressão "
             "logística (o baseline pedido pela disciplina), árvore de decisão, floresta aleatória e gradient "
             "boosting. Todos foram registrados no MLflow com parâmetros, métricas, gráficos e o modelo treinado."),
           tab_mod,
           P(f"Média e desvio nas {nj} janelas. A linha destacada é o baseline. \"Treino menos teste\" é a diferença "
             "de AUC entre o treino e a janela de teste, a medida de sobreajuste.", "nota"),
           fig(figura(GRAF / "acerto300_por_janela.png", 15.5), "Figura 11. Acerto nas 300 em cada janela de seleção."),
           P(f"Os três modelos mais fortes vencem a persistência em {int(vs_pers.loc['floresta', 'vitorias'])} das "
             f"{nj} janelas, com ganho médio de cerca de 4 a 5 pontos no acerto nas 300. Entre si, empatam na "
             "prática: a diferença entre a floresta e a logística é menor que a variação de uma janela para outra. "
             f"Pela regra fixada antes, a floresta ({br(sel['floresta'])}) foi para a produção; a logística segue "
             "como baseline. A árvore de decisão perde para a logística em 12 das 13 janelas e foi usada para "
             "explicar, não para prever. A Figura 11 mostra que o ganho sobre a persistência é regular: as curvas "
             "andam juntas, e a da persistência fica abaixo em quase toda janela."),
           P("4.1 Quanto vem de uma regra simples", "h2"),
           P(f"Ordenar as armadilhas pela média do percentil nos últimos quatro ciclos, sem treino nenhum, dá "
             f"{br(m4)} nas 300. Dos {br((sel['floresta'] - sel['persistencia']) * 100, 1)} pontos da floresta sobre a "
             f"persistência, {br((m4 - sel['persistencia']) * 100, 1)} vêm dessa média; o aprendizado de máquina soma "
             f"{br((sel['floresta'] - m4) * 100, 1)}, vencendo a regra em 10 das 13 janelas. É uma informação útil "
             "para a GEVACZ: a maior parte do ganho está numa conta que cabe numa planilha."),
           P("4.2 O que cada bloco de variáveis acrescenta (ablação)", "h2"),
           P("Retiramos os blocos um a um, de forma cumulativa e isolada, e medimos a diferença no acerto nas 300 "
             "contra o modelo completo:"),
           tabela_ablacao(abl),
           P(f"A maior perda com uma retirada é de {br(dmax * 100, 2)} ponto no acerto nas 300. Vizinhança, EDL, "
             "operação e espaço quase não acrescentam ao histórico próprio, como a Figura 9 antecipava. Nas "
             f"armadilhas de histórico curto ({int(hc['linhas'])} linhas no teste), a vizinhança sobe a AUC da "
             f"floresta em {br(hc['dif_auc'], 3)}, mas o intervalo de 95% vai de {br(hc['dif_ic95_inf'], 3)} a "
             f"{br(hc['dif_ic95_sup'], 3)} e inclui zero. Mantivemos os blocos porque não atrapalham.", "p"),
           P("4.3 Outras tentativas", "h2"),
           lista([f"<b>Chuva e temperatura</b> acumuladas até a coleta: diferença média de "
                  f"{br(cl['dif_media'], 4, sinal=True)} no acerto nas 300 da floresta. Esperado: o clima é comum ao "
                  "ciclo e o alvo é relativo ao ciclo.",
                  "<b>Raio da vizinhança</b> de 250 m e de 1.000 m em vez de 500 m: sem diferença.",
                  "<b>Cenários de data das EDLs</b> (primeira contagem, início do programa, PE sem data inativo): sem "
                  "diferença.",
                  f"<b>Otimização de hiperparâmetros</b> com Optuna e validação aninhada (escolhe nas janelas 26 a 38, "
                  f"confere de 40 a 48): na floresta, o acerto nas janelas externas ficou igual "
                  f"({br(otim['floresta']['padrao_acerto_300_externas'])} contra "
                  f"{br(otim['floresta']['otimizado_acerto_300_externas'])}); na logística, o C escolhido não mudou o "
                  "teste final."]),
           P("4.4 Explicabilidade", "h2"),
           P(f"Para explicar a floresta, ajustamos uma árvore de regressão de três níveis ao escore dela. A árvore "
             f"reproduz {br(arv['fidelidade_r2'] * 100, 0)}% da variação do escore, e quase todas as divisões usam a "
             "média do percentil nos últimos quatro ciclos. Em linguagem de campo: a armadilha que vem ficando entre "
             "as piores continua entre as piores.")]

    # ---------------------------------------------------------------- 5. IPO IDO IMO
    conf = ind["confere_gevacz"]
    medias = ind_jan.groupby("modelo")[["acerto_300", "auc"]].mean()
    base_auc = jan.groupby("modelo")["auc"].mean()
    ipo0, ipo1 = ind["ipo_cidade_min_max"]
    ido0, ido1 = ind["ido_cidade_min_max"]
    imo0, imo1 = ind["imo_cidade_min_max"]
    ic = pd.read_csv(RES / "indices_comparacoes.csv").query("metrica == 'acerto_300'").set_index("alvo")
    perde = {i: int(ic.loc[i, "janelas"] - ic.loc[i, "vitorias"] - ic.loc[i, "empates"])
             for i in ("ipo_area", "ido_area", "imo_area")}
    st += [PageBreak(), P("5. A métrica do projeto e os índices entomológicos", "h1"),
           P("A vigilância descreve a infestação com índices por área. Comparamos a métrica do projeto com três deles, "
             "calculados com a nossa base, por área operacional e ciclo, como a GEVACZ faz:"),
           lista(["<b>IPO</b>, índice de positividade de ovitrampa: armadilhas com pelo menos um ovo sobre as "
                  "examinadas, vezes 100.",
                  "<b>IDO</b>, índice de densidade de ovos: ovos sobre as armadilhas positivas.",
                  "<b>IMO</b>, índice médio de ovos: ovos sobre todas as armadilhas examinadas."]),
           P("IPO e IDO estão no material de treinamento da GEVACZ. O IMO vem da literatura de vigilância "
             "entomológica, por exemplo numa dissertação da Faculdade de Saúde Pública da USP, e foi a nossa leitura "
             "do terceiro índice citado na reunião de orientação."),
           P("5.1 Conferência com a planilha da GEVACZ", "h2"),
           P(f"Para saber se o cálculo está igual ao da GEVACZ, comparamos o nosso IDO com a planilha consolidada por "
             f"bairro e ciclo de 2024 e 2025. Ele coincide em {br(conf['2024']['ido_igual'] * 100, 1)}% das "
             f"{mil(conf['2024']['celulas'])} células pareadas de 2024 e em {br(conf['2025']['ido_igual'] * 100, 1)}% "
             f"das {mil(conf['2025']['celulas'])} de 2025. Com o IMO no lugar, a coincidência cai para "
             f"{br(conf['2024']['imo_igual'] * 100, 0)}%. Isso confirma que a planilha usa ovos por armadilha "
             "positiva, sem multiplicar por 100, embora o slide do treinamento mostre \"x 100\". "
             f"{len(conf['2024']['areas_sem_par'])} áreas ficaram fora da comparação porque o nome difere entre as "
             "bases."),
           P("5.2 O que os índices mostram", "h2"),
           P(f"Na cidade, o IPO fica entre {br(ipo0, 1)}% e {br(ipo1, 1)}% em todos os ciclos, e "
             f"{br(ind['ipo_area_ciclo_frac_100'] * 100, 1)}% das combinações de área e ciclo têm IPO de 100%. No "
             "Recife, quase toda armadilha tem ovo em quase todo ciclo: o IPO satura e não distingue uma área da "
             f"outra. O IDO da cidade vai de {br(ido0, 0)} a {br(ido1, 0)} ovos por armadilha positiva, e o IMO de "
             f"{br(imo0, 0)} a {br(imo1, 0)}; como o IPO é quase 100%, os dois ficam quase iguais."),
           P("5.3 O índice da área como lista de prioridade", "h2"),
           P("Para comparar com a métrica do projeto, demos a cada armadilha o índice da sua área no ciclo t e medimos "
             "o acerto nas 300 nas mesmas 13 janelas. Armadilhas da mesma área empatam; o empate é resolvido pelo "
             "valor esperado de um sorteio."),
           tabela(["Escore", "Acerto nas 300", "AUC"], [
               ["Floresta (modelo do projeto)", br(sel["floresta"]), br(base_auc["floresta"])],
               ["Média do percentil em 4 ciclos (regra simples)", br(m4), br(regra[regra.modelo == "media4"]["auc"].mean())],
               ["Persistência (contagem da própria armadilha)", br(sel["persistencia"]), br(base_auc["persistencia"])],
               ["IDO da área", br(medias.loc["ido_area", "acerto_300"]), br(medias.loc["ido_area", "auc"])],
               ["IMO da área", br(medias.loc["imo_area", "acerto_300"]), br(medias.loc["imo_area", "auc"])],
               ["IPO da área", br(medias.loc["ipo_area", "acerto_300"]), br(medias.loc["ipo_area", "auc"])],
           ], [8.6 * cm, 3.4 * cm, 3.0 * cm], destaque=0),
           P(f"Os três índices de área perdem para a persistência em {perde['ido_area']}, {perde['imo_area']} e "
             f"{perde['ipo_area']} das 13 janelas (IDO, IMO e IPO). O motivo está na decomposição da variância: área e "
             f"ciclo juntos explicam {br(ind['eta2_log_ovos_area_ciclo'] * 100, 1)}% da variação de log(1 + ovos). "
             f"Os outros {br(100 - ind['eta2_log_ovos_area_ciclo'] * 100, 0)}% estão entre armadilhas da mesma área "
             "no mesmo ciclo, e um índice de área dá a mesma nota a todas elas. Vale notar que o IMO calculado por "
             "armadilha, e não por área, é a própria contagem; ordenar por ele é exatamente a persistência."),
           P("5.4 Como os dois se complementam", "h2"),
           P("Os índices e o modelo respondem perguntas diferentes. O IPO, o IDO e o IMO descrevem a situação de uma "
             "área num ciclo, são comparáveis com outras cidades e com a série histórica, e são o que a vigilância já "
             "reporta. O modelo responde onde agir primeiro dentro da área. A proposta é usar os índices como "
             "situação da área, no relatório e no painel, e a lista do modelo como prioridade de campo.")]

    # ---------------------------------------------------------------- 6. teste final
    linhas_tf = []
    for m in ["floresta", "gradient_boosting", "logistica", "arvore", "persistencia"]:
        r = tm[m]
        linhas_tf.append([NOME[m], br(sel[m]), br(r["acerto_300"]), br(r["acerto_100"]), br(r["auc"]),
                          f"{r['vence_persistencia_300']} de {r['ciclos']}" if m != "persistencia" else "·"])
    st += [P("6. Teste final", "h1"),
           P(f"Treino com as {mil(tf['n_treino'])} linhas até o ciclo 48; teste nas {mil(tf['n_teste'])} linhas dos "
             f"ciclos 50 a 57. {tf['armadilhas_teste_sem_historico']} armadilhas do teste não existiam no treino "
             "(bairros que entraram na rede em 2026)."),
           tabela(["Modelo", "Seleção (13 janelas)", "Teste: acerto nas 300", "Acerto nas 100", "AUC",
                   "Vence a persistência"], linhas_tf,
                  [4.4 * cm, 2.7 * cm, 2.6 * cm, 2.2 * cm, 1.6 * cm, 2.6 * cm], destaque=0),
           fig(figura(FIG / "teste_final_ciclos.png", 15), "Figura 12. Acerto nas 300 em cada ciclo do teste final."),
           P(f"A floresta acertou {br(fl['acerto_300'])} nas 300, mais que o dobro do acaso e "
             f"{br(fl['dif_persistencia_300'] * 100, 1)} pontos acima da persistência, vencendo-a em "
             f"{fl['vence_persistencia_300']} dos {fl['ciclos']} ciclos. É o que a seleção prometia "
             f"({br(sel['floresta'])}). Os quatro modelos continuam próximos entre si. A AUC de treino da floresta "
             f"({br(fl['auc_treino'])}) fica {br(fl['auc_treino'] - fl['auc'], 2)} acima da de teste, a mesma distância "
             "vista na seleção: há algum sobreajuste, mas ele não piorou fora da amostra."),
           P("Também medimos o ranking dos pontos estratégicos, onde instalar EDLs: o escore do PE é a média das "
             "armadilhas a até 500 m."),
           KeepTogether([tabela(["Ranking de PEs", "Acerto nos 20", "Acerto nos 50", "AUC"], [
               [NOME[m], br(pe_tf[m]["acerto_pe_20"]), br(pe_tf[m]["acerto_pe_50"]), br(pe_tf[m]["auc_pe"])]
               for m in ("floresta", "logistica", "persistencia")] + [
               ["Alocação atual de EDLs (indicativa)", br(pe_tf["edl_atual"]["acerto_pe_20"]),
                br(pe_tf["edl_atual"]["acerto_pe_50"]), br(pe_tf["edl_atual"]["auc_pe"])]],
               [7.4 * cm, 2.8 * cm, 2.8 * cm, 2.0 * cm], destaque=0),
           P("<b>Ressalvas.</b> Os ciclos 50, 52, 54 e 56 já tinham sido olhados numa primeira rodada de 17 janelas, "
             "antes de a regra de escolha existir. A alocação atual de EDLs fica abaixo do acaso, mas a comparação é "
             "só indicativa: a maioria das datas de instalação é imputada e a própria EDL reduz os ovos ao redor. O "
             "teste realmente novo serão os próximos ciclos de 2026, se a GEVACZ enviar.", "nota")])]

    # ---------------------------------------------------------------- 7. arquitetura
    st += [CondPageBreak(14 * cm), P("7. Arquitetura", "h1"),
           P("A arquitetura segue o caminho do dado. A leitura feita em campo entra por um coletor, passa pelo MQTT e "
             "só então chega ao banco e ao modelo; a API fica apenas entre o banco e o painel. Tudo sobe com um único "
             "<font face='Courier'>docker compose up</font>. O diagrama completo está na página seguinte."),
           tabela(["Serviço", "Tecnologia", "Papel"], [
               ["Coletor", "Python + paho-mqtt", "Simula o sistema embarcado: reproduz leitura a leitura os ciclos "
                "reais e publica no tópico do distrito"],
               ["Broker", "Eclipse Mosquitto 2", "Fila entre a coleta e o modelo (QoS 1)"],
               ["Assinante", "Python + SQLAlchemy", "Valida cada mensagem e grava sem duplicar (chave id, ano, ciclo)"],
               ["Banco", "PostgreSQL 16", "Leituras, cadastro, rankings e monitoramento; também guarda o MLflow e o "
                "Airflow"],
               ["Orquestração", "Airflow 3", "DAG ovitrampa_ciclo: detecta ciclo fechado, gera o ranking das "
                "armadilhas e dos PEs, mede o acerto quando o rótulo chega. DAG ovitrampa_treino: treina e registra. DAG "
                "ovitrampa_etl, disparada à mão: refaz as tabelas limpas e o bootstrap a partir das planilhas brutas"],
               ["Modelos", "MLflow 3", "Registro do modelo; a versão em produção leva o alias champion"],
               ["API", "FastAPI", "Só leitura, serve o painel"],
               ["Painel", "Streamlit", "Lista, mapa por bairro, PEs, monitoramento e leituras chegando"],
               ["Carga e treino", "Python", "Carga inicial do histórico e treino inicial do modelo"],
           ], [2.8 * cm, 3.4 * cm, 10.8 * cm]),
           P("<b>Dado pessoal.</b> As planilhas da GEVACZ têm nome e matrícula de agentes e endereço dos imóveis. "
             "Nada disso sai do volume local: o payload MQTT não leva esses campos, a API não devolve coordenada de "
             "armadilha nem nome de PE, e o mapa do painel agrega por bairro, no centro de todas as armadilhas dele; "
             "bairro com menos de cinco armadilhas georreferenciadas fica só na tabela. No Airflow, só a pasta "
             "data/processed aceita escrita; as planilhas brutas e o código ficam só leitura. O repositório não contém "
             "dados.")]
    st += [PageBreak(), diagrama(), PageBreak()]

    mon = pd.DataFrame(demo["monitoramento"])
    st += [P("7.1 Demonstração ponta a ponta", "h2"),
           P(f"Com o Compose no ar, a carga inicial gravou o histórico até o ciclo 55 e o treino registrou "
             f"<font face='Courier'>{demo['modelo']}</font>. O coletor publicou os ciclos "
             f"{', '.join(map(str, demo['mqtt_por_ciclo']))} pelo MQTT, {mil(demo['leituras_mqtt'])} leituras, e a "
             "cada ciclo fechado a DAG gerou o ranking. Quando o rótulo chegou, a mesma DAG mediu o acerto:"),
           tabela(["Ciclo do ranking", "Acerto nas 300", "Acerto nas 100", "AUC", "Armadilhas avaliadas"],
                  [[str(int(r.t)), br(r.acerto_300), br(r.acerto_100), br(r.auc), mil(int(r.n))] for r in mon.itertuples()],
                  [3.2 * cm, 3.0 * cm, 3.0 * cm, 2.4 * cm, 3.6 * cm]),
           P("Esses ciclos fazem parte do teste final, já medido; aqui mostram o pipeline funcionando, não uma "
             "terceira medida. Demonstração de 16/11/2026.", "nota")]
    for nome, leg in [("tela_airflow.png", "Figura 13. DAG ovitrampa_ciclo no Airflow: verificar ciclo novo, gerar "
                       "ranking, monitorar."),
                      ("tela_mlflow.png", "Figura 14. Modelo registrado no MLflow com o alias champion."),
                      ("tela_painel_monitoramento.png", "Figura 15. Painel: acerto de cada ranking quando o rótulo "
                       "chega e leituras chegando pelo MQTT (F e E são coletas não realizadas).")]:
        st += [fig(figura(FIG / nome, 15), leg)]

    etl, api = c01["etl"], c01["api"]
    ts = sorted(map(int, c01["rankings_por_t"]))
    dmax = max(v for d in etl["diferenca_maxima"].values() for v in d.values())
    st += [P("7.2 Conferência de 01/12", "h2"),
           P(f"Em 01/12/2026 subimos o Compose de novo, já com o mapa por bairro e a DAG ovitrampa_etl. A carga gravou "
             f"{mil(c01['leituras_por_origem']['carga'])} leituras, o coletor publicou "
             f"{mil(c01['leituras_por_origem']['mqtt'])} pelo MQTT, a DAG gerou os rankings dos ciclos {ts[0]} a "
             f"{ts[-1]} com <font face='Courier'>{c01['modelo']}</font> e o monitoramento repetiu exatamente os "
             "acertos de 16/11."),
           P(f"Disparada à mão, a ovitrampa_etl refez as tabelas a partir das planilhas brutas: {len(etl['identicos'])} "
             f"dos {etl['arquivos']} arquivos saíram idênticos byte a byte aos originais; no restante, só "
             + ", ".join(f"<font face='Courier'>{c}</font> em {a}" for a, d in etl["diferenca_maxima"].items() for c in d)
             + f" difere, em no máximo {f'{dmax:.1e}'.replace('.', ',')}, arredondamento entre o Linux do container e o "
             "macOS. Contra o PostgreSQL, a rota do ranking não devolve coordenada, e a rota por bairro agrupou as "
             f"{api['armadilhas_somadas']} armadilhas do ciclo {ts[-1]} em {api['bairros']} bairros, "
             f"{api['bairros_no_mapa']} deles no mapa; " + " e ".join(api["fora_do_mapa"])
             + " ficam só na tabela."),
           fig(figura(FIG / "tela_painel_bairros.png", 15), f"Figura 16. Painel com o mapa por bairro, ciclo {ts[-1]}, "
               f"{c01['modelo']} (01/12/2026). Cada círculo é um bairro, no centro de todas as armadilhas dele.")]

    # ---------------------------------------------------------------- 8. testes
    linhas_t = []
    for arq, (rotulo, ts) in TESTES.items():
        for t, desc in ts.items():
            linhas_t.append([arq.removeprefix("test_").removesuffix(".py"),
                             f"<font face='Courier' size='7'>{t.removeprefix('test_')}</font>", str(casos[(arq, t)]), desc])
    st += [CondPageBreak(12 * cm), P("8. Pipeline de testes com GitHub Actions", "h1"),
           P(f"O repositório tem {total} testes automáticos, que rodam no GitHub Actions a cada push no main e a cada "
             "pull request. Desde que o workflow entrou, em 18/11, todos os pull requests foram mergeados com o check "
             "verde. O código entrou no repositório em partes, "
             "uma por pull request, e cada parte trouxe os seus testes."),
           P("8.1 Estrutura do workflow", "h2"),
           codigo(Path(".github/workflows/testes.yml").read_text()),
           lista(["<b>Gatilhos:</b> push no main e todo pull request. O check aparece no pull request antes do merge; o "
                  "main não tem proteção de branch, então a regra de só mergear com o check verde é do grupo.",
                  "<b>Ambiente reproduzível:</b> as versões das ações são fixadas pelo número exato, o Python é o "
                  "mesmo do desenvolvimento (3.14) e o <font face='Courier'>uv sync --locked</font> instala exatamente "
                  "as versões do <font face='Courier'>uv.lock</font>; se alguém mudar uma dependência sem atualizar o "
                  "lock, o check falha.",
                  "<b>Sem dados:</b> os testes usam dados sintéticos pequenos, montados no próprio teste. A base da "
                  "GEVACZ não vai para o repositório, então o CI nunca depende dela.",
                  "<b>Tempo:</b> o job inteiro roda em cerca de 25 segundos."]),
           P("8.2 O que os testes validam", "h2"),
           P(f"São {len(linhas_t)} funções de teste. Duas são parametrizadas, ou seja, rodam a mesma verificação "
             f"sobre vários casos: a de IDs ({casos[('test_etl.py', 'test_canon_id')]} casos) e a de coordenadas "
             f"({casos[('test_etl.py', 'test_parse_coord')]} casos). Por isso o total de casos é {total}. Todos são "
             "testes de unidade: chamam uma função com uma entrada conhecida e conferem a saída. Por arquivo: "
             + "; ".join(f"{TESTES[a][0]} ({a}): {n}" for a, n in por_arq.items()) + "."),
           tabela(["Arquivo", "Teste", "Casos", "O que garante"], linhas_t, [2.1 * cm, 5.2 * cm, 1.4 * cm, 8.3 * cm]),
           P("8.3 Que tipo de erro eles pegam", "h2"),
           P("Os testes não conferem números de resultado; conferem as regras que, se quebradas, invalidariam os "
             "resultados sem dar erro:"),
           lista(["<b>Vazamento de informação do futuro.</b> O teste do rótulo muda os ciclos futuros de uma base "
                  "sintética e exige que nenhuma variável do passado mude. Os testes de janela exigem a lacuna de dois "
                  "ciclos e recusam qualquer janela que toque o teste final.",
                  "<b>Erros silenciosos de limpeza.</b> Um ID mal reconciliado duplica a armadilha; uma coordenada mal "
                  "lida a joga no mar; uma coleta sem leitura tratada como zero a faz parecer limpa. Os "
                  f"{por_arq['test_etl.py']} testes do ETL cobrem os formatos reais encontrados nas planilhas.",
                  "<b>Divergência entre experimento e produção.</b> O ranking de PEs da produção é testado com a mesma "
                  "regra do raio de 500 m dos experimentos.",
                  "<b>Mensagens ruins e dado pessoal.</b> O assinante recusa mensagem malformada, e o mapa do painel "
                  "não pode devolver a posição de uma armadilha."]),
           P("8.4 O que o CI não cobre", "h2"),
           P("O CI não sobe o Docker Compose nem roda as DAGs do Airflow; o pipeline completo foi conferido à mão em "
             "16/11 e em 01/12 (seção 7.2), quando as consultas da API também rodaram contra o PostgreSQL. No CI elas "
             "não rodam contra um banco, e o ETL não roda sobre a base real (ela não está no repositório). Um teste automático do Compose está entre os próximos passos.")]

    # ---------------------------------------------------------------- 9. requisitos
    st += [CondPageBreak(10 * cm), P("9. Requisitos da disciplina", "h1"),
           tabela(["Requisito", "Onde está"], [
               ["Bootstrap dataset, coletor simulado, MQTT e persistência", "etl/bootstrap.py; pipeline/coletor.py, "
                "assinante.py; PostgreSQL (seção 7)"],
               ["Pipeline em Airflow e notebook de EDA e preparação", "DAGs ovitrampa_ciclo, ovitrampa_treino e "
                "ovitrampa_etl; notebooks/eda_preparacao.ipynb (seção 2)"],
               ["Baseline com MLflow", "Regressão logística, registrada no MLflow (seção 4)"],
               ["Três ou mais modelos com visualizações", "Quatro modelos e a persistência; ROC, matrizes de confusão, "
                "acerto por janela, sobreajuste (resultados/graficos)"],
               ["Otimização de hiperparâmetros", "Optuna com validação aninhada (seção 4.3)"],
               ["Validação cruzada e sobreajuste", "13 janelas no tempo com lacuna; AUC de treino contra teste"],
               ["Integração do modelo e inferência sobre dados novos", "DAG ovitrampa_ciclo lê o champion do MLflow e "
                "gera o ranking a cada ciclo fechado"],
               ["Docker Compose num comando", "infra/docker-compose.yml"],
               ["Dashboard com inferências e monitoramento", "painel/app.py: lista, mapa por bairro, PEs, acerto por "
                "ciclo"],
               ["Testes automatizados", f"{total} testes no GitHub Actions (seção 8)"],
           ], [7.0 * cm, 10.0 * cm])]

    # ---------------------------------------------------------------- 10. limites
    st += [P("10. Limites e próximos passos", "h1"),
           lista(["<b>O teste novo ainda não existe.</b> Os ciclos que ninguém viu serão os próximos de 2026. O "
                  "monitoramento do pipeline já mede o acerto de cada ranking quando o rótulo chega; com dados novos, "
                  "ele vira o segundo teste.",
                  "<b>Datas das EDLs.</b> A maioria é imputada. Com as datas reais, o efeito das EDLs e a comparação "
                  "com a alocação atual ficariam mensuráveis.",
                  "<b>Capacidade de campo.</b> O número 300 é uma suposição; o painel permite mudar, mas o valor real "
                  "deveria vir da GEVACZ.",
                  "<b>Um dado só.</b> Hoje o ETL e os experimentos leem CSV e a produção lê o PostgreSQL. O próximo "
                  "passo é centralizar no banco e guardar a planilha bruta num armazenamento de objetos local (MinIO), "
                  "já que ela tem dado pessoal.",
                  "<b>Pipeline.</b> Monitorar a mudança da distribuição das variáveis por ciclo e testar o Compose "
                  "no CI.",
                  f"<b>Índices.</b> Parear à mão as {len(conf['2024']['areas_sem_par'])} áreas com nome diferente e "
                  "mostrar o IPO, o IDO e o IMO da área no painel, ao lado da lista."])]

    st += [KeepTogether([P("Referências", "h1"),
           lista(["GEVACZ, Prefeitura do Recife. Planilhas de ovitrampas por distrito sanitário, 2024 a 2026, e "
                  "material de treinamento de ovitrampas (cálculo de IPO e IDO).",
                  "Cordeiro, J. U. Dissertação de mestrado, Faculdade de Saúde Pública, Universidade de São Paulo, 2021. "
                  "teses.usp.br, tde-23082021-155137 (uso do índice médio de ovos).",
                  "Documentação do scikit-learn, MLflow, Apache Airflow, Eclipse Mosquitto, FastAPI e Streamlit.",
                  "Repositório do projeto: github.com/lucasrosati/projetos6-grupo4."])])]
    return st


if __name__ == "__main__":
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="Priorização de ovitrampas no Recife · Relatório final",
                            author="Grupo 4")
    doc.build(montar(), onFirstPage=rodape, onLaterPages=rodape)
    print(SAIDA)
