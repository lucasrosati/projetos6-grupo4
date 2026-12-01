"""Gera relatorios/relatorio_sprint_2026-11-16.pdf: o que a sprint de 10/11 a 16/11 entregou.

Documento híbrido: serve ao orientador (o que foi pedido em 10/11 e o que foi feito) e ao grupo (o que dizer na
reunião). Números lidos de resultados/ (etapas 3-4, teste final, árvore explicativa) e de
resultados/pipeline_demo.json, a foto do banco do pipeline Docker (gerada com --foto, com o Compose no ar).
Uso: uv run python relatorios/relatorio_sprint.py --foto   # com docker compose no ar
     uv run python relatorios/relatorio_sprint.py
"""
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import KeepTogether, PageBreak, Preformatted, SimpleDocTemplate, Spacer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from explicacao_professor import CREME, NOME, S, TINTA, P, br, figura, lista, mil, rodape, tabela  # noqa: E402
S["h1"].keepWithNext = True  # título nunca fica sozinho no pé da página

RES, FIG, GRAF = Path("resultados"), Path("relatorios/figuras"), Path("resultados/graficos")
SAIDA = Path("relatorios/relatorio_sprint_2026-11-16.pdf")
FOTO = RES / "pipeline_demo.json"
NOME = NOME | {"logistica_c_optuna": "Regressão logística, C do Optuna"}
CODIGO = ParagraphStyle("code", fontName="Courier", fontSize=7.8, leading=9.6, textColor=TINTA, backColor=CREME,
                        borderPadding=6, leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=10)


def diagrama(altura_cm=23.5):
    """Diagrama da arquitetura girado 90 graus, para ocupar a página inteira em letra legível."""
    from PIL import Image
    girado = FIG / "arquitetura_vertical.png"
    im = Image.open(FIG / "arquitetura.png").rotate(90, expand=True)
    im.save(girado)
    return figura(girado, altura_cm * im.width / im.height)


def codigo(txt):
    return Preformatted(txt.strip("\n"), CODIGO)


def foto_pipeline():
    """Lê o banco do Compose (127.0.0.1:5435) e grava a foto usada no relatório."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from sqlalchemy import text
    from pipeline.comum import engine
    eng = engine()
    with eng.connect() as c:
        q = lambda s: c.execute(text(s)).all()  # noqa: E731
        foto = {
            "data": date.today().isoformat(),
            "leituras_total": q("SELECT count(*) FROM leitura")[0][0],
            "leituras_mqtt": q("SELECT count(*) FROM leitura WHERE origem = 'mqtt'")[0][0],
            "mqtt_por_ciclo": dict(q("SELECT t, count(*) FROM leitura WHERE origem = 'mqtt' GROUP BY t ORDER BY t")),
            "ciclos_fechados": [r[0] for r in q("SELECT t FROM ciclo_fechado ORDER BY t")],
            "rankings": dict(q("SELECT t, count(*) FROM ranking GROUP BY t ORDER BY t")),
            "pe_por_ciclo": dict(q("SELECT t, count(*) FROM ranking_pe GROUP BY t ORDER BY t")),
            "modelo": q("SELECT DISTINCT modelo_versao FROM ranking")[0][0],
            "monitoramento": pd.read_sql("SELECT t, acerto_300, acerto_100, auc, n, taxa_pos FROM monitoramento ORDER BY t",
                                         eng).to_dict(orient="records"),
        }
    FOTO.write_text(json.dumps(foto, ensure_ascii=False, indent=2, default=str))
    print(f"foto gravada em {FOTO}")


def ler():
    return {"jan": pd.read_csv(RES / "etapas3_4_janelas.csv"), "tf": json.loads((RES / "teste_final.json").read_text()),
            "arv": json.loads((RES / "arvore_explicativa.json").read_text()), "demo": json.loads(FOTO.read_text())}


def montar(d):
    jan, tf, arv, demo = d["jan"], d["tf"], d["arv"], d["demo"]
    sel = jan.groupby("modelo").agg(a=("acerto_300", "mean"), auc=("auc", "mean"))
    tm = tf["modelos"]
    fl, pr = tm["floresta"], tm["persistencia"]
    mon = pd.DataFrame(demo["monitoramento"])
    st = []

    st += [P("Relatório da sprint: de 10/11 a 16/11/2026", "titulo"),
           P(f"Grupo 4 · Projetos 6 · CESAR School · Priorização de ovitrampas no Recife · gerado em "
             f"{date.today().strftime('%d/%m/%Y')}", "sub")]

    st += [P("Resumo em cinco pontos", "h1"),
           lista([
               "<b>Comparamos os quatro modelos e escolhemos um.</b> Regressão logística, árvore de decisão, floresta "
               "aleatória e gradient boosting rodaram no mesmo pipeline. A floresta foi escolhida pela média nas 13 "
               "janelas de seleção, antes de abrir o teste final.",
               f"<b>Medimos o teste final uma única vez</b> (ciclos 50 a 57). A floresta acertou {br(fl['acerto_300'])} "
               f"nas 300 primeiras da lista, contra {br(pr['acerto_300'])} de repetir o último valor (persistência), e "
               f"venceu em {fl['vence_persistencia_300']} dos {fl['ciclos']} ciclos. É o que a seleção prometia "
               f"({br(sel.loc['floresta', 'a'])}).",
               f"<b>Respondemos à pergunta sobre explicabilidade com uma árvore.</b> Uma árvore de três níveis imita o "
               f"escore da floresta com R² de {br(arv['fidelidade_r2'], 2)}. Na prática, a floresta ordena as armadilhas "
               "pela média do percentil nos últimos quatro ciclos.",
               "<b>A arquitetura saiu do papel.</b> Um único <font face='Courier'>docker compose up</font> sobe "
               "Mosquitto, PostgreSQL, MLflow, Airflow, FastAPI, Streamlit, o coletor simulado e o assinante MQTT. "
               f"Nesta demonstração o coletor publicou {mil(demo['leituras_mqtt'])} leituras reais de "
               f"{len(demo['mqtt_por_ciclo'])} ciclos e o Airflow gerou o ranking de cada um.",
               "<b>Fizemos o diagrama da arquitetura</b> pedido no feedback, no formato do exemplo do AVD.",
           ])]

    st += [P("1. O que estava combinado e o que foi feito", "h1"),
           P("A lista junta os próximos passos do relatório de 09/11 com o que o professor pediu em 10/11."),
           tabela(["Item", "Origem", "Situação"], [
               ["Validar o panorama de ferramentas com o professor", "Relatório 09/11", "Feito em 10/11: arquitetura "
                "validada (MQTT obrigatório entre coleta e modelo; Airflow e MLflow obrigatórios; FastAPI e Streamlit aceitos)"],
               ["Comparar vários modelos antes de definir o final", "Feedback 10/11", "Feito: 4 modelos e a persistência "
                "no mesmo pipeline, 13 janelas de seleção e teste final"],
               ["Árvore de decisão pela explicabilidade", "Feedback 10/11", "Feito: árvore explicativa da floresta "
                "(seção 3)"],
               ["Medição única no teste final", "Relatório 09/11", "Feito em 16/11 (seção 4)"],
               ["Diagrama da arquitetura completa", "Feedback 10/11", "Feito (seção 5)"],
               ["Diagrama de referência do AVD para o grupo", "Feedback 10/11", "Em parte: a Letícia enviou ao grupo, "
                "em 16/11, um diagrama de exemplo no estilo pedido; o documento do AVD em si não circulou"],
               ["Docker Compose, coletor com MQTT e DAG no Airflow", "Relatório 09/11", "Feito e rodado de ponta a ponta "
                "(seção 6)"],
               ["FastAPI e painel em Streamlit", "Panorama 09/11", "Feito: API só de leitura e painel com ranking, mapa, "
                "PEs, monitoramento e chegada das leituras"],
               ["Notebook de EDA e DAG do ETL", "CC da disciplina", "Em andamento: a EDA está em scripts; o ETL roda fora "
                "do Airflow"],
               ["Pendências com a GEVACZ", "Relatório 09/11", "Sem resposta: datas reais das EDLs, coordenadas do DS II, "
                "lacuna do DS IV, capacidade de campo"],
           ], [6.2 * cm, 2.8 * cm, 8.0 * cm])]

    linhas = []
    for m in ["floresta", "gradient_boosting", "logistica", "logistica_c_optuna", "arvore", "persistencia"]:
        r = tm[m]
        s = f"{br(sel.loc[m, 'a'])}" if m in sel.index else "·"
        v = f"{r['vence_persistencia_300']} de {r['ciclos']}" if m != "persistencia" else "·"
        linhas.append([NOME[m], s, br(r["acerto_300"]), br(r["acerto_100"]), br(r["auc"]), v])
    st += [P("2. Benchmark dos modelos", "h1"),
           P("O professor pediu para não fixar um modelo antes de comparar. Os quatro rodaram no mesmo pipeline, com as "
             "mesmas 18 variáveis e o mesmo protocolo temporal: treina com o passado, testa no ciclo seguinte à lacuna "
             "de dois ciclos. A regra de escolha foi definida antes do teste final: maior média do acerto nas 300 nas 13 "
             "janelas de seleção. Pela regra, a floresta ficou com o posto. A diferença para a logística e o gradient "
             "boosting é menor que a variação entre janelas, então os três empatam na prática."),
           tabela(["Modelo", "Seleção: acerto nas 300 (13 janelas)", "Teste final: acerto nas 300", "Acerto nas 100",
                   "AUC", "Vence a persistência"], linhas,
                  [4.4 * cm, 2.9 * cm, 2.4 * cm, 2.0 * cm, 1.6 * cm, 2.6 * cm], destaque=0),
           P("<b>Sobre a logística.</b> Era o baseline e foi a nossa proposta de produção em 09/11, por ser a mais simples "
             "de explicar. Acatamos o comentário: ela continua como baseline e a produção passa para a floresta, que tem a "
             "melhor média e não exige que a relação entre variáveis e risco seja linear. O C ajustado pelo Optuna não "
             "mudou nada no teste final.", "p"),
           P("<b>Sobre a árvore.</b> Como modelo de previsão ela perde: fica abaixo da logística em 12 das 13 janelas e "
             "é a pior das quatro no teste final. Por isso usamos a árvore para explicar, não para prever (seção 3).")]

    st += [PageBreak(), P("3. Explicabilidade: o que a floresta olha", "h1"),
           P(f"Ajustamos uma árvore de regressão de três níveis ao escore da floresta (modelo substituto). Ela reproduz "
             f"{br(arv['fidelidade_r2'] * 100, 0)}% da variação do escore. Quase todas as divisões usam a média do "
             "percentil da armadilha nos últimos quatro ciclos; a outra variável que aparece é o percentil máximo nesses "
             "ciclos. Em linguagem de campo: <b>a armadilha que vem ficando entre as piores continua entre as piores</b>, "
             "e um pico recente muito alto aumenta o risco. Isso bate com a ablação de 09/11, em que o histórico próprio "
             "carrega quase todo o sinal."),
           figura(GRAF / "arvore_explicativa.png", 17),
           P("Como ler: cada caixa divide as armadilhas por uma regra; o percentual é a parcela das linhas que passa por "
             "ali e o número de baixo é o risco médio previsto. À direita estão as armadilhas com média acima de 0,58, "
             "onde o risco previsto vai de 0,31 a 0,58, contra 0,24 na média geral.", "nota")]

    pe = tf["pe"]
    st += [P("4. Teste final (ciclos 50 a 57)", "h1"),
           P(f"Treino com as {mil(tf['n_treino'])} linhas até o ciclo 48; teste nas {mil(tf['n_teste'])} linhas dos ciclos 50 "
             f"a 57, cujo rótulo vem dos ciclos 52 a 59. {tf['armadilhas_teste_sem_historico']} armadilhas do teste "
             "não existiam no treino (bairros que entraram na rede em 2026). O script se recusa a rodar uma segunda vez."),
           figura(FIG / "teste_final_ciclos.png", 14.5),
           KeepTogether(tabela(["Ranking de PEs (onde instalar EDLs)", "Acerto nos 20", "Acerto nos 50", "AUC"], [
               [NOME["floresta"], br(pe["floresta"]["acerto_pe_20"]), br(pe["floresta"]["acerto_pe_50"]), br(pe["floresta"]["auc_pe"])],
               [NOME["logistica"], br(pe["logistica"]["acerto_pe_20"]), br(pe["logistica"]["acerto_pe_50"]), br(pe["logistica"]["auc_pe"])],
               [NOME["persistencia"], br(pe["persistencia"]["acerto_pe_20"]), br(pe["persistencia"]["acerto_pe_50"]),
                br(pe["persistencia"]["auc_pe"])],
               ["Alocação atual de EDLs (indicativa)", br(pe["edl_atual"]["acerto_pe_20"]), br(pe["edl_atual"]["acerto_pe_50"]),
                br(pe["edl_atual"]["auc_pe"])],
           ], [7.4 * cm, 2.8 * cm, 2.8 * cm, 2.0 * cm], destaque=0)),
           P("<b>Leitura.</b> Ao acaso, cerca de 24% das 300 primeiras estariam entre as piores; a floresta chega a "
             f"{br(fl['acerto_300'] * 100, 1)}%, mais que o dobro, e {br(fl['dif_persistencia_300'] * 100, 1)} pontos acima de "
             "repetir o último valor. Nos PEs, o ganho sobre a persistência aparece nos 20 primeiros. A alocação atual "
             "segue abaixo do acaso, mas continua só indicativa: a maioria das datas de instalação é imputada e a EDL "
             "reduz os ovos ao redor.", "p"),
           P(f"<b>Ressalvas.</b> A AUC de treino da floresta ({br(fl['auc_treino'])}) fica {br(fl['auc_treino'] - fl['auc'], 2)} "
             "acima da de teste, a mesma distância vista na seleção, sem piora no teste. Os ciclos 50, 52, 54 e 56 já "
             "tinham sido olhados na primeira rodada de 17 janelas, antes de a regra existir; o teste realmente novo serão "
             "os próximos ciclos de 2026 que a GEVACZ enviar.", "nota")]

    st += [P("5. Arquitetura", "h1"),
           P("O diagrama segue o caminho do dado. A leitura feita em campo entra pelo coletor, passa pelo MQTT e só então "
             "chega ao banco e ao modelo; a FastAPI aparece apenas entre o banco e o painel, como o professor indicou. "
             "O diagrama está na página seguinte, girado para caber em tamanho legível."),
           tabela(["Serviço", "Tecnologia", "Papel", "Entrada e saída"], [
               ["Coletor", "Python + paho-mqtt", "Reproduz leitura a leitura os ciclos reais (o embarcado simulado)",
                "painel.csv -> MQTT"],
               ["Broker", "Eclipse Mosquitto 2", "Fila entre a coleta e o modelo (QoS 1)", "tópico ovitrampa/&lt;DS&gt;/&lt;id&gt;"],
               ["Assinante", "Python + SQLAlchemy", "Grava cada leitura sem duplicar (chave id, ano, ciclo)", "MQTT -> leitura"],
               ["Banco", "PostgreSQL 16", "Leituras, cadastro, rankings e monitoramento", "tabelas"],
               ["Orquestração", "Airflow 3.3", "Detecta ciclo novo, gera ranking, mede o acerto quando o rótulo chega",
                "banco + MLflow -> banco"],
               ["Modelos", "MLflow 3", "Registra o modelo e marca a versão em produção com o alias champion",
                "treino -> registro"],
               ["API", "FastAPI", "Só leitura, serve o painel", "banco -> JSON"],
               ["Painel", "Streamlit", "Ranking, mapa, PEs, monitoramento e leituras chegando", "API -> tela"],
           ], [2.3 * cm, 3.2 * cm, 7.0 * cm, 4.5 * cm]),
           P("O PostGIS do panorama não entrou: a vizinhança de 500 m já é calculada em Python, e a imagem "
             "postgis/postgis:16 só é publicada para amd64 (conferido em 16/11), o que obrigaria a emular no Mac.", "nota")]

    st += [PageBreak(), diagrama(), PageBreak()]

    mon_linhas = [[str(int(r.t)), br(r.acerto_300), br(r.acerto_100), br(r.auc), mil(int(r.n))] for r in mon.itertuples()]
    st += [P("6. Demonstração ponta a ponta", "h1"),
           P(f"Com o Compose no ar, a carga inicial gravou o histórico até o ciclo 55 e o treino registrou "
             f"<font face='Courier'>{demo['modelo']}</font> com tudo o que já tinha rótulo. Depois o coletor publicou os "
             f"ciclos {', '.join(map(str, demo['mqtt_por_ciclo']))} pelo MQTT, {mil(demo['leituras_mqtt'])} leituras no "
             "total. A cada ciclo fechado, a DAG <font face='Courier'>ovitrampa_ciclo</font> gerou o ranking das "
             "armadilhas e dos PEs. Quando o ciclo t+2 chegou, a mesma DAG mediu o acerto do ranking de t:"),
           tabela(["Ciclo t do ranking", "Acerto nas 300", "Acerto nas 100", "AUC", "Armadilhas avaliadas"], mon_linhas,
                  [3.4 * cm, 3.0 * cm, 3.0 * cm, 2.4 * cm, 3.6 * cm]),
           P("Esses ciclos fazem parte do teste final, que já foi medido; aqui eles servem para mostrar o pipeline "
             "funcionando, não como uma terceira medida. Nos ciclos novos de 2026, o mesmo monitoramento será o segundo "
             "teste, em dado que ninguém viu.", "nota")]
    for nome, leg in [("tela_airflow.png", "DAG ovitrampa_ciclo no Airflow: verificar ciclo novo, gerar ranking, monitorar."),
                      ("tela_painel.png", "Painel em Streamlit lendo a API: ciclo, capacidade de campo e lista. O mapa "
                       "aparece desfocado aqui porque cada ponto é uma armadilha em residência."),
                      ("tela_painel_monitoramento.png", "Painel: acerto de cada ranking quando o rótulo chega e as "
                       "leituras chegando pelo MQTT (F e E são coletas não realizadas, sem contagem)."),
                      ("tela_mlflow.png", "Modelo registrado no MLflow com o alias champion.")]:
        if (FIG / nome).exists():
            st += [KeepTogether([figura(FIG / nome, 16), P(leg, "nota")])]

    st += [P("Trechos de código", "h1"),
           P("O coletor publica cada leitura real no tópico do seu distrito, sem nome, matrícula nem endereço:"),
           codigo('''
for r in g.itertuples():                       # leituras do ciclo, em ordem de data
    msg = json.dumps(payload(r))                 # id, ciclo, data, ovos, código OBS
    cli.publish(f"ovitrampa/{r.ds}/{r.id}", msg, qos=1).wait_for_publish()
fim = {"t": int(t), "ano": ano, "ciclo": ciclo}
cli.publish("ovitrampa/controle/ciclo_fechado", json.dumps(fim), qos=1)
'''),
           P("O assinante grava sem duplicar, porque o QoS 1 pode entregar a mesma mensagem duas vezes:"),
           codigo('''
INSERT INTO leitura (id, ano, ciclo, t, ds, dt_coleta, n_ovos, obs, leitura_valida, origem)
VALUES (:id, :ano, :ciclo, :t, :ds, :dt_coleta, :n_ovos, :obs, :leitura_valida, 'mqtt')
ON CONFLICT (id, ano, ciclo) DO UPDATE SET n_ovos = EXCLUDED.n_ovos, ...
'''),
           P("A DAG do Airflow, com as tarefas rodando no ambiente do projeto:"),
           codigo('''
verificar = BashOperator(task_id="verificar_ciclo_novo",
                         bash_command=f"{PY} pipeline.inferencia verificar",
                         skip_on_exit_code=99)     # sem ciclo novo: pula o resto
ranking   = BashOperator(task_id="gerar_ranking", bash_command=f"{PY} pipeline.inferencia ranking")
monitorar = BashOperator(task_id="monitorar", bash_command=f"{PY} pipeline.inferencia monitorar")
verificar >> ranking >> monitorar
''')]

    st += [P("7. Requisitos da disciplina", "h1"),
           tabela(["Requisito", "Situação em 16/11"], [
               ["Bootstrap dataset + aquisição por embarcado simulado + MQTT + persistência", "Atendido e rodado"],
               ["Pipeline em Airflow + notebook de EDA e preparação", "Em parte: as DAGs de inferência e de treino rodam; "
                "o ETL e a preparação ainda rodam fora do Airflow; notebook de EDA pendente"],
               ["Baseline com MLflow", "Atendido (logística)"],
               ["Três ou mais modelos com visualizações", "Atendido (benchmark desta sprint)"],
               ["Otimização de hiperparâmetros", "Atendido (Optuna aninhado, 09/11)"],
               ["Validação cruzada e sobreajuste", "Atendido (13 blocos temporais, AUC treino × teste)"],
               ["Integração do modelo ao pipeline e inferência sobre dados novos", "Atendido e rodado nesta sprint"],
               ["Docker Compose com tudo num comando", "Atendido e rodado nesta sprint"],
               ["Dashboard com inferências e monitoramento", "Atendido (Streamlit + FastAPI)"],
               ["Apresentação da solução completa", "Na entrega final"],
           ], [10.0 * cm, 7.0 * cm])]

    st += [P("8. Próxima sprint", "h1"),
           lista(["Notebook de EDA e preparação (requisito da disciplina) e uma DAG para o ETL das planilhas.",
                  "Monitorar a mudança dos dados (distribuição das variáveis por ciclo) no painel, além do acerto.",
                  "Teste automatizado do Compose de ponta a ponta (hoje foi rodado e conferido à mão).",
                  "Preparar o segundo teste para quando a GEVACZ enviar os próximos ciclos de 2026.",
                  "Cobrar da GEVACZ as datas reais das EDLs e a capacidade de campo, que fixa o N da lista."]),
           P("Perguntas ao orientador", "h1"),
           lista(["A troca da logística pela floresta em produção, com a árvore como explicação, atende ao que foi pedido?",
                  "O diagrama mostra o que se espera, ou falta algum nível de detalhe (portas, formatos, volumes)?",
                  "Um resultado negativo bem medido (a vizinhança não ajuda; o autômato celular fica como hipótese testada) "
                  "conta como entrega? Essa resposta define as próximas semanas."])]

    st += [P("Roteiro para a conversa com o professor (cerca de 5 minutos)", "h1"),
           lista(["<b>Benchmark:</b> os quatro modelos rodaram no mesmo pipeline. Três empatam; escolhemos a floresta "
                  "pela regra definida antes do teste.",
                  f"<b>Teste final:</b> medido uma vez. {br(fl['acerto_300'] * 100, 1)}% de acerto nas 300, contra "
                  f"{br(pr['acerto_300'] * 100, 1)}% de repetir o último valor e 24% ao acaso.",
                  "<b>Explicabilidade:</b> mostrar a árvore. A floresta prioriza quem vem ficando entre as piores nos "
                  "últimos dois meses.",
                  "<b>Arquitetura:</b> mostrar o diagrama e seguir a seta do dado, do campo ao painel. O MQTT liga a coleta "
                  "ao modelo; a FastAPI só serve o painel.",
                  "<b>Demonstração:</b> abrir o painel e o Airflow com o Compose no ar.",
                  "<b>Fechar com as perguntas ao orientador</b> (fim da seção 8)."])]
    return st


if __name__ == "__main__":
    if "--foto" in sys.argv:
        foto_pipeline()
    d = ler()
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="Relatório da sprint · Grupo 4", author="Grupo 4")
    doc.build(montar(d), onFirstPage=rodape, onLaterPages=rodape)
    print(SAIDA)
