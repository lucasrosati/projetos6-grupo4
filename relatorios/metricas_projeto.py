"""Gera relatorios/metricas_projeto_2026-11-24.pdf: o que é cada métrica, para que usamos e como usamos.

Números lidos de resultados/; os da partição de validação (ROC e matriz de confusão), que só existiam dentro dos PNGs,
são recalculados aqui com avaliar_validacao(). A partição de teste é descartada na leitura (sem_teste_final).
Uso: uv run python relatorios/metricas_projeto.py
"""
import json
import sys
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import CondPageBreak, KeepTogether, SimpleDocTemplate
from sklearn.metrics import roc_auc_score

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "modelagem")]
import graficos as G  # noqa: E402
from avaliacao import PROC, ajustar_e_pontuar, avaliar_validacao, fabricas, sem_teste_final  # noqa: E402
from explicacao_professor import NOME, S, P, br, figura, lista, mil, rodape  # noqa: E402
from explicacao_professor import tabela as _tabela  # noqa: E402
S["h1"].keepWithNext = True

RES, FIG, GRAF = Path("resultados"), Path("relatorios/figuras"), Path("resultados/graficos")
SAIDA = Path("relatorios/metricas_projeto_2026-11-24.pdf")
ORDEM = ["floresta", "logistica", "gradient_boosting", "arvore", "persistencia"]
N = 300


def tabela(*a, **k):
    t = _tabela(*a, **k)
    t.spaceAfter = 8
    if len(a[1]) <= 6:
        t.setStyle([("NOSPLIT", (0, 0), (-1, -1))])  # tabela curta não quebra entre páginas
    return t


def exemplo(modelo, val, feats, t=42):
    """Escore e alvo no ciclo t da validação, conferidos na origem, e quatro casos sem ID (um de cada tipo)."""
    painel = pd.read_csv(PROC / "painel.csv", low_memory=False, usecols=["id", "t", "n_ovos", "leitura_valida"])
    ovos = painel[painel["leitura_valida"]]
    cortes = ovos.groupby("t")["n_ovos"].quantile(0.75)
    g = val[val["t"] == t].merge(ovos.loc[ovos["t"] == t + 2, ["id", "n_ovos"]], on="id", validate="1:1")
    assert len(g) == (val["t"] == t).sum() and ((g["n_ovos"] > cortes[t + 2]).astype(int) == g["y"]).all()
    arvores = [a.predict_proba(modelo[:-1].transform(g[feats]))[:, 1] for a in modelo[-1].estimators_]
    assert abs(sum(arvores) / len(arvores) - g["escore"]).max() < 1e-9  # escore = média das árvores
    g["pos"] = g["escore"].rank(ascending=False, method="first").astype(int)
    g = g.sort_values("pos")
    perdidas = g[(g["pos"] > N) & (g["y"] == 1)]
    casos = [g[g["y"] == 1].iloc[0], g[g["y"] == 0].iloc[0], perdidas.iloc[len(perdidas) // 2], g[g["y"] == 0].iloc[-1]]
    prim = [a[g.index[0]] for a in arvores]
    return {"t": t, "corte": cortes[t + 2], "lidas": int((ovos["t"] == t + 2).sum()), "n": len(g), "casos": casos,
            "arvores": len(arvores), "min1": min(prim), "max1": max(prim), "e1": g["escore"].iloc[0],
            "e300": g["escore"].iloc[N - 1], "e300s": val.groupby("t")["escore"].apply(lambda x: x.nlargest(N).iloc[-1]), "folha": modelo[-1].min_samples_leaf,
            "corte_min": cortes[cortes.index < 50].min(), "corte_max": cortes[cortes.index < 50].max()}


def validacao():
    """Curvas, matrizes e AUC da partição de validação (t 42 a 47), por modelo."""
    df = sem_teste_final(pd.read_csv(PROC / "bootstrap.csv"))
    feats = [f for g in json.loads((PROC / "bootstrap_ficha.json").read_text())["features"].values() for f in g]
    treino, val = df[df["particao"] == "treino"], df[df["particao"] == "validacao"]
    v = {"n": len(val), "pos": int(val["y"].sum()), "ciclos": val["t"].nunique(),
         "auc_media4": roc_auc_score(treino["y"], treino["pct_media4"])}
    for m in ORDEM:
        _, met, cur = avaliar_validacao(df, feats, fabricas()[m])
        tn, fp, fn, tp = (int(x) for x in cur["matriz"].ravel())
        v[m] = met | cur | {"tn": tn, "fp": fp, "fn": fn, "tp": tp, "sens": tp / (tp + fn), "alarme": fp / (fp + tn)}
        assert tp + fp == N * v["ciclos"] and abs(tp / (tp + fp) - met["val_acerto_300"]) < 1e-9
    modelo, _, s = ajustar_e_pontuar(treino, val, feats, fabricas()["floresta"])
    v["ex"] = exemplo(modelo, val.assign(escore=s), feats)
    v["limiar"] = pd.Series(s >= 0.5).groupby(val["t"].to_numpy()).sum()  # marcadas por ciclo no corte 0,5
    return v


def fig_roc(v, destino):
    fig, ax = plt.subplots(figsize=(6.4, 5.2))
    ax.plot([0, 1], [0, 1], color=G.TINTA2, lw=1, ls="--", label="Acaso (AUC 0,5)")
    for m in ("persistencia", "floresta"):
        c = v[m]
        ax.plot(c["fpr"], c["tpr"], color=G.COR[m], lw=2, label=f"{G.NOME[m]} (AUC {br(c['val_auc'])})")
        ax.plot(c["alarme"], c["sens"], marker=G.MARCA[m], ms=10, color=G.COR[m], mec=G.FUNDO, mew=2, ls="none")
    f, p = v["floresta"], v["persistencia"]
    seta = {"arrowstyle": "-", "color": G.TINTA2, "lw": 0.8, "relpos": (0, 0.5)}
    for c, rot, xy in [(f, "floresta", (0.24, 0.21)), (p, "persistência", (0.24, 0.07))]:
        ax.annotate(f"300 por ciclo, {rot}: acha {br(c['sens'] * 100, 0)}%\ncom {br(c['alarme'] * 100, 0)}% de falso alarme",
                    (c["alarme"], c["sens"]), xytext=xy, fontsize=8.5, color=G.TINTA, va="center", arrowprops=seta)
    ax.set_title("Curva ROC na validação e o ponto em que operamos")
    ax.set_xlabel("Taxa de falsos positivos (falso alarme)")
    ax.set_ylabel("Taxa de verdadeiros positivos (sensibilidade)")
    ax.set_xlim(0, 1), ax.set_ylim(0, 1)
    ax.xaxis.set_major_formatter(G.EIXO_BR), ax.yaxis.set_major_formatter(G.EIXO_BR)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 0.26), fontsize=8.5)
    fig.tight_layout()
    fig.savefig(destino, dpi=170)
    plt.close(fig)


def montar(v):
    jan = pd.read_csv(RES / "etapas3_4_janelas.csv")
    comp = pd.read_csv(RES / "etapas3_4_comparacoes.csv").set_index(["base", "alvo", "metrica"])
    tf = json.loads((RES / "teste_final.json").read_text())
    tfc = pd.read_csv(RES / "teste_final_ciclos.csv")
    arv = json.loads((RES / "arvore_explicativa.json").read_text())
    mon = pd.DataFrame(json.loads((RES / "pipeline_demo.json").read_text())["monitoramento"])
    pe = pd.read_csv(RES / "pe_janelas.csv").groupby("modelo").mean()
    regra = pd.read_csv(RES / "regra_simples_janelas.csv")
    regra = regra[regra["modelo"] == "media4"].mean(numeric_only=True)
    hc = pd.read_csv(RES / "historico_curto.csv")
    hc = hc[(hc["estrato"] == "curto") & (hc["corte"] == 6) & (hc["modelo"] == "floresta")].iloc[0]
    g = jan.groupby("modelo").agg(a=("acerto_300", "mean"), dp=("acerto_300", "std"), a1=("acerto_100", "mean"),
                                  auc=("auc", "mean"), tr=("auc_treino", "mean"))
    nj, base_jan, n_med = jan["k"].nunique(), jan["taxa_pos_teste"].mean(), jan["n_teste"].mean()
    tm = tf["modelos"]
    tx = tfc["taxa_pos"].mean()
    fl, pr, fv, pv = tm["floresta"], tm["persistencia"], v["floresta"], v["persistencia"]
    vs = lambda alvo, met="acerto_300", b="persistencia": comp.loc[(b, alvo, met)]  # noqa: E731
    fp300 = vs("floresta")
    teto = N * v["ciclos"] / v["pos"]
    st = []

    st += [P("Como usamos as métricas", "titulo"),
           P("Grupo 4 · Projetos 6 · CESAR School · Priorização de ovitrampas no Recife · "
             f"{date(2026, 11, 24).strftime('%d/%m/%Y')}", "sub"),
           P("Este documento explica cada métrica do projeto em três partes: que pergunta ela responde, para que serve aqui "
             "e como é calculada no nosso código. Os números já estavam medidos, salvo os marcados \"calculado "
             "para este documento\". O teste final não foi medido de novo.")]

    st += [P("1. Resumo", "h1"),
           P("O modelo dá a cada ovitrampa um <b>escore</b> entre 0 e 1. O escore maior vai para o topo da lista. O que "
             "queremos prever (o <b>alvo</b>) é 0 ou 1: vale 1 se, dois ciclos depois, a contagem de ovos da armadilha ficar "
             f"entre as maiores do ciclo (acima do percentil 75). Cerca de {br(base_jan * 100, 0)}% das linhas valem 1. A equipe de campo só "
             "visita o começo da lista. Por isso a métrica principal olha o começo da lista, e a ROC entra como apoio."),
           tabela(["Métrica", "Pergunta que responde", "Para que usamos", "Papel"], [
               ["Acerto nas 300 (e nas 100)", "Das 300 primeiras da lista, quantas eram mesmo as piores?",
                "Escolher modelo, variáveis e hiperparâmetros; teste final; monitoramento", "<b>Principal</b>: decide"],
               ["Curva ROC e AUC", "A lista inteira está bem ordenada?",
                "Conferir a comparação, medir sobreajuste, avaliar PEs e grupos pequenos, monitorar", "Secundária: confere"],
               ["Matriz de confusão", "O que acertamos e o que perdemos ao marcar 300 por ciclo?",
                "Mostrar o custo da regra de decisão na validação", "Explica"],
               ["AUC no treino menos AUC no teste", "O modelo decorou o passado?", "Análise de sobreajuste", "Confere"],
               ["Vitórias por janela e teste de sinais", "O ganho se repete ou foi sorte de um ciclo?",
                "Comparar dois modelos nas mesmas janelas", "Confere"],
               ["Acerto nos 20 e nos 50 PEs, AUC por PE", "A lista de pontos estratégicos acerta onde agir?",
                "Ligar o modelo à decisão de instalar EDL", "Decisão real"],
               ["R² da árvore explicativa", "A árvore imita bem a floresta?", "Explicabilidade", "Explica"],
           ], [3.6 * cm, 4.8 * cm, 5.6 * cm, 3.0 * cm], destaque=0)]

    e = v["ex"]
    rot = ["Acerto", "Falso alarme", "Perdida", "Descartada certo"]
    st += [CondPageBreak(5 * cm), P("2. De onde vêm o escore e o 0 ou 1", "h1"),
           P("<b>Resposta curta.</b> Quem dá o escore é o modelo, com o que já se sabe no ciclo t. Quem decide o 0 ou 1 é a contagem de ovos real, dois "
             "ciclos depois. O modelo nunca escolhe quem é 0 e quem é 1: ele aprende com os casos em que a resposta já é conhecida."),
           tabela(["", "Quem define", "Quando", "Valores"], [
               ["<b>Escore</b>", "A floresta, com 18 variáveis conhecidas no ciclo t", "No ciclo t", "Qualquer número entre 0 e 1"],
               ["<b>Alvo</b> (0 ou 1)", "A contagem real de ovos, comparada com o p75 do ciclo", "Só quando o ciclo t+2 é lido", "0 ou 1"],
               ["<b>Marca</b> (visitar ou não)", "A nossa regra: as 300 de maior escore", "No ciclo t", "Marcada ou não marcada"],
           ], [3.6 * cm, 6.6 * cm, 3.6 * cm, 3.2 * cm]),
           P("<b>Como o alvo é atribuído</b> (etl/bootstrap.py):"),
           lista(["Para cada ciclo, juntamos todas as leituras válidas da cidade e achamos o percentil 75: o número de ovos que só "
                  "cerca de um quarto das armadilhas ultrapassa.",
                  "A linha da armadilha no ciclo t recebe <b>1</b> se a contagem dela no ciclo t+2 for maior que o p75 do ciclo t+2, e <b>0</b> "
                  "se for igual ou menor.",
                  f"O corte muda a cada ciclo. Até o ciclo 49 ele foi de {br(e['corte_min'], 0)} a {br(e['corte_max'], 0)} ovos. Assim, uma época de muitos ovos "
                  "não transforma a cidade inteira em 1.",
                  "Se a armadilha não foi lida no ciclo t+2, a linha fica <b>sem alvo</b> e não entra no treino nem na medida. Coleta que "
                  "não aconteceu nunca vira 0."]),
           P("<b>Como o escore é atribuído</b> (floresta aleatória):"),
           lista(["<b>Treino.</b> A floresta recebe as linhas antigas, com as 18 variáveis e o 0 ou 1 já conhecido. As variáveis são histórico da "
                  "armadilha, vizinhança, operação, EDL, posição e época do ano. Ela monta "
                  f"{e['arvores']} árvores de perguntas, cada uma com uma amostra diferente das linhas e variáveis sorteadas a cada pergunta.",
                  "<b>Uma árvore.</b> A armadilha responde às perguntas (por exemplo, \"a média do percentil nos últimos 4 ciclos passa de 0,58?\") até "
                  f"cair num grupo final com pelo menos {e['folha']} linhas do treino. A nota da árvore é a fração dessas linhas que era 1.",
                  f"<b>A floresta.</b> O escore é a média das {e['arvores']} notas. Conferimos: a média das árvores bate com o escore em todas as "
                  f"{mil(e['n'])} linhas do ciclo {e['t']}. Na primeira da lista, as notas foram de {br(e['min1'], 2)} a {br(e['max1'], 2)} e a média deu "
                  f"{br(e['e1'], 2)}.",
                  "<b>Dado faltante</b> entra como a mediana do treino."]),
           P("Nos outros modelos o escore muda de origem: na logística é uma soma ponderada das variáveis levada para a faixa de 0 a 1; "
             "na árvore única é a fração de 1 no grupo final; no gradient boosting é a soma de árvores levada para a faixa de 0 a 1; na persistência "
             "é o próprio percentil da armadilha no ciclo t.", "nota"),
           P(f"<b>Quatro casos reais</b>, sem identificação. O modelo deu o escore no ciclo {e['t']} e a resposta veio no ciclo {e['t'] + 2}. "
             f"Nesse ciclo, o p75 das {mil(e['lidas'])} leituras da cidade foi {br(e['corte'], 2)} ovos (calculado para este documento)."),
           tabela(["Caso", "Escore", "Posição", "Marcada?", f"Ovos no ciclo {e['t'] + 2}", "Alvo", "Resultado"],
                  [[chr(65 + i), br(c["escore"]), f"{mil(int(c['pos']))}ª", "sim" if c["pos"] <= N else "não",
                    br(c["n_ovos"], 0), int(c["y"]), rot[i]] for i, c in enumerate(e["casos"])],
                  [1.5 * cm, 2.0 * cm, 2.4 * cm, 2.4 * cm, 3.2 * cm, 1.7 * cm, 3.8 * cm]),
           P(f"O caso B mostra que escore alto não garante 1, e o C que escore baixo não garante 0. Também não há corte fixo no escore: no "
             f"ciclo {e['t']}, a 300ª da lista tinha escore {br(e['e300'])}; nos seis ciclos da validação, de {br(e['e300s'].min())} a "
             f"{br(e['e300s'].max())} (calculado para este documento). Varia pouco, mas é resultado da "
             "regra das 300, não um limite que escolhemos.", "nota")]
    for c, (pos_ok, y) in zip(e["casos"], [(True, 1), (True, 0), (False, 1), (False, 0)]):
        assert (c["pos"] <= N) == pos_ok and c["y"] == y

    st += [P("3. Onde cada medida é feita", "h1"),
           P("Uma métrica só vale com o conjunto em que foi medida. Usamos três. Em todos, o modelo treina com o passado e é "
             "medido depois, com lacuna de dois ciclos porque o alvo de uma linha só é conhecido dois ciclos depois. Nunca sorteamos linhas: isso misturaria "
             "passado e futuro."),
           figura(FIG / "janelas_temporais.png", 11.5),
           tabela(["Conjunto", "Ciclos", "Serve para", "AUC da floresta", "Acerto nas 300 da floresta"], [
               [f"Seleção ({nj} janelas)", f"{jan['k'].min()} a {jan['k'].max()}, de 2 em 2", "Escolher tudo",
                f"{br(g.loc['floresta', 'auc'])} (média)", f"{br(g.loc['floresta', 'a'])} (média)"],
               ["Validação", "42 a 47", "Curva ROC e matriz de confusão (um treino só, até o ciclo 39)",
                br(fv["val_auc"]), br(fv["val_acerto_300"])],
               ["Teste final", f"{tf['ciclos_t'][0]} a {tf['ciclos_t'][-1]}", "Medir uma vez, em 16/11, com tudo já escolhido",
                f"{br(fl['auc'])} (média)", f"{br(fl['acerto_300'])} (média)"],
           ], [3.2 * cm, 2.9 * cm, 5.1 * cm, 2.8 * cm, 3.0 * cm]),
           P(f"Atenção: o {br(fv['val_acerto_300'])} da validação e o {br(fl['acerto_300'])} do teste final são iguais por "
             "coincidência de arredondamento. São ciclos e treinos diferentes. A validação também usa ciclos que entram na "
             "seleção (42, 44 e 46), então não é um teste independente.", "nota")]

    st += [P("4. Acerto nas 300: a métrica principal", "h1"),
           P("<b>O que é.</b> Em cada ciclo, ordenamos as armadilhas pelo escore, pegamos as 300 primeiras e contamos a "
             "fração que de fato ficou acima do percentil 75 dois ciclos depois. Nos livros aparece como <i>precision@k</i>, "
             "com k = 300. O acerto nas 100 é a mesma conta com uma lista menor."),
           P("<b>Para que usamos.</b> É a métrica que decide: escolheu a floresta, julgou a ablação, o raio da vizinhança, o "
             "clima e os cenários de data das EDLs, foi o objetivo do Optuna e abre o monitoramento."),
           P(f"<b>Por que ela.</b> A decisão real usa só o topo. Num ciclo com cerca de {mil(round(n_med))} armadilhas, as 300 "
             f"são {br(300 / n_med * 100, 0)}% da lista. Errar a ordem das últimas não muda nada no campo. O 300 ainda é uma suposição nossa: "
             "falta a GEVACZ informar a capacidade real por quinzena."),
           tabela(["Modelo", f"Seleção: acerto nas 300 ({nj} janelas)", "Vence a persistência (seleção)",
                   "Teste final: acerto nas 300", "Teste final: acerto nas 100"],
                  [[NOME[m], f"{br(g.loc[m, 'a'])} ± {br(g.loc[m, 'dp'])}",
                    f"{int(vs(m)['vitorias'])} de {nj}" if m != "persistencia" else "·",
                    br(tm[m]["acerto_300"]), br(tm[m]["acerto_100"])] for m in ORDEM],
                  [5.0 * cm, 3.6 * cm, 3.0 * cm, 2.7 * cm, 2.7 * cm], destaque=0),
           P(f"<b>Como ler.</b> No teste final, de cada 300 armadilhas marcadas pela floresta, cerca de "
             f"{round(300 * fl['acerto_300'])} estavam entre as piores. Repetir o último valor (persistência) acerta "
             f"{round(300 * pr['acerto_300'])}. Sortear acertaria {round(300 * tx)}. A referência que importa é a persistência, não "
             f"o sorteio: o ganho é de {br(fl['dif_persistencia_300'] * 100, 1)} pontos."),
           P(f"O acerto nas 100 é maior porque o topo é onde o modelo tem mais certeza. Ele varia mais de um ciclo para outro, "
             "já que uma armadilha muda 1 ponto, e por isso não decide.", "nota")]

    st += [P("5. Curva ROC e AUC", "h1"),
           P("<b>O que é.</b> Imagine descer pela lista, do maior escore para o menor, marcando uma armadilha por vez. Cada "
             "armadilha que de fato ficou acima do p75 faz a curva subir (sensibilidade). Cada uma que não ficou faz a curva andar para a direita "
             "(falso alarme). A lista perfeita sobe até 1 antes de andar. O sorteio segue a diagonal."),
           P("<b>AUC</b> é a área embaixo da curva. Tem uma leitura direta: sorteie uma armadilha que ficou acima do p75 e uma "
             f"que não ficou; a AUC é a chance de o modelo dar escore maior à primeira. Na validação, a floresta acerta "
             f"{br(fv['val_auc'] * 100, 0)}% desses pares e a persistência {br(pv['val_auc'] * 100, 0)}%. O sorteio acerta 50%."),
           KeepTogether([figura(FIG / "roc_ponto_operacao.png", 10),
                         P("Os pontos marcam a nossa regra (300 por ciclo). O uso real do modelo fica no canto esquerdo da curva; o "
                           "resto descreve uma lista maior do que a equipe consegue visitar.", "nota")]),
           P("<b>Como usamos, caso a caso:</b>"),
           tabela(["Uso da AUC", "Por que a AUC ali", "Onde"], [
               ["Comparar modelos nas 13 janelas", "Confere se o ganho no topo vem de uma lista melhor no todo. Todos vencem a "
                f"persistência em {int(vs('floresta', 'auc')['vitorias'])} de {nj} janelas", "avaliacao.py"],
               ["Curva ROC dos 5 modelos", "Visualização pedida na disciplina; mostra que os quatro modelos quase coincidem",
                "graficos.py"],
               ["AUC no treino menos no teste", "Mede sobreajuste sem depender do corte de 300 (seção 7)", "avaliacao.py"],
               ["AUC por PE", "São só cerca de 170 PEs por ciclo; a AUC usa todos (seção 9)", "pe.py"],
               ["Armadilhas com histórico curto", f"Com {int(hc['linhas'])} linhas não existem \"300 primeiras\". Aqui a AUC é a métrica "
                f"principal: a vizinhança soma {br(hc['dif_auc'], 3, True)}, com IC95% de {br(hc['dif_ic95_inf'])} a "
                f"{br(hc['dif_ic95_sup'], 3, True)}, que inclui zero", "historico_curto.py"],
               ["Linhas com data de EDL imprecisa ou não", "Compara grupos de tamanhos diferentes", "cenarios_edl.py"],
               ["Cada variável sozinha, no treino", f"Mostra quanto sinal há em uma variável. A média do percentil em 4 ciclos tem "
                f"AUC {br(v['auc_media4'])} sozinha", "eda_preparacao.ipynb"],
               ["Monitoramento na DAG", f"Nos ciclos {mon['t'].min()} a {mon['t'].max()} da demonstração: "
                f"{br(mon['auc'].min())} a {br(mon['auc'].max())}", "inferencia.py"],
           ], [4.2 * cm, 9.0 * cm, 3.8 * cm])]
    st += [P("<b>Por que a ROC não decide.</b> Ela dá o mesmo peso para a lista inteira. Dois exemplos nossos, nas 13 janelas de "
             "seleção:"),
           lista([f"Floresta e árvore têm AUC parecida ({br(g.loc['floresta', 'auc'])} e {br(g.loc['arvore', 'auc'])}), mas no topo a floresta "
                  f"acerta {br(g.loc['floresta', 'a'])} e a árvore {br(g.loc['arvore', 'a'])}.",
                  f"A regra sem treino (média do percentil em 4 ciclos) tem AUC {br(regra['auc'])}, quase igual à da floresta. "
                  f"No topo ela acerta {br(regra['acerto_300'])}. A floresta fica {br((g.loc['floresta', 'a'] - regra['acerto_300']) * 100, 1)} ponto acima."])]

    st += [CondPageBreak(9 * cm), P("6. Matriz de confusão", "h1"),
           P(f"<b>O que é.</b> Para a matriz é preciso transformar o escore em \"marcada\" ou \"não marcada\". Nossa regra não é cortar em "
             f"0,5: é marcar as 300 de maior escore em cada ciclo. Na validação são {v['ciclos']} ciclos, {mil(N * v['ciclos'])} "
             f"marcações e {mil(v['n'])} linhas."),
           tabela(["Floresta, validação", "Não marcada", "Marcada"], [
               ["Não ficou acima do p75", f"{mil(fv['tn'])} (certo)", f"{mil(fv['fp'])} (falso alarme)"],
               ["Ficou acima do p75", f"{mil(fv['fn'])} (perdida)", f"{mil(fv['tp'])} (acerto)"],
           ], [6.0 * cm, 5.0 * cm, 5.0 * cm], destaque=1),
           P("<b>Como usamos.</b> Ela mostra o custo da regra e liga as outras duas métricas:"),
           lista([f"<b>Acerto nas 300</b> (precisão): {mil(fv['tp'])} / {mil(fv['tp'] + fv['fp'])} = {br(fv['val_acerto_300'])}.",
                  f"<b>Sensibilidade</b> (altura na ROC): {mil(fv['tp'])} / {mil(v['pos'])} = {br(fv['sens'])}. O teto com 300 por ciclo "
                  f"é {br(teto)}, porque há {mil(v['pos'])} positivos e só {mil(N * v['ciclos'])} marcações. Aumentar esse teto depende de "
                  "equipe, não de modelo.",
                  f"<b>Falso alarme</b> (posição horizontal na ROC): {mil(fv['fp'])} / {mil(fv['fp'] + fv['tn'])} = {br(fv['alarme'])}.",
                  f"<b>Contra a persistência</b>, com o mesmo número de visitas: {fv['tp'] - pv['tp']} acertos a mais em "
                  f"{v['ciclos']} ciclos ({mil(fv['tp'])} contra {mil(pv['tp'])})."]),
           P("Como todos os modelos marcam a mesma quantidade (1.800), a matriz ordena os modelos igual ao acerto nas 300. Ela não é uma "
             "evidência a mais, é outra forma de ver o mesmo resultado.", "nota")]
    assert N * v["ciclos"] == 1800

    st += [P("7. Sobreajuste: AUC no treino contra AUC no teste", "h1"),
           P("<b>Para que usamos.</b> Se o modelo vai muito melhor nos dados que viu do que nos que não viu, ele decorou. Medimos "
             "a AUC dos dois lados em cada janela e comparamos as médias."),
           KeepTogether([figura(GRAF / "sobreajuste_auc_treino_teste.png", 10.5),
                         P(f"A floresta tem a maior distância ({br(g.loc['floresta', 'tr'] - g.loc['floresta', 'auc'], 3, True)}) e a logística quase "
                           f"nenhuma ({br(g.loc['logistica', 'tr'] - g.loc['logistica', 'auc'], 3, True)}). No teste final a distância da floresta foi "
                           f"{br(fl['auc_treino'] - fl['auc'], 3, True)}: há um pouco de sobreajuste. A AUC de teste passou de {br(g.loc['floresta', 'auc'])} na seleção "
                           f"para {br(fl['auc'])} no teste final, queda menor que o desvio entre janelas ({br(jan[jan.modelo == 'floresta']['auc'].std())}).", "nota")])]

    st += [CondPageBreak(10 * cm), P("8. O ganho é regular? Média, desvio, vitórias e teste de sinais", "h1"),
           P("<b>Como usamos.</b> Dois modelos são comparados nas mesmas janelas, uma a uma (comparação pareada). Olhamos três coisas: "
             "a diferença média, o desvio dessa diferença e em quantas janelas um venceu."),
           tabela(["Comparação (acerto nas 300)", "Diferença média", "Desvio da diferença", "Vitórias, empates, derrotas", "p (sinais)"],
                  [[rot, br(r["dif_media"], 3, True), br(r["dif_dp"]),
                    f"{int(r['vitorias'])}, {int(r['empates'])}, {int(r['janelas'] - r['vitorias'] - r['empates'])}", br(r["p_sinais"])]
                   for rot, r in [("Floresta contra persistência", fp300), ("Logística contra persistência", vs("logistica")),
                                  ("Árvore contra persistência", vs("arvore")),
                                  ("Floresta contra logística", vs("floresta", b="logistica")),
                                  ("Gradient boosting contra logística", vs("gradient_boosting", b="logistica"))]],
                  [5.4 * cm, 2.8 * cm, 2.9 * cm, 3.7 * cm, 2.2 * cm]),
           P(f"<b>Como ler.</b> Contra a persistência, a floresta ganha {br(fp300['dif_media'] * 100, 1)} pontos em média e vence "
             f"{int(fp300['vitorias'])} de {nj}: ganho pequeno e regular. Contra a logística a diferença "
             f"({br(vs('floresta', b='logistica')['dif_media'], 3, True)}) é bem menor que o desvio ({br(vs('floresta', b='logistica')['dif_dp'])}): empate."),
           P("O p do teste de sinais supõe janelas independentes. As nossas não são, porque os treinos se sobrepõem. Ele indica "
             "regularidade e não serve como prova estatística. A floresta ficou em produção pela maior média nas 13 janelas, regra "
             "definida antes do teste final.", "nota")]

    pl = [["Floresta", "floresta"], ["Regressão logística", "logistica"], ["Persistência agregada", "persistencia"],
          ["Alocação atual de EDLs (indicativa)", "edl_atual"]]
    st += [P("9. Pontos estratégicos: acerto nos 20 e nos 50", "h1"),
           P("A EDL não é instalada na armadilha, e sim no ponto estratégico (PE). O escore do PE é a média do escore das "
             "armadilhas a até 500 m. Um PE é crítico quando a fração real de armadilhas acima do p75 em volta dele está entre "
             "as 25% maiores do ciclo. O acerto nos 20 é a fração de PEs críticos entre os 20 primeiros."),
           tabela(["Seleção, 13 janelas", "Acerto nos 20", "Acerto nos 50", "AUC por PE"],
                  [[n, br(pe.loc[m, "acerto_pe_20"]), br(pe.loc[m, "acerto_pe_50"]), br(pe.loc[m, "auc_pe"])] for n, m in pl],
                  [7.4 * cm, 3.0 * cm, 3.0 * cm, 3.0 * cm], destaque=0),
           P(f"Em média, {br(pe.loc['floresta', 'taxa_criticos'] * 100, 1)}% dos PEs são críticos, que é o que o sorteio acertaria. A alocação atual serve só de indicação: "
             "a maioria das datas de instalação é imputada e a própria EDL reduz os ovos em volta. Não dá para concluir que o "
             "modelo vence a decisão da GEVACZ.", "nota")]

    st += [P("10. As outras medidas que aparecem no projeto", "h1"),
           tabela(["Medida", "Para que usamos", "Cuidado"], [
               [f"R² da árvore explicativa: {br(arv['fidelidade_r2'], 2)}", "Mede quanto a árvore de três níveis imita o escore da floresta",
                "É fidelidade à floresta, não acerto sobre os ovos"],
               ["Correlação de Spearman (notebook de EDA)", "Mede quanto o percentil de hoje acompanha o de ciclos depois; "
                "justifica a persistência como referência", "Descreve o dado, não avalia modelo"],
               ["IC95% por bootstrap (histórico curto)", "Diz se uma diferença em poucas linhas pode ser acaso",
                "Sorteia linhas com reposição; não corrige dependência entre ciclos"],
               ["Média do acerto nas janelas internas (Optuna)", "Objetivo do ajuste, conferido em janelas externas",
                "O gradient boosting subiu nas internas e não confirmou nas externas"],
               [f"Monitoramento: acerto de {br(mon['acerto_300'].min())} a {br(mon['acerto_300'].max())}",
                f"A DAG mede cada ranking quando o ciclo t+2 chega (ciclos {mon['t'].min()} a {mon['t'].max()})",
                "Esses ciclos são do teste final: é demonstração, não nova medida"],
           ], [5.2 * cm, 6.6 * cm, 5.2 * cm])]

    st += [CondPageBreak(5 * cm), P("11. O que não usamos, e por quê", "h1"),
           lista([f"<b>Acurácia.</b> Só {br(v['pos'] / v['n'] * 100, 0)}% das linhas da validação são positivas. Responder \"nenhuma armadilha é "
                  f"crítica\" teria {br((1 - v['pos'] / v['n']) * 100, 0)}% de acurácia, e a floresta com a nossa regra tem "
                  f"{br((fv['tp'] + fv['tn']) / v['n'] * 100, 0)}% (calculado para este documento). A métrica quase não separa as duas coisas.",
                  f"<b>Corte em 0,5.</b> Na validação, a floresta passaria de 0,5 em {br(v['limiar'].mean(), 0)} armadilhas por ciclo, em média, e de {v['limiar'].min()} a {v['limiar'].max()} conforme o ciclo (calculado "
                  "para este documento). A equipe tem capacidade fixa. Por isso ordenamos e cortamos em 300.",
                  "<b>F1.</b> Depende do mesmo corte. Com 300 marcadas por ciclo em todos os modelos, daria a mesma ordem do acerto nas 300.",
                  "<b>Calibração.</b> Usamos o escore só para ordenar. Não medimos se um escore de 0,4 significa 40% de chance, então não "
                  "apresentamos o escore como probabilidade garantida."])]

    st += [P("12. Onde está no código e no MLflow", "h1"),
           tabela(["Métrica", "Função", "Nome no MLflow ou no arquivo"], [
               ["Acerto nas 300 e nas 100", "acerto_topo (modelagem/avaliacao.py)", "acerto_300, acerto_100, com _mean e _std"],
               ["AUC", "roc_auc_score do scikit-learn", "auc, auc_treino, gap_auc_treino_teste"],
               ["ROC e matriz", "avaliar_validacao e graficos.py", "val_auc, val_acerto_300, graficos/"],
               ["Comparação pareada", "comparar (modelagem/avaliacao.py)", "etapas3_4_comparacoes.csv"],
               ["PEs", "metricas_pe (modelagem/pe.py)", "acerto_pe_20, acerto_pe_50, real_media_20, real_media_50, auc_pe"],
               ["Teste final", "modelagem/teste_final.py (recusa rodar de novo)", "teste_final.json"],
               ["Monitoramento", "monitorar (pipeline/inferencia.py)", "tabela monitoramento no PostgreSQL"],
           ], [4.0 * cm, 6.5 * cm, 6.5 * cm])]

    st += [CondPageBreak(4 * cm), P("13. Respostas curtas para a apresentação", "h1"),
           lista(["<b>Quem decide o 0 e o 1?</b> A contagem real de ovos dois ciclos depois, comparada com o p75 do ciclo. O modelo só dá o escore.",
                  "<b>Para que serve a ROC no projeto?</b> Para conferir se a lista inteira está bem ordenada e para medir sobreajuste. "
                  "Quem decide é o acerto nas 300, porque a equipe só visita o topo.",
                  f"<b>AUC de {br(fl['auc'], 2)} é bom?</b> Para o dado, é um ganho modesto: {br(fl['auc'], 2)} contra {br(pr['auc'], 2)} da "
                  "persistência no teste final. A contagem de uma mesma armadilha oscila muito de um ciclo para outro.",
                  f"<b>Só {br(fl['acerto_300'] * 100, 0)}% de acerto?</b> Com as mesmas 300 visitas, o sorteio acertaria {br(tx * 100, 0)}% e repetir o último "
                  f"valor {br(pr['acerto_300'] * 100, 0)}%.",
                  "<b>Por que não k-fold?</b> Sortear linhas mistura passado e futuro. Usamos 13 blocos no tempo, com lacuna de dois ciclos.",
                  "<b>Por que a floresta, se empata com a logística?</b> Tem a maior média nas 13 janelas, pela regra definida antes do teste. "
                  "A diferença cabe na variação, e dizemos isso.",
                  "<b>O teste final é intocado?</b> Foi medido uma vez, com as escolhas congeladas. Mas os ciclos 50, 52, 54 e 56 já tinham "
                  "sido vistos na primeira rodada, antes de a regra existir. O teste realmente novo são os próximos ciclos de 2026."])]
    return st


if __name__ == "__main__":
    v = validacao()
    fig_roc(v, FIG / "roc_ponto_operacao.png")
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="Como usamos as métricas · Grupo 4", author="Grupo 4")
    doc.build(montar(v), onFirstPage=rodape, onLaterPages=rodape)
    print(SAIDA)
