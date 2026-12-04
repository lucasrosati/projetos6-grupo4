"""Gera relatorios/decisoes_metricas_limites_grupo4_2026-12-04.pdf: decisões do projeto na ordem em que
aconteceram, o que é cada métrica e os limites, com o motivo de cada um.

Documento estático: os números foram copiados do relatório final (reports/relatorio_grupo4_sbc.pdf) e de
resultados/. Não lê dados nem roda modelo.
Uso: uv run python relatorios/decisoes_metricas_limites.py
"""
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate

sys.path.insert(0, str(Path(__file__).resolve().parent))
from explicacao_professor import S, P, rodape, tabela  # noqa: E402

S["h1"].keepWithNext = True
SAIDA = Path("relatorios/decisoes_metricas_limites_grupo4_2026-12-04.pdf")
L = 17 * cm  # largura útil

DECISOES = [
    ("Set/2026", "Dá para aprender a regra de um autômato celular a partir da série de casos notificados.",
     "Entrevista com o especialista (Jones Albuquerque): não funciona, e o dado oficial mede o atraso da notificação, "
     "não a doença.",
     "Trocar o dado: caso notificado sai, contagem de ovos das ovitrampas entra. O autômato vira hipótese a testar."),
    ("13/10", "Passar de 100 ovos é sinal de alerta.",
     "61,5% das leituras passam de 100; a mediana é 142.",
     "O estado da armadilha é o percentil dentro do ciclo. O alvo é ficar acima do percentil 75 do ciclo."),
    ("13/10", "O dado do ciclo chega logo.",
     "10 dias da coleta à leitura, 15 até a digitação, 28 no percentil 90. O ciclo dura 15 dias.",
     "Prever dois ciclos à frente (t+2). Prever t+1 chegaria tarde."),
    ("13/10", "Toda coordenada serve.",
     "No DS II as coordenadas vieram em grau e minuto sem o ponto; a reconstrução erra cerca de 631 m.",
     "Só coordenada válida entra na grade: 2.607 armadilhas no modelo."),
    ("20/10", "Validar sorteando linhas (k-fold).",
     "O rótulo da linha de t é medido em t+2; sortear mistura futuro no treino.",
     "Validação no tempo, com lacuna de 2 ciclos: 13 janelas (ciclos 24 a 48). K-fold e Leave-One-Out ficam de fora."),
    ("20/10", "Medir por acurácia.",
     "Só 24,3% das linhas são positivas: dizer 'nenhuma é crítica' acerta 75%.",
     "Métrica principal: acerto nas 300 primeiras da lista. Secundária: AUC."),
    ("27/10", "A base tem 3.149 armadilhas.",
     "Prefixos de bairro mudaram em 2026 e duplicavam armadilhas.",
     "IDs reconciliados com o cadastro de 2026: 2.869 armadilhas. Coleta sem leitura é ausente, nunca zero."),
    ("27/10", "O teste pode ser olhado ao longo do caminho.",
     "A primeira rodada (17 janelas) já tinha olhado 4 ciclos do teste.",
     "Teste final congelado no código: ciclos 50 a 57 ficam fora de toda escolha e são medidos uma única vez."),
    ("27/10 a 09/11", "A vizinhança informa (premissa do autômato).",
     "Tirar o bloco de vizinhança muda o acerto nas 300 em -0,0008 (logística) e -0,0036 (floresta). Raio de 250, "
     "500 ou 1.000 m: nenhuma diferença passa de 0,0041.",
     "O autômato não é entregue. O bloco fica no modelo porque não atrapalha."),
    ("03/11", "O ranking de armadilhas basta.",
     "A decisão da GEVACZ é onde instalar EDL, e EDL vai em Ponto Estratégico (PE).",
     "Ranking de PEs: escore do PE = média do escore das armadilhas a até 500 m."),
    ("09/11", "A data de instalação das EDLs é conhecida.",
     "153 de 206 PEs têm data ausente ou só com o mês. Em 4 cenários de data, a maior diferença é 0,0015.",
     "Data imputada pela primeira contagem do entorno, com marca de imprecisa (orientação do professor)."),
    ("09/11", "As datas de coleta estão certas.",
     "12.347 datas do fim de 2024 e 2025 tinham o ano seguinte digitado.",
     "Correção no ETL, com teste automático."),
    ("09/11", "Chuva e temperatura ajudam.",
     "Diferença de -0,0008 no acerto nas 300. O ciclo explica 92% a 98% da variância do clima.",
     "Clima fica fora: é comum à cidade no ciclo, e o alvo é relativo ao ciclo."),
    ("09/11", "Ajustar hiperparâmetros melhora.",
     "Optuna com validação aninhada: o gradient boosting sobe 2,4 pontos nas janelas que escolheram e cai 0,3 nas que "
     "não viu.",
     "Hiperparâmetros padrão mantidos."),
    ("10 a 16/11", "A logística, por ser simples, vai para produção.",
     "Orientador: comparar antes de fixar. Nas 13 janelas: floresta 0,521, logística 0,518, gradient boosting 0,515, "
     "árvore 0,502.",
     "Produção = floresta (regra fixada antes: maior média). Logística = baseline. Árvore de 3 níveis explica a "
     "floresta (R² 0,90)."),
    ("16/11", "O modelo de ML é o que traz o ganho.",
     "Ordenar só pela média do percentil em 4 ciclos, sem treino, dá 0,507.",
     "Dito às claras: dos 4,8 pontos sobre a persistência, 3,4 vêm dessa média e 1,4 do aprendizado de máquina."),
    ("16/11", "O que se viu na seleção vale fora dela.",
     "Teste final, medido uma vez: floresta 0,528 contra 0,486 da persistência, 7 de 8 ciclos.",
     "Resultado confirmado. Qualquer ajuste daqui em diante vai para um segundo teste, com ciclos novos."),
    ("30/11", "Os índices da vigilância (IPO, IDO, IMO) já priorizam.",
     "Como lista, o índice da área dá 0,252 (IPO), 0,354 (IDO) e 0,352 (IMO) no acerto nas 300; todos perdem para a "
     "persistência.",
     "Índice descreve a área; o modelo diz onde agir dentro dela. Os dois ficam lado a lado."),
    ("04/12", "Outro algoritmo renderia mais.",
     "KNN 0,505, AdaBoost 0,514, MLP 0,516 nas mesmas 13 janelas. Nenhum supera a floresta.",
     "O limite está no sinal das variáveis, não no algoritmo. Os três ficam como medição adicional, fora da produção."),
]

METRICAS = [
    ("Alvo (y)", "Vale 1 se a contagem da armadilha em t+2 fica acima do percentil 75 do ciclo, na cidade inteira.",
     "24,3% de positivos, por construção. O acaso acerta cerca de 0,24 em qualquer ciclo."),
    ("Acerto nas 300 (principal)", "Das 300 armadilhas de maior escore no ciclo, a fração que de fato ficou acima do "
     "p75 dois ciclos depois. É o precision@300.",
     "Mede o que o campo usa: a lista. 300 é 12% das 2.607 armadilhas, uma suposição de capacidade por ciclo. "
     "Floresta: 0,521 na seleção, 0,528 no teste."),
    ("Acerto nas 100", "A mesma conta com as 100 primeiras.",
     "Mostra se o topo da lista é melhor que o resto. Floresta no teste: 0,615."),
    ("AUC", "Chance de uma armadilha crítica receber escore maior que uma não crítica. 0,5 é acaso; 1 é perfeito.",
     "Mede a ordenação da lista inteira, sem depender do 300. Floresta: 0,734 na seleção, 0,728 no teste. "
     "Persistência: 0,682."),
    ("AUC de treino menos AUC de teste", "Diferença entre a AUC onde o modelo treinou e onde foi medido.",
     "Mede sobreajuste. Floresta +0,064, gradient boosting +0,039, logística -0,003. No teste final a floresta fica "
     "0,07 acima no treino, a mesma distância: o sobreajuste existe e não piorou."),
    ("Média, desvio e vitórias por janela", "Cada modelo é medido em 13 janelas; a comparação usa as 13 diferenças.",
     "Uma janela sozinha varia cerca de 0,04. Por isso vale a contagem: a floresta vence a persistência em 12 de 13 "
     "janelas e empata com a logística (7 vitórias, 2 empates, 4 derrotas)."),
    ("Persistência (referência)", "Escore = percentil atual da armadilha. Sem treino: o ciclo atual se repete.",
     "É a barra que todo modelo precisa passar. 0,473 na seleção, 0,486 no teste."),
    ("Regra simples (referência)", "Escore = média do percentil nos últimos 4 ciclos. Sem treino.",
     "Separa o que é média móvel do que é aprendizado. 0,507 na seleção."),
    ("Diferença da ablação", "Acerto nas 300 sem um bloco de variáveis menos o do modelo completo, janela a janela.",
     "Mede o que cada bloco acrescenta. Fora o histórico próprio, nenhum bloco passa de 0,6 ponto."),
    ("Acerto nos 20 e nos 50 (PEs)", "Dos 20 (ou 50) PEs de maior escore, a fração que ficou entre os 25% piores do "
     "ciclo.",
     "É a métrica da decisão de EDL. No teste, nos 20: floresta 0,562, logística 0,544, persistência 0,506, alocação "
     "atual 0,206."),
    ("R² da árvore explicativa", "Quanto da variação do escore da floresta uma árvore de 3 níveis reproduz.",
     "0,90. A floresta é quase só a média do percentil em 4 ciclos e o máximo em 4 ciclos."),
    ("IPO, IDO e IMO", "IPO: armadilhas com ovo sobre as examinadas, vezes 100. IDO: ovos por armadilha positiva. "
     "IMO: ovos por armadilha examinada.",
     "São os índices da vigilância, por área. O IPO da cidade fica entre 96,8% e 99,8%: satura e não distingue área. "
     "O nosso IDO bate com a planilha da GEVACZ em 92,8% (2024) e 93,6% (2025) das células."),
    ("Latência", "Dias entre a coleta da palheta e a digitação da contagem.",
     "Mediana de 15 dias, p90 de 28. É a medida que fixa o horizonte t+2."),
    ("Acerto por ciclo no painel", "O acerto nas 300 de cada ranking, calculado quando o rótulo chega.",
     "É o monitoramento em produção. Na demonstração variou de 0,487 a 0,583 por ciclo."),
]

LIMITES = [
    ("O ganho é pequeno.",
     "4,2 pontos sobre a persistência no teste final, e só 1,4 ponto vem do aprendizado de máquina; o resto é uma "
     "média de 4 ciclos.",
     "O sinal está no histórico da própria armadilha. Vizinhança, EDL, clima, operação e posição não acrescentam, e "
     "sete algoritmos ficam entre 0,502 e 0,521 na seleção."),
    ("O teste final não é intocado.",
     "Os ciclos 50, 52, 54 e 56 foram olhados na primeira rodada de 17 janelas, antes de a regra existir.",
     "Isso não muda a comparação entre modelos, mas o 0,528 deve ser lido com essa ressalva. O teste limpo são os "
     "ciclos novos de 2026, que a GEVACZ ainda não enviou."),
    ("A amostra do teste é curta.",
     "8 ciclos, desvio de 0,037 no acerto nas 300, vitória em 7 de 8.",
     "É o que havia de dado depois do ciclo 48. Diferenças de meio ponto entre modelos não sustentam conclusão."),
    ("O 300 é uma suposição.",
     "A GEVACZ não informou quantas armadilhas o campo atende por quinzena.",
     "O painel deixa mudar o número. A AUC, que não depende dele, conta a mesma história."),
    ("O alvo é relativo.",
     "Sempre há 25% de armadilhas 'críticas', mesmo num ciclo calmo. O modelo ordena; não diz o nível da infestação.",
     "Foi a escolha que tirou a sazonalidade do problema. O nível absoluto fica com o IDO e o IMO da área."),
    ("O efeito das EDLs não é medido.",
     "153 de 206 PEs têm data de instalação imputada, e a quantidade de EDLs é a de hoje.",
     "A alocação atual aparece abaixo do acaso (0,206), mas a EDL reduz os ovos ao redor: não se lê 'o modelo vence "
     "a GEVACZ'. A comparação é só indicativa até chegarem as datas reais."),
    ("Parte da rede fica de fora.",
     "2.607 das 2.869 armadilhas entram no modelo; as sem coordenada válida, 166 delas no DS II, não. 15 PEs não têm "
     "armadilha a 500 m. O DS IV tem 6 bairros sem ovitrampa.",
     "Sem posição não há vizinhança nem ligação com PE. A lacuna do DS IV é da rede, não do modelo."),
    ("Armadilha nova é mal prevista.",
     "282 armadilhas do teste não existiam no treino. Com histórico curto a vizinhança sobe a AUC em 0,011, mas o "
     "intervalo de 95% inclui zero.",
     "O modelo vive de histórico. Havia poucas armadilhas novas antes do ciclo 49 para medir isso com volume."),
    ("A hipótese do autômato não foi refutada, só não apareceu.",
     "A vizinhança não mostrou efeito com percentil no ciclo e raio fixo de 250 a 1.000 m.",
     "Outro formato (contagem absoluta, distância ponderada, mobilidade humana) não foi testado."),
    ("Não houve validação de campo.",
     "Ninguém da GEVACZ usou a lista. A métrica mede ordenação, não redução de ovos nem de casos.",
     "Troca de gestão depois da eleição; dados novos e teste em campo ficaram sem resposta."),
    ("A solução roda em uma máquina.",
     "Docker Compose local; o CI roda 39 testes de unidade e não sobe o Compose. O pipeline completo foi conferido à "
     "mão em 16/11, 01/12 e 04/12.",
     "É protótipo de disciplina. Os dados brutos têm nome e matrícula de agentes e endereços, então não vão para "
     "repositório nem nuvem."),
]


def montar():
    f = [
        P("Decisões, métricas e limites", "titulo"),
        P("OviRadar · priorização de ovitrampas no Recife · Grupo 4 · Projetos 6 · CESAR School · 04/12/2026", "sub"),
        P("O projeto ordena as ovitrampas do Recife pela chance de estarem entre as 25% com mais ovos dois ciclos "
          "depois. No teste final, das 300 primeiras da lista, 52,8% estavam de fato entre as piores, contra 48,6% de "
          "quem repete o ciclo atual e cerca de 24% do acaso. Este documento traz só três coisas: o que foi decidido e "
          "por quê, o que cada métrica mede e onde o resultado para de valer."),
        P("1. Decisões, na ordem em que aconteceram", "h1"),
        P("Cada linha troca uma suposição por uma medida. A decisão sai da medida."),
        tabela(["Quando", "O que se supunha", "O que foi medido", "Decisão"], DECISOES,
               [1.9 * cm, 4.0 * cm, 5.4 * cm, 5.7 * cm]),
        P("2. Métricas", "h1"),
        P("O que é cada número do projeto e como ler."),
        tabela(["Métrica", "O que é", "Por que usamos e quanto deu"], METRICAS, [3.5 * cm, 6.0 * cm, 7.5 * cm]),
        P("Resultado por modelo", "h1"),
        tabela(["Modelo", "Acerto nas 300, seleção (13 janelas)", "Acerto nas 300, teste final (8 ciclos)",
                "AUC, teste final", "Vence a persistência no teste"],
               [["Floresta aleatória (produção)", "0,521", "0,528", "0,728", "7 de 8"],
                ["Gradient boosting", "0,515", "0,529", "0,731", "6 de 8"],
                ["Regressão logística (baseline)", "0,518", "0,520", "0,728", "7 de 8"],
                ["Árvore de decisão", "0,502", "0,513", "0,724", "6 de 8"],
                ["Persistência (referência)", "0,473", "0,486", "0,682", ""],
                ["MLP, AdaBoost, KNN (medição adicional)", "0,516 / 0,514 / 0,505", "não medidos", "", ""]],
               [5.0 * cm, 3.4 * cm, 3.4 * cm, 2.2 * cm, 3.0 * cm], destaque=0),
        P("O gradient boosting fica 0,001 acima da floresta no teste. A floresta é a produção porque a regra de "
          "escolha, fixada antes de abrir o teste, era a maior média nas janelas de seleção.", "nota"),
        P("3. Limites", "h1"),
        P("Onde o resultado para de valer, e por quê."),
        tabela(["Limite", "O que está medido", "Por que existe e como ler"], LIMITES, [3.6 * cm, 6.2 * cm, 7.2 * cm]),
        P("Fontes: relatório final (reports/relatorio_grupo4_sbc.pdf) e os arquivos de resultados/ do repositório "
          "projetos6-grupo4. Nenhum número deste documento foi medido de novo.", "nota"),
    ]
    return f


if __name__ == "__main__":
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="Decisões, métricas e limites · Grupo 4")
    doc.build(montar(), onFirstPage=rodape, onLaterPages=rodape)
    print(SAIDA)
