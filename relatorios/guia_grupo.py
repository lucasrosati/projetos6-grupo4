"""Gera relatorios/guia_projeto_grupo4_2026-11-16.pdf: o projeto inteiro explicado para o grupo.

Linguagem para quem não é da área: onde estamos, o que mudou desde agosto e por quê, o que os números dizem, o que
sobra ou pesa pouco, como melhorar e o que a sprint de 10/11 a 16/11 entregou. Números lidos de resultados/ e de
data/processed/; os marcos antigos (antes de 27/10) vêm do CLAUDE.md.
Uso: uv run python relatorios/guia_grupo.py   (depois de relatorio_sprint.py --foto)
"""
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, SimpleDocTemplate

sys.path.insert(0, str(Path(__file__).resolve().parent))
from explicacao_professor import NOME, P, br, figura, lista, mil, rodape, tabela  # noqa: E402
from relatorio_sprint import codigo, diagrama  # noqa: E402

RES, PROC, FIG, GRAF = Path("resultados"), Path("data/processed"), Path("relatorios/figuras"), Path("resultados/graficos")
SAIDA = Path("relatorios/guia_projeto_grupo4_2026-11-16.pdf")


def ler():
    j = lambda p: json.loads(Path(p).read_text())  # noqa: E731
    return {"rel": j(PROC / "relatorio_etl.json"), "ficha": j(PROC / "bootstrap_ficha.json"),
            "jan": pd.read_csv(RES / "etapas3_4_janelas.csv"), "tf": j(RES / "teste_final.json"),
            "arv": j(RES / "arvore_explicativa.json"), "demo": j(RES / "pipeline_demo.json"),
            "regra": pd.read_csv(RES / "regra_simples_janelas.csv"),
            "abl": pd.read_csv(RES / "ablacao_isolada_comparacoes.csv"),
            "ablc": pd.read_csv(RES / "ablacao_cumulativa_comparacoes.csv"),
            "clima": pd.read_csv(RES / "clima_comparacoes.csv"), "pe": pd.read_csv(RES / "pe_janelas.csv")}


def delta(df, alvo):
    r = df[(df.alvo == alvo) & (df.metrica == "acerto_300")].iloc[0]
    return r.dif_media * 100


def montar(d):
    rel, ficha, jan, tf, arv, demo = d["rel"], d["ficha"], d["jan"], d["tf"], d["arv"], d["demo"]
    sel = jan.groupby("modelo")[["acerto_300", "auc"]].mean()
    regra = d["regra"][["acerto_300", "auc"]].mean()
    fl, pr = tf["modelos"]["floresta"], tf["modelos"]["persistencia"]
    lat = rel["latencia_dias_2026"]
    a_fl, a_pr, a_rg = sel.loc["floresta", "acerto_300"], sel.loc["persistencia", "acerto_300"], regra["acerto_300"]
    st = []

    st += [P("O projeto do Grupo 4, do começo até aqui", "titulo"),
           P(f"Guia para o grupo · Projetos 6 · CESAR School · situação em {date.today().strftime('%d/%m/%Y')}", "sub"),
           P("Este documento é para nós, não para o professor. A ideia é que qualquer pessoa do grupo, da área de "
             "aprendizado de máquina ou não, consiga entender o que o projeto faz, o que mudou desde agosto e por quê, o "
             "que os números dizem e o que vem pela frente. Muita coisa foi refeita e revalidada nas últimas semanas, "
             "então vale ler mesmo quem acompanhou o começo. No fim há um glossário e uma lista de perguntas que o "
             "professor pode fazer, com a resposta.")]

    st += [P("1. O projeto em uma frase", "h1"),
           P("<b>Prever quais armadilhas de mosquito do Recife vão estar entre as 25% piores daqui a um mês, para a "
             "Prefeitura decidir onde agir primeiro contra o <i>Aedes aegypti</i>.</b>"),
           P(f"A Prefeitura, pela GEVACZ, espalha cerca de {mil(rel['ovitrampas_cadastro_2026'])} ovitrampas pela cidade. "
             "A ovitrampa é um vaso preto com água e uma palheta onde a fêmea do mosquito põe ovos. A cada 15 dias (um "
             "<b>ciclo</b>) a palheta vai para o laboratório e os ovos são contados. Com essas contagens, a gerência decide "
             "onde instalar as <b>EDLs</b> (Estações Disseminadoras de Larvicida): o mosquito pousa nelas, carrega "
             "larvicida e o espalha pelos criadouros. As EDLs ficam em <b>Pontos Estratégicos (PEs)</b> como "
             "borracharias, ferros-velhos e obras. Hoje essa escolha é feita à mão, numa planilha. O nosso modelo "
             "entrega uma lista ordenada de armadilhas e de PEs para apoiar essa decisão.")]

    st += [P("2. Como chegamos aqui: o que mudou e por quê", "h1"),
           figura(FIG / "linha_do_tempo.png", 17),
           P("O projeto mudou bastante desde agosto. Nenhuma mudança foi aleatória: cada etapa trocou uma suposição por "
             "uma medida. A tabela abaixo é o resumo que todo mundo precisa ter na cabeça."),
           tabela(["Tema", "Como era", "Como é hoje", "Por que mudou"], [
               ["Pergunta", "Simular epidemias com autômato celular (AC)", "Onde agir primeiro: ranking de armadilhas e PEs",
                "A imersão com o Jones mostrou que a regra global de uma epidemia não se aprende da série histórica"],
               ["Dado", "Casos de dengue notificados (SINAN, InfoDengue)", "Contagem de ovos das ovitrampas da GEVACZ",
                "O caso notificado mede o atraso do sistema de saúde, não a doença; o ovo mede o próprio mosquito"],
               ["Unidade", "Bairro ou setor censitário", "Armadilha, agregada depois por PE",
                "A decisão real é onde instalar EDL, e a EDL vai num PE"],
               ["O que é \"ruim\"", "Mais de 100 ovos (limiar sanitário)", "Estar entre as 25% piores do ciclo (p75)",
                f"{br(rel['pct_leituras_acima_100'], 1)}% das leituras passam de 100 ovos; o limiar não separa nada"],
               ["Horizonte", "Próximo ciclo (t+1)", "Daqui a dois ciclos (t+2)",
                f"Da coleta à digitação passam {lat['coleta_digitacao_mediana']:.0f} dias, um ciclo inteiro"],
               ["Métricas", "Proposta de 22/09 sem métrica nem protocolo definidos (o professor cobrou os dois)",
                "Acerto nas 300 (principal), acerto nas 100 e AUC", "A decisão do gestor é uma lista curta; o que importa é "
                "acertar o topo"],
               ["Validação", "K-fold comum, sorteando linhas", "Blocos temporais com lacuna de 2 ciclos, 13 janelas",
                "Sortear linhas deixa o modelo ver o futuro pelo rótulo e infla o resultado"],
               ["Teste final", "Olhado várias vezes (17 janelas)", "Congelado no código e medido uma única vez em 16/11",
                "Número olhado muitas vezes deixa de ser teste"],
               ["Datas das EDLs", "PE sem data contava como sempre ativo", "Data da primeira contagem do entorno + flag",
                "Orientação do professor em 09/11; a conclusão não muda com a data suposta"],
               ["Modelo de produção", "Logística (mais simples de explicar)", "Floresta aleatória + árvore que a explica",
                "Feedback de 10/11: comparar antes de escolher; a árvore explica melhor"],
               ["Explicar o modelo", "SHAP, planejado na proposta", "Ablação por bloco e árvore que imita a floresta",
                "Com quase todo o sinal no histórico próprio, uma árvore de 3 níveis explica 90% do escore"],
               ["Código e números", "ETL e modelos da Letícia (20/10), feitos no chat", "Refeitos do zero neste repositório "
                "em 27/10, com testes", "Os scripts originais não estavam disponíveis; o resultado se manteve"],
               ["Infraestrutura", "Esqueleto em .tar.gz (Mosquitto, PostGIS, MLflow, Airflow), nunca rodado",
                "Docker Compose rodando de ponta a ponta", "Sem PostGIS: o raio de 500 m já é calculado em Python"],
               ["Papel do AC", "Método central", "Hipótese testada, ainda não entregue",
                "A vizinhança de 500 m não melhorou a previsão em nenhum teste"],
           ], [2.3 * cm, 4.0 * cm, 4.4 * cm, 6.3 * cm])]

    st += [P("3. O que o modelo prevê, com um exemplo", "h1"),
           P("Pense numa armadilha qualquer, por exemplo uma em Boa Viagem. Hoje é o ciclo t e a contagem dela acabou de "
             "ser digitada. O modelo olha o histórico dela (como ficou nos últimos ciclos em relação às outras), a "
             "vizinhança, as EDLs por perto e a época do ano, e devolve um número entre 0 e 1: o <b>escore de risco</b>. "
             "Esse escore estima a chance de a armadilha estar entre as 25% piores da cidade <b>dois ciclos depois</b> (t+2)."),
           P("Ordenando todas as armadilhas pelo escore, sai a lista do ciclo. A gerência pega as N primeiras, que é o "
             "que a equipe consegue visitar (usamos N = 300 enquanto a GEVACZ não diz a capacidade real). Para decidir "
             "onde instalar EDLs, o escore de cada PE é a média do escore das armadilhas a até 500 m dele."),
           P("<b>Por que \"entre as 25% piores\" e não \"quantos ovos\"?</b> Porque a pergunta é de prioridade: o gestor "
             "não precisa saber se serão 180 ou 220 ovos, precisa saber quem vai estar pior que os outros. Comparar com o "
             "próprio ciclo também tira o efeito da estação: no inverno chuvoso todas as armadilhas sobem juntas, e isso "
             "não muda a ordem."),
           P("4. De onde vêm os dados e o que tivemos que consertar", "h1"),
           P(f"A base tem {mil(rel['leituras_validas'])} leituras válidas de {mil(rel['ovitrampas_com_leitura'])} armadilhas em "
             f"{rel['ciclos_t']} ciclos (2024 a 2026), montada pelo nosso ETL a partir das planilhas da GEVACZ. A mediana "
             f"é de {br(rel['mediana_ovos'], 0)} ovos por palheta. O trabalho mais pesado foi deixar o dado confiável:"),
           lista([
               "<b>IDs que mudaram de um ano para o outro</b> (por exemplo, EM virou EME). Sem corrigir, a mesma armadilha "
               "contava como duas; depois da correção são 2.869 armadilhas, não 3.149.",
               "<b>Coordenadas do DS II em grau e minuto sem o ponto</b>. Parte foi reconstruída para contar por bairro, "
               "mas não entra no mapa do modelo, porque o erro chega a cerca de 600 m.",
               f"<b>{mil(rel['datas_ano_corrigido'])} datas com o ano errado</b> no fim de 2024 e 2025 (o ano seguinte "
               "digitado). Isso fazia EDLs de 2026 aparecerem ativas em 2025.",
               "<b>Coleta não realizada não é zero.</b> Armadilha fechada, extraviada ou recusada fica como ausente; "
               "tratar como zero ovos diria que o lugar está limpo.",
               "<b>Dado pessoal.</b> As planilhas têm nome e matrícula de agente e endereço. Nada disso sai do nosso "
               "computador: nem no site, nem no pipeline, nem nos documentos.",
           ]),
           P(f"Do painel sai a base de modelagem: {mil(ficha['linhas'])} linhas (uma por armadilha e ciclo), com "
             f"{ficha['n_features']} variáveis e {br(ficha['taxa_positivos'] * 100, 1)}% de positivos.")]

    st += [P("5. As 18 variáveis, em português", "h1"),
           tabela(["Grupo", "O que mede", "Exemplos"], [
               ["Histórico próprio (7)", "Como a armadilha vem se comportando", "posição no ciclo atual, média e máximo "
                "dos últimos 4 ciclos, quantas leituras já teve"],
               ["Vizinhança (4)", "Como estão as armadilhas a até 500 m", "média e máximo dos vizinhos, quantos estão "
                "entre os piores"],
               ["Operação (2)", "Problemas de coleta", "falhas nos últimos 4 ciclos, palheta recuperada"],
               ["EDL (2)", "Intervenção por perto", "distância da EDL mais próxima, EDLs a até 500 m"],
               ["Espaço (2)", "Onde fica", "coordenadas em km"],
               ["Tempo (1)", "Época do ano", "número do ciclo dentro do ano"],
           ], [3.4 * cm, 5.0 * cm, 8.6 * cm]),
           P("Regra de ouro: toda variável usa só informação disponível no ciclo t. Há um teste automático que muda o "
             "futuro e confere que nenhuma variável do passado se altera.", "nota")]

    st += [P("6. Como medimos se o modelo é bom", "h1"),
           P("<b>Validação temporal.</b> O modelo sempre treina com o passado e é testado num ciclo que ele nunca viu. "
             "Entre o fim do treino e o ciclo de teste há uma lacuna de dois ciclos, porque o rótulo de uma linha é a "
             "contagem de dois ciclos depois: sem a lacuna, o treino já conteria a resposta da prova. Repetimos isso em 13 "
             "janelas (ciclos 24 a 48) e, separado de tudo, guardamos os ciclos 50 a 57 como teste final."),
           figura(FIG / "janelas_temporais.png", 16),
           P("<b>A régua: persistência.</b> Todo resultado é comparado com a regra mais simples possível, repetir o "
             "último valor (\"quem está ruim hoje continua ruim\"). Se o modelo não vence isso, não serve para nada."),
           P("<b>Métrica principal: acerto nas 300.</b> Das 300 armadilhas do topo da lista, que fração de fato ficou "
             "entre as 25% piores? Ao acaso seria cerca de 24%. É a métrica que conversa com a decisão do gestor."),
           P("<b>Métrica secundária: AUC.</b> Sorteie uma armadilha que ficou entre as piores e outra que não ficou: a AUC "
             "é a chance de o modelo ter dado escore maior à primeira. Vai de 0,5 (sorte) a 1 (perfeito). Ela olha a "
             "lista inteira; o acerto nas 300 olha só o topo, que é onde a equipe vai."),
           P("<b>Por que não R² nem RMSE?</b> Essas métricas medem erro de um número previsto (quantos ovos). O nosso "
             "modelo não prevê quantidade, prevê se a armadilha vai estar entre as piores: é classificação e ordenação. "
             "Se um dia o alvo virar a contagem de ovos, aí RMSE, MAE e R² passam a fazer sentido.")]

    linhas = [[NOME[m], br(sel.loc[m, "acerto_300"]), br(tf["modelos"][m]["acerto_300"]), br(sel.loc[m, "auc"])]
              for m in ["floresta", "logistica", "gradient_boosting", "arvore", "persistencia"]]
    linhas.insert(4, ["Regra simples: média dos últimos 4 ciclos", br(a_rg), "não medido", br(regra["auc"])])
    st += [P("7. O que os números mostram", "h1"),
           tabela(["Modelo ou regra", "Acerto nas 300 (13 janelas)", "Acerto nas 300 (teste final)", "AUC (13 janelas)"],
                  linhas, [6.6 * cm, 3.6 * cm, 3.6 * cm, 3.2 * cm], destaque=0),
           lista([
               f"<b>O modelo funciona, com ganho modesto.</b> A floresta põe {br(fl['acerto_300'] * 100, 0)} armadilhas "
               "realmente críticas em cada 100 do topo da lista, mais que o dobro do acaso (24) e "
               f"{br(fl['dif_persistencia_300'] * 100, 1)} a mais que repetir o último valor. No teste final ela venceu a "
               f"persistência em {fl['vence_persistencia_300']} de {fl['ciclos']} ciclos.",
               "<b>Três modelos empatam.</b> Floresta, logística e gradient boosting ficam a menos de 1 ponto um do outro, "
               "enquanto a variação de uma janela para outra é de cerca de 4 pontos. Escolhemos a floresta por uma regra "
               "fixada antes do teste, não porque ela seja claramente melhor.",
               f"<b>Quase todo o sinal vem do histórico da própria armadilha.</b> Uma árvore de três níveis reproduz "
               f"{br(arv['fidelidade_r2'] * 100, 0)}% do escore da floresta usando basicamente a média do percentil dos "
               f"últimos 4 ciclos. Essa média sozinha, sem treinar nada, acerta {br(a_rg)}: dos "
               f"{br((a_fl - a_pr) * 100, 1)} pontos que a floresta ganha sobre a persistência, "
               f"{br((a_rg - a_pr) * 100, 1)} vêm de olhar dois meses em vez de um ciclo, e o aprendizado de máquina "
               f"acrescenta {br((a_fl - a_rg) * 100, 1)} (vence a regra em 10 de 13 janelas).",
               "<b>Para os PEs o ganho aparece no topo.</b> Entre os 20 primeiros PEs, a floresta acerta "
               f"{br(tf['pe']['floresta']['acerto_pe_20'] * 100, 0)}% contra {br(tf['pe']['persistencia']['acerto_pe_20'] * 100, 0)}% "
               "da persistência no teste final.",
           ]),
           figura(GRAF / "arvore_explicativa.png", 16.5),
           P("A árvore explicativa: em todas as divisões, menos uma, a pergunta é \"qual a média do percentil desta "
             "armadilha nos últimos 4 ciclos?\". Quanto mais à direita, maior o risco previsto.", "nota")]

    abl, ablc, cli = d["abl"], d["ablc"], d["clima"]
    viz_f = delta(ablc, "floresta|sem_vizinhanca") if "floresta|sem_vizinhanca" in set(ablc.alvo) else None
    st += [P("8. O que não funcionou (e por que isso também é resultado)", "h1"),
           P("Quatro ideias foram testadas com o mesmo protocolo e não melhoraram a previsão:"),
           lista([
               "<b>Vizinhança e autômato celular.</b> A hipótese original era que o vizinho ajuda a prever (o mosquito voa "
               "de 400 a 500 m). Testamos raios de 250, 500 e 1.000 m e a retirada do bloco inteiro: a diferença ficou "
               f"sempre abaixo do ruído{'' if viz_f is None else f' (sem vizinhança, a floresta muda {br(viz_f, 2, sinal=True)} ponto)'}. "
               "Onde a armadilha é nova e tem pouco histórico, a vizinhança deu um sinal pequeno, ainda dentro da margem "
               "de erro. O AC fica como hipótese testada; o teste com volume são as armadilhas novas de 2026.",
               "<b>Clima.</b> Chuva e temperatura não mudaram nada. Faz sentido: o clima é quase igual para a cidade "
               "toda num mesmo ciclo, e o nosso alvo já é relativo ao ciclo. O que sobe para todos não muda a ordem.",
               "<b>Ajuste fino de hiperparâmetros (Optuna).</b> O gradient boosting parecia ganhar 2,4 pontos, mas o "
               "ganho sumiu nas janelas que o otimizador não tinha visto. Por isso a validação foi aninhada.",
               "<b>EDL como variável.</b> Contribui perto de zero, e o efeito da intervenção não pode ser medido sem as "
               "datas reais de instalação, que a GEVACZ ainda não mandou.",
           ]),
           P("9. O que está sobrando ou pesa pouco, e como melhorar", "h1"),
           P("Esta seção é para discutirmos como grupo. São leituras dos números, não decisões tomadas."),
           tabela(["Ponto", "O que os números dizem", "Sugestão"], [
               ["Muitas variáveis", "Só histórico + tempo (8 variáveis) perde de 0,1 a 0,4 ponto",
                "Modelo enxuto em produção: mais simples de manter e de explicar, quase sem perda"],
               ["Quatro modelos", "Três empatam; a árvore perde", "Manter o benchmark para a banca, mas uma única "
                "floresta em produção"],
               ["Hiperparâmetros", "O ajuste não mudou nada fora das janelas de escolha", "Parar de ajustar; o "
                "requisito já está cumprido"],
               ["Vizinhança e EDL", "Contribuição dentro do ruído", "Manter só enquanto testamos armadilhas novas"],
               ["N = 300 fixo", "É um palpite nosso", "Pedir à GEVACZ a capacidade real por quinzena e medir no N dela"],
               ["Alvo sim ou não", "Joga fora a distância até o corte", "Testar um modelo de ordenação ou prever a "
                "contagem e ordenar; aí RMSE passa a valer"],
               ["Teste repetido", "Os ciclos 50 a 57 já foram usados", "Segundo teste com os ciclos novos de 2026"],
               ["Efeito da EDL", "Não medido", "Com as datas reais, comparar armadilhas perto e longe antes e depois"],
           ], [3.0 * cm, 6.0 * cm, 8.0 * cm])]

    st += [P("10. A sprint desta semana (10/11 a 16/11)", "h1"),
           P("O professor validou a arquitetura em 10/11 e pediu três coisas: comparar os modelos antes de escolher, "
             "olhar a árvore pela explicabilidade e desenhar a arquitetura completa. Tudo isso foi feito, junto com o "
             "que já estava planejado (teste final e etapa 6)."),
           lista([
               f"<b>Benchmark e escolha:</b> floresta em produção, teste final de {br(fl['acerto_300'])} contra "
               f"{br(pr['acerto_300'])} da persistência.",
               "<b>Árvore explicativa</b> da floresta (seção 7).",
               "<b>Pipeline completo no Docker:</b> um comando sobe tudo e o dado novo percorre o caminho inteiro.",
               "<b>Diagrama da arquitetura</b> (abaixo) e o relatório da sprint para o professor.",
           ]),
           P("O diagrama da arquitetura está na página seguinte. Como ler, seguindo a seta do dado novo:", "p"),
           lista([
               "<b>Coletor simulado:</b> faz o papel do agente e do laboratório. Ele relê as leituras reais da GEVACZ, uma "
               "por uma, e publica cada uma no MQTT assim que ela é feita. É o \"sistema embarcado simulado\" que a "
               "disciplina pede, e ataca a demora de 15 dias na digitação.",
               "<b>Mosquitto (MQTT):</b> o carteiro. O professor deixou claro que a ligação entre a coleta e o modelo tem "
               "que ser por MQTT.",
               "<b>Assinante:</b> recebe cada mensagem e grava no PostgreSQL sem duplicar.",
               "<b>Airflow:</b> a cada minuto pergunta se fechou um ciclo novo. Se fechou, carrega o modelo aprovado no "
               "MLflow, gera a lista de armadilhas e de PEs e, quando chega o resultado real de dois ciclos antes, mede "
               "quanto o ranking acertou.",
               "<b>MLflow:</b> guarda os modelos e marca qual está em produção (o \"champion\").",
               "<b>FastAPI e Streamlit:</b> a API só lê o banco e o painel mostra a lista, o mapa, os PEs, o "
               "monitoramento e as leituras chegando.",
           ]),
           PageBreak(), diagrama(), PageBreak(),
           P(f"Na demonstração, o coletor publicou {mil(demo['leituras_mqtt'])} leituras de {len(demo['mqtt_por_ciclo'])} "
             "ciclos, o Airflow gerou o ranking de cada ciclo e o monitoramento mediu o acerto quando o rótulo chegou. "
             "Os detalhes e as telas estão no relatório da sprint."),
           P("Um trecho para ver como o alvo é montado (etl/bootstrap.py): cada leitura é comparada com o p75 do próprio "
             "ciclo e o rótulo é empurrado dois ciclos para trás."),
           codigo('''
p75 = painel[v].groupby("t")["n_ovos"].quantile(0.75)            # corte de cada ciclo
Y = (O > p75.reindex(range(T)).to_numpy()[None, :]).astype(float)  # 1 = entre as 25% piores
vazio = np.full((len(ids), HORIZONTE), np.nan)
Y = np.concatenate([Y[:, HORIZONTE:], vazio], axis=1)    # rótulo de t vem de t+2
'''),
           P("E a guarda do teste final (modelagem/teste_final.py), que impede medir duas vezes:"),
           codigo('''
if SAIDA.exists():
    sys.exit(f"{SAIDA} já existe: o teste final é medido uma única vez (ver CLAUDE.md)")
treino, teste = df[df["t"] <= ULTIMO_K_SELECAO], df[df["particao"] == "teste"]
assert treino["t"].max() + 2 <= teste["t"].min(), "rótulo do treino cai dentro do teste"
''')]

    st += [P("11. Para onde vamos", "h1"),
           lista(["<b>Fechar a etapa 6:</b> notebook de EDA (requisito), DAG do ETL, monitoramento da mudança dos dados e "
                  "teste automático do Compose.",
                  "<b>Segundo teste:</b> quando a GEVACZ mandar os ciclos novos de 2026, o pipeline mede sozinho o acerto "
                  "em dado que ninguém viu. Esse é o número mais honesto que vamos ter.",
                  "<b>Discutir com o professor</b> se o resultado negativo da vizinhança conta como entrega e se vale "
                  "testar um alvo de ordenação.",
                  "<b>Apresentação final:</b> problema, o que mudou e por quê, números, demonstração ao vivo do pipeline."]),
           P("12. Perguntas que o professor pode fazer", "h1"),
           tabela(["Pergunta", "Resposta curta"], [
               ["Por que a floresta e não a logística?", "Os três melhores empatam; a regra fixada antes do teste (maior "
                "média nas 13 janelas) apontou a floresta. A logística segue como baseline."],
               ["Como vocês explicam a floresta?", f"Com uma árvore de 3 níveis que reproduz {br(arv['fidelidade_r2'] * 100, 0)}% "
                "do escore dela: o que pesa é a média do percentil nos últimos 4 ciclos."],
               ["O ganho não é pequeno?", "É. Cerca de 4 pontos sobre a persistência, estável entre janelas e no teste "
                "final. Num topo de 300, são umas 12 armadilhas críticas a mais por ciclo."],
               ["Por que t+2?", "A leitura leva 15 dias para ser digitada; prever t+1 seria prever um ciclo que já está em "
                "campo quando o dado chega."],
               ["Por que não k-fold?", "Sortear linhas mistura passado e futuro e o rótulo vaza. Usamos blocos "
                "temporais com lacuna de 2 ciclos."],
               ["Onde está o MQTT?", "Entre o coletor e o assinante: é o único caminho do dado novo até o banco e o modelo."],
               ["E o autômato celular?", "Testado pela vizinhança: não ajudou. Fica como hipótese, a ser testada nas "
                "armadilhas novas de 2026."],
           ], [5.2 * cm, 11.8 * cm]),
           P("13. Glossário", "h1"),
           tabela(["Termo", "O que é"], [
               ["Ovitrampa", "Armadilha de ovos; o ID tem 3 letras do bairro e 4 dígitos (o primeiro é o DS)"],
               ["Ciclo", "Os 15 dias em que a palheta fica em campo; t numera os ciclos de 2024 a 2026"],
               ["Percentil / p75", "Posição da armadilha no ciclo; acima do p75 = entre as 25% piores"],
               ["EDL e PE", "Estação de larvicida e o ponto estratégico onde ela é instalada"],
               ["DS", "Distrito Sanitário (são 8 no Recife)"],
               ["Persistência", "Prever que a ordem de hoje se repete; a nossa régua"],
               ["Acerto nas 300", "Fração das 300 primeiras da lista que de fato ficou entre as piores"],
               ["AUC", "Chance de o modelo ordenar certo um par (pior, não pior) sorteado"],
               ["Ablação", "Tirar um grupo de variáveis e ver quanto o resultado cai"],
               ["Champion", "Versão do modelo marcada como a de produção no MLflow"],
           ], [3.4 * cm, 13.6 * cm])]
    return st


if __name__ == "__main__":
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="O projeto do Grupo 4 · guia para o grupo", author="Grupo 4")
    doc.build(montar(ler()), onFirstPage=rodape, onLaterPages=rodape)
    print(SAIDA)
