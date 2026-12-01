// Gera o panorama de ferramentas e técnicas de ML (Grupo 4) em .docx.
// Uso: node panorama.js numeros.json saida.docx   (números lidos de resultados/ por relatorios/numeros_semana.py)
const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, AlignmentType,
  HeadingLevel, LevelFormat, BorderStyle, Footer, PageNumber, TableOfContents,
} = require("docx");

const N = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const SAIDA = process.argv[3];
const TERRACOTA = "B55510", AREIA = "FAD29E", CREME = "FFEBDA", CINZA = "5F5E58";
const LARG = 9638; // A4 com margens de 2 cm, em DXA

// **negrito** dentro do texto
function runs(texto, extra = {}) {
  return texto.split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((t) =>
    t.startsWith("**") ? new TextRun({ text: t.slice(2, -2), bold: true, ...extra }) : new TextRun({ text: t, ...extra }));
}
const P = (t, o = {}) => new Paragraph({ children: runs(t, o.run || {}), spacing: { after: 120 }, ...o.par });
const nota = (t) => new Paragraph({ children: runs(t, { color: CINZA, size: 18 }), spacing: { after: 160 } });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const H3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const item = (t, nivel = 0) => new Paragraph({ numbering: { reference: "bolas", level: nivel }, children: runs(t),
  spacing: { after: 60 } });
const lista = (xs) => xs.map((x) => item(x));

function tabela(cab, linhas, pesos, destaque = -1) {
  const soma = pesos.reduce((a, b) => a + b, 0);
  const larg = pesos.map((p) => Math.floor((p / soma) * LARG));
  larg[larg.length - 1] += LARG - larg.reduce((a, b) => a + b, 0);
  const borda = { style: BorderStyle.SINGLE, size: 4, color: "E6E5E0" };
  const bordas = { top: borda, bottom: borda, left: borda, right: borda };
  const cel = (txt, i, fundo, negrito) => new TableCell({
    width: { size: larg[i], type: WidthType.DXA }, borders: bordas,
    shading: fundo ? { fill: fundo, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({ children: runs(String(txt), { size: 18, bold: negrito }) })],
  });
  return new Table({
    width: { size: LARG, type: WidthType.DXA }, columnWidths: larg,
    rows: [new TableRow({ tableHeader: true, children: cab.map((c, i) => cel(c, i, AREIA, true)) }),
      ...linhas.map((l, r) => new TableRow({ children: l.map((c, i) => cel(c, i, r === destaque ? CREME : null, false)) }))],
  });
}
const esp = () => new Paragraph({ children: [], spacing: { after: 80 } });

// Uma etapa: o que entrega, opções (a primeira é a recomendada), justificativa, riscos.
function etapa(titulo, entrega, cc, opcoes, justificativa, riscos, status) {
  const out = [H2(titulo), P(`**O que entrega:** ${entrega}`), P(`**Requisito da disciplina:** ${cc}`),
    P(`**Situação hoje:** ${status}`),
    tabela(["Opção", "Ferramentas e técnicas", "Prós", "Contras"], opcoes, [1.3, 3.2, 2.6, 2.6], 0), esp(),
    P(`**Por que a opção recomendada:** ${justificativa}`)];
  if (riscos) out.push(P(`**Cuidados:** ${riscos}`));
  return out;
}

const r = N.modelos;
const corpo = [
  new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun("Panorama de ferramentas e técnicas de ML")] }),
  P(`Grupo 4 · Projetos 6 · CESAR School · ${N.data}`, { run: { color: CINZA } }),
  P("Documento para validar com o orientador, antes da etapa 6, as ferramentas, as técnicas e a ordem do trabalho " +
    "até a entrega final. Cada etapa traz uma opção recomendada (primeira linha da tabela, destacada) e alternativas, " +
    "com a justificativa e os cuidados. A seção final confere a coerência das escolhas com o contexto do projeto."),
  new TableOfContents("Sumário", { hyperlink: true, headingStyleRange: "1-2" }),

  H1("1. Contexto em uma página"),
  P("**Pergunta:** onde agir primeiro no combate ao Aedes aegypti no Recife. A partir do histórico de contagem de ovos " +
    "das ovitrampas da GEVACZ, prever quais armadilhas estarão entre as piores daqui a dois ciclos e levar esse " +
    "ranking aos pontos estratégicos (PEs) onde se instalam as EDLs."),
  tabela(["Elemento", "Escolha atual", "Origem da escolha"], [
    ["Dados", `${N.base.leituras} leituras válidas de ${N.base.ovitrampas} ovitrampas, ${N.base.ciclos} ciclos (2024 a 2026)`, "Planilhas da GEVACZ, ETL próprio"],
    ["Unidade", "Uma armadilha em um ciclo de 15 dias", "É o que a vigilância observa"],
    ["Alvo", "Contagem em t+2 acima do p75 do próprio ciclo", `Latência medida de ${N.base.latencia} dias da coleta à digitação`],
    ["Variáveis", `${N.base.n_features}, em 6 grupos (histórico próprio, vizinhança, operação, EDL, espaço, tempo)`, "Só informação disponível em t"],
    ["Métrica principal", "Acerto nas 300 primeiras da lista; AUC como secundária", "Capacidade de campo limitada"],
    ["Validação", "13 janelas temporais com origem expansiva e lacuna de 2 ciclos", "k-fold vaza pelo rótulo"],
    ["Teste final", "Ciclos 50 a 57 congelados, medidos uma única vez", "Regra de 27/10, guardada no código"],
  ], [1.6, 4.4, 3.0]),
  esp(),
  P(`**Onde estamos (${N.data}):** a floresta acerta ${r.floresta} nas 300 primeiras, a logística ${r.logistica} e a ` +
    `persistência ${r.persistencia}. No nível de PE, nos 20 primeiros, a floresta acerta ${N.pe.floresta20} contra ` +
    `${N.pe.persist20} da persistência agregada. A vizinhança de 500 m não acrescenta sinal mensurável e o clima ` +
    `${N.clima.frase}. A otimização com Optuna ${N.optuna.frase}.`),

  H1("2. Mapa das etapas até a entrega"),
  tabela(["Etapa", "Conteúdo", "Situação", "Requisitos (CCs)"], [
    ["1 · Dados", "Obtenção, consolidação, IDs, coordenadas, EDLs", "Concluída", "Bootstrap dataset"],
    ["2 · Preparação", "Bootstrap, alvo t+2, 18 variáveis, partição temporal", "Concluída", "Bootstrap, EDA"],
    ["3 · Referência", "Persistência e baseline logística no protocolo", "Concluída", "Baseline + MLflow"],
    ["4 · Comparação", "4 modelos, ablação, sobreajuste", "Concluída", "≥3 modelos, validação"],
    ["5 · Ajuste", "Datas de EDL, PE, raio, clima, histórico curto, Optuna, teste final", "Em fechamento (falta o teste final)", "Otimização"],
    ["6 · Integração", "Coletor simulado, MQTT, Airflow, inferência, Docker, painel", "A iniciar", "Aquisição, pipeline, integração, Docker, dashboard"],
    ["Final", "Apresentação da solução completa", "A iniciar", "Apresentação"],
  ], [1.5, 4.0, 2.0, 2.5], 4),
  esp(),
  P("A arquitetura proposta para a etapa 6 segue o caminho do dado: o coletor digital publica cada leitura em MQTT, " +
    "um assinante grava no PostgreSQL com PostGIS, o Airflow detecta o ciclo novo e roda ETL, bootstrap e inferência " +
    "com o modelo registrado no MLflow, o ranking vai para o banco e o painel lê do banco (ranking e mapa) e do MQTT " +
    "(chegada das leituras em tempo real). Tudo sobe com um único docker compose up."),

  H1("3. Ferramentas e técnicas por etapa"),
  ...etapa("3.1 Aquisição: coletor digital simulado e MQTT",
    "um coletor que reproduz os ciclos históricos reais leitura a leitura (agente em campo e laboratório) e publica em MQTT, mais um assinante que persiste.",
    "bootstrap dataset com aquisição via sistema embarcado simulado, MQTT e persistência.",
    [["A (recomendada)", "Script Python com paho-mqtt reproduzindo painel.csv em ordem de data; broker Eclipse Mosquitto; tópicos ovitrampa/<DS>/<id>; payload JSON; QoS 1", "Usa o dado real; controla a velocidade da reprodução; o grupo já domina Python", "Não é hardware; precisa explicar bem a narrativa"],
      ["B", "ESP32 simulado no Wokwi (MicroPython ou Arduino) publicando no mesmo broker", "Aproxima o 'embarcado' de verdade; bom para demonstrar", "Mais trabalho; uma ou poucas armadilhas por vez"],
      ["C", "Node-RED gerando e roteando mensagens", "Visual, rápido de montar", "Mais uma ferramenta; lógica fica fora do código versionado"]],
    "o requisito pede aquisição simulada, e reproduzir os ciclos reais (não números sintéticos) mantém a coerência com o que o projeto mediu. O coletor também ataca a latência de digitação: a leitura chega no dia em que é feita, não 15 dias depois. A opção B pode entrar como demonstração de uma armadilha, sem trocar a A.",
    "o payload não leva nome nem matrícula de agente nem endereço (dado pessoal); QoS 1 pode duplicar mensagem, então o assinante grava com chave (id, ano, ciclo).",
    "esqueleto com Mosquitto e PostGIS, sem teste ponta a ponta."),
  ...etapa("3.2 Persistência",
    "banco com leituras, cadastro de armadilhas e PEs, ranking por ciclo e métricas de monitoramento.",
    "persistência dos dados adquiridos.",
    [["A (recomendada)", "PostgreSQL 16 com PostGIS; SQLAlchemy no Python; tabelas leitura, ovitrampa, pe, ranking, monitoramento", "Consultas espaciais (raio de 500 m) no próprio banco; já está no esqueleto", "Mais um serviço para manter"],
      ["B", "TimescaleDB (Postgres com séries temporais)", "Bom para séries", "O volume é pequeno, não precisa"],
      ["C", "SQLite ou arquivos CSV/Parquet", "Zero infraestrutura", "Não serve bem a vários serviços ao mesmo tempo"]],
    "o volume (cerca de 150 mil leituras) cabe em qualquer banco; o que pesa é a consulta espacial e o acesso concorrente do Airflow, da API e do painel.",
    "não versionar o banco nem dumps com dado pessoal.", "esqueleto pronto, sem uso."),
  ...etapa("3.3 Pipeline e orquestração, EDA",
    "DAG que vai do dado novo ao ranking publicado e um notebook de EDA e preparação.",
    "pipeline em Airflow e notebook de EDA e preparação.",
    [["A (recomendada)", "Apache Airflow 2 com LocalExecutor; DAG: sensor de ciclo novo → consolida → bootstrap → inferência → grava ranking → métricas; tarefas chamam os scripts atuais", "É o que o requisito cita; reaproveita o código existente", "Pesado para o tamanho do projeto"],
      ["B", "Prefect 3 ou Dagster", "Mais leves e modernos", "Fogem do requisito"],
      ["C", "Makefile ou cron", "Simples", "Não atende ao requisito"]],
    "o requisito pede Airflow e os scripts já são passos independentes com entrada e saída em arquivo, o que vira tarefa de DAG sem reescrita. Para a EDA, Jupyter com pandas e matplotlib, reaproveitando os gráficos de modelagem/graficos.py; ydata-profiling pode gerar o resumo automático das colunas.",
    "a DAG de treino roda só com janelas até o ciclo 48 e nunca mede o teste final; o retreino é decisão manual.",
    "esboço de DAG; EDA feita em scripts."),
  ...etapa("3.4 Dados e variáveis",
    "bootstrap reprodutível e checado, com as variáveis da etapa 5 que se mostrarem úteis.",
    "bootstrap dataset e preparação.",
    [["A (recomendada)", "pandas e numpy; pyproj e shapely para UTM e ponto em polígono; Open-Meteo para clima; testes de vazamento com pytest; pandera para validar o esquema na entrada", "Já em uso; testes provam que o futuro não muda as variáveis de t", "pandera seria dependência nova"],
      ["B", "Great Expectations no lugar de pandera", "Relatórios de qualidade completos", "Configuração pesada"],
      ["C", "Polars no lugar de pandas", "Mais rápido", "Ganho irrelevante neste volume"]],
    "o gargalo do projeto foi qualidade de dado (IDs que mudaram, coordenadas em grau e minuto, ano digitado errado, datas de EDL ausentes), não desempenho. Validar o esquema na entrada do pipeline impede que um arquivo novo da GEVACZ quebre a base em silêncio.",
    "coleta não realizada é ausente, nunca zero; datas de instalação imputadas carregam a flag de imprecisão.",
    "feito, incluindo a datação das EDLs desta semana."),
  ...etapa("3.5 Modelos",
    "modelo de produção escolhido no protocolo, com referência e baseline.",
    "baseline e pelo menos 3 modelos comparados.",
    [["A (recomendada)", "scikit-learn: persistência (referência), regressão logística (baseline), árvore, floresta aleatória, HistGradientBoosting", "Já medidos nas 13 janelas; HistGradientBoosting trata ausentes", "Os três melhores empatam"],
      ["B", "LightGBM ou XGBoost", "Padrão de mercado em tabular", "Equivalentes ao HistGradientBoosting aqui; nova dependência"],
      ["C", "Modelo espacial: regressão com defasagem espacial ou autômato celular com regra aprendida", "Testa a hipótese original do projeto", "A vizinhança não mostrou sinal; custo alto"]],
    "com floresta, logística e gradient boosting empatados, a escolha de produção pode seguir o critério de explicação: a logística é o baseline e é a mais simples de explicar à GEVACZ; o Optuna não abriu vantagem relevante para nenhum dos três nas janelas que não viu (a maior foi da logística com regularização forte). O AC segue como hipótese testada e documentada.",
    "não escolher pelo maior número isolado: a diferença entre os três é menor que a variação entre janelas.",
    "feito (etapas 3 e 4)."),
  ...etapa("3.6 Otimização de hiperparâmetros",
    "hiperparâmetros escolhidos sem tocar o teste final, com registro de cada tentativa.",
    "otimização de hiperparâmetros (Grid, Random ou Optuna).",
    [["A (recomendada)", "Optuna com amostrador TPE e semente fixa; validação aninhada: janelas 26 a 38 para escolher, 40 a 48 para conferir; cada tentativa no MLflow", "Eficiente em espaço misto; separa escolha de conferência", "A conferência tem só 5 janelas"],
      ["B", "RandomizedSearchCV com divisor temporal próprio", "Simples, do scikit-learn", "Sem poda nem amostragem adaptativa"],
      ["C", "GridSearchCV", "Exaustivo e fácil de explicar", "Custo cresce rápido com o número de parâmetros"]],
    "o requisito cita Optuna e a validação aninhada evita medir o ganho nas mesmas janelas que escolheram. O TimeSeriesSplit do scikit-learn não serve sem adaptação, porque não respeita a lacuna de 2 ciclos nem o agrupamento por ciclo.",
    "a métrica objetivo (acerto nas 300) é ruidosa; ganhos abaixo do desvio entre janelas não justificam trocar o modelo.",
    N.optuna.status),
  ...etapa("3.7 Validação, estatística e sobreajuste",
    "protocolo de validação, comparação pareada e análise de sobreajuste, além da medição final única.",
    "validação cruzada e análise de over/underfitting.",
    [["A (recomendada)", "Blocos temporais com origem expansiva e lacuna; comparação pareada por janela (vitórias, teste de sinais); AUC treino × teste; teste final único e segundo teste nos ciclos novos de 2026", "Sem vazamento; já guardado no código", "Janelas não são independentes"],
      ["B", "Janela deslizante (treino de tamanho fixo)", "Mede se dado antigo atrapalha", "Menos dado por janela"],
      ["C", "Wilcoxon pareado ou bootstrap em blocos de ciclos para intervalo de confiança", "Mais rigor estatístico", "Mesma limitação de dependência; mais para explicar"]],
    "a regra do teste final já está no código e nos testes. A pergunta aberta é quanto rigor estatístico o orientador espera; a proposta é manter a contagem de vitórias e acrescentar um intervalo por bootstrap em blocos de ciclos só na medição final. Curva de calibração (Brier) entra se o escore for mostrado como probabilidade no painel.",
    "não repetir a medição final; qualquer ajuste depois dela vai para o segundo teste.",
    "feito para a seleção; medição final pendente."),
  ...etapa("3.8 Interpretabilidade",
    "explicação de por que um ponto está no topo, para a GEVACZ e para a banca.",
    "não é CC explícito; estava na proposta original (SHAP).",
    [["A (recomendada)", "Coeficientes padronizados da logística e importância por permutação no protocolo; SHAP (TreeExplainer) para a floresta em um ciclo exemplo", "Barato e ligado à ablação já feita", "SHAP em floresta com muitas linhas é lento; usar amostra"],
      ["B", "Só a ablação por blocos", "Já existe", "Não explica um ponto individual"],
      ["C", "LIME", "Explicação local", "Instável; acrescenta pouco ao SHAP"]],
    "a ablação já mostrou que o histórico próprio carrega quase todo o sinal; a explicação por ponto ajuda o painel a dizer \"está no topo porque esteve alto nos últimos 4 ciclos\".",
    null, "ablação feita; SHAP não iniciado."),
  ...etapa("3.9 Rastreamento e registro de modelos",
    "experimentos comparáveis e um modelo de produção identificado.",
    "MLflow com baseline e comparação.",
    [["A (recomendada)", "MLflow 3 (tracking em SQLite hoje, em Postgres no Docker); Model Registry com alias champion; modelos salvos com skops e lista de tipos revisada", "Já em uso em todos os experimentos", "Migrar o backend para Postgres no Compose"],
      ["B", "DVC para versionar dados e modelos", "Versão do dado junto do código", "O dado tem PII e não pode ir para remoto comum"],
      ["C", "Weights & Biases", "Interface rica", "Serviço externo; dado sensível"]],
    "o MLflow já guarda todos os experimentos; o registro com alias permite que a DAG de inferência carregue sempre o modelo aprovado, sem caminho fixo.",
    "nenhum artefato com nome de agente ou endereço vai para o MLflow.", "tracking feito; registry não usado."),
  ...etapa("3.10 Integração e inferência sobre dados novos",
    "ranking de armadilhas e de PEs gerado automaticamente a cada ciclo novo.",
    "integração do modelo ao pipeline e inferência sobre dados novos.",
    [["A (recomendada)", "Inferência em lote por ciclo dentro da DAG do Airflow, carregando o champion do MLflow; resultado na tabela ranking; API FastAPI só de leitura (/ranking, /pe, /metricas)", "Combina com o ritmo de 15 dias; API serve o painel", "Dois serviços (DAG e API)"],
      ["B", "mlflow models serve como endpoint de previsão", "Pronto, sem código", "Previsão por linha não é o uso real (o ranking é do ciclo inteiro)"],
      ["C", "Inferência dentro do painel", "Menos peças", "Mistura camadas; difícil de monitorar"]],
    "a decisão é por ciclo e por lista, não por requisição. A inferência em lote também simplifica o monitoramento: o rótulo de cada ciclo chega dois ciclos depois e a DAG compara o previsto com o real.",
    "o ranking por PE não publica nome_pe (pode identificar imóvel).", "não iniciado."),
  ...etapa("3.11 Monitoramento",
    "acompanhamento do desempenho e da mudança dos dados ao longo dos ciclos.",
    "dashboard com inferências e monitoramento.",
    [["A (recomendada)", "Métricas calculadas na própria DAG: acerto nas 300 e AUC quando o rótulo chega (t+2), PSI das variáveis principais contra o treino, taxa de leituras ausentes por DS", "Sem dependência nova; números iguais aos da validação", "Interface própria no painel"],
      ["B", "Evidently AI para relatórios de deriva", "Relatórios prontos", "Dependência nova; parte do que mostra não se aplica"],
      ["C", "Prometheus e Grafana", "Padrão de operação", "Exagero para um lote a cada 15 dias"]],
    "o que importa monitorar é se o acerto nas 300 se mantém nos ciclos novos de 2026 (o segundo teste) e se a rede de armadilhas mudou (bairros novos, falhas de coleta).",
    null, "não iniciado."),
  ...etapa("3.12 Docker Compose",
    "o sistema inteiro sobe com um comando.",
    "Docker Compose com tudo num comando.",
    [["A (recomendada)", "Compose com mosquitto, postgres-postgis, mlflow, airflow (scheduler e webserver), api, painel e coletor; volumes nomeados; .env fora do repositório; healthchecks", "Atende ao requisito; o esqueleto já existe", "Airflow consome memória; limitar recursos"],
      ["B", "Compose sem Airflow (agendamento por cron no contêiner)", "Mais leve", "Perde o requisito de Airflow"],
      ["C", "Kubernetes (kind ou minikube)", "Escala", "Desnecessário e caro de manter"]],
    "o esqueleto em .tar.gz já tem Mosquitto, PostGIS, MLflow e Airflow; falta rodar de ponta a ponta e acrescentar API, painel e coletor.",
    "dado bruto entra por volume local, nunca na imagem.", "esqueleto nunca rodado."),
  ...etapa("3.13 Painel (dashboard)",
    "tela para a GEVACZ e para a banca com o ranking do ciclo, o mapa, a chegada das leituras e o monitoramento.",
    "dashboard (MQTT/API) com inferências e monitoramento.",
    [["A (recomendada)", "Streamlit com pydeck ou folium para o mapa; lê ranking e métricas da API; assina o MQTT para mostrar leituras chegando; filtros por DS e N de capacidade", "Python puro; rápido de montar; o grupo já usa pandas", "Visual menos flexível"],
      ["B", "Grafana com Postgres e plugin MQTT", "Ótimo para séries e monitoramento", "Mapa e ranking menos naturais"],
      ["C", "Plotly Dash ou página estática no Google Sites", "Dash é mais flexível; o Sites já existe", "Dash dá mais trabalho; o Sites não lê dado ao vivo"]],
    "o painel precisa mostrar uma lista e um mapa e ser mantido por estudantes de Python. A página do Google Sites continua como vitrine do projeto e aponta para o painel.",
    "o mapa mostra armadilha e PE por código, sem endereço nem nome; a alocação atual de EDL aparece como referência indicativa.",
    "só a página estática do Sites."),
  ...etapa("3.14 Apresentação final",
    "a solução completa contada como sequência de suposições trocadas por medidas.",
    "apresentação da solução completa.",
    [["A (recomendada)", "Demonstração ao vivo: coletor publica um ciclo, a DAG roda, o painel atualiza; slides com o fio limiar → percentil, latência → t+2, referência → número, vizinhança → experimento, data de EDL → cenários", "Mostra o sistema funcionando e o raciocínio", "Depende de tudo subir no dia; ter vídeo de reserva"],
      ["B", "Só slides com gravação da demonstração", "Sem risco ao vivo", "Menos convincente"]],
    "a banca avalia a solução completa; o resultado negativo da vizinhança e os cenários de EDL entram como resultados.",
    null, "não iniciado."),

  H1("4. Ordem proposta para o restante do semestre"),
  P("Sem datas fixas, porque o calendário de entregas não está no material do grupo. A ordem segue as dependências:"),
  ...lista([
    "**Fechamento da etapa 5:** confirmar com o orientador as escolhas deste documento, rodar a medição única no teste final (ciclos 50 a 57) com o modelo e os hiperparâmetros escolhidos.",
    "**Etapa 6, base:** Docker Compose rodando de ponta a ponta com Postgres, Mosquitto e MLflow; coletor reproduzindo um ciclo; assinante gravando.",
    "**Etapa 6, pipeline:** DAG do Airflow com ETL, bootstrap e inferência; registro do champion no MLflow; notebook de EDA.",
    "**Etapa 6, saída:** API de leitura, painel em Streamlit, métricas de monitoramento.",
    "**Validação externa:** levar o ranking de um ciclo à GEVACZ; usar os ciclos novos de 2026 como segundo teste.",
    "**Apresentação final** com demonstração.",
  ]),

  H1("5. Checagem de coerência com o contexto"),
  tabela(["Restrição ou fato do projeto", "Como as escolhas respondem", "Situação"], [
    ["Dado da GEVACZ tem nome e matrícula de agentes e endereços", "Payload MQTT, banco publicado, MLflow, painel e ranking por PE sem esses campos; dado bruto só em volume local", "Coerente"],
    ["Latência de 15 dias da coleta à digitação", "Alvo em t+2; o coletor digital é a proposta para reduzir a latência; a inferência roda quando o ciclo chega", "Coerente"],
    ["Validação sem vazamento e teste final congelado", "Optuna aninhado até o ciclo 48; DAG de treino não mede teste; medição final única por script próprio", "Coerente"],
    ["Ganho pequeno sobre a persistência", "Persistência fica no painel como referência; escolha do modelo por explicação quando há empate", "Coerente"],
    ["Vizinhança sem sinal mensurável", "AC fica como hipótese documentada; não se gasta a etapa 6 em modelo espacial", "Coerente"],
    ["Datas de EDL imputadas", "Flag de imprecisão no dado e no ranking; cenários de simulação mostram o quanto a escolha pesa; alocação atual só indicativa", "Coerente"],
    ["Decisão real é PE, não armadilha", "Painel e API mostram o ranking de PEs ao lado do de armadilhas", "Coerente"],
    ["Equipe de 7 estudantes e máquina compartilhada", "Ferramentas em Python; LocalExecutor no Airflow; sem Kubernetes", "Coerente"],
    ["Requisito de sistema embarcado simulado", "Coletor em Python reproduzindo ciclos reais; ESP32 no Wokwi como demonstração opcional", "Depende de validação do orientador"],
    ["Capacidade de campo (N da métrica) não informada pela GEVACZ", "N = 300 armadilhas e 20 ou 50 PEs como hipótese; painel deixa o N ajustável", "Pendente de resposta externa"],
  ], [3.0, 4.6, 1.6]),
  esp(),

  H1("6. Perguntas para validar com o orientador"),
  ...lista([
    "O coletor em Python que reproduz os ciclos reais atende ao requisito de sistema embarcado simulado, ou é preciso um dispositivo simulado (ESP32 no Wokwi)?",
    "Streamlit para o painel e FastAPI para a API são aceitos, ou o painel precisa consumir MQTT diretamente?",
    "Com floresta, logística e gradient boosting empatados, podemos escolher o modelo de produção pelo critério de explicação?",
    "Para a medição final, basta a contagem de vitórias por janela ou espera-se intervalo de confiança (bootstrap em blocos de ciclos)?",
    "Podemos rodar a medição única no teste final logo depois desta validação, fechando a etapa 5?",
    "SHAP é esperado na entrega, ou a ablação por blocos com importância por permutação é suficiente?",
  ]),
];

const doc = new Document({
  creator: "Grupo 4", title: "Panorama de ferramentas e técnicas de ML",
  styles: {
    default: { document: { run: { font: "Arial", size: 21 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: "Arial", size: 40, bold: true, color: "1F1F1E" }, paragraph: { spacing: { before: 0, after: 120 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Arial", size: 30, bold: true, color: TERRACOTA }, paragraph: { spacing: { before: 360, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Arial", size: 25, bold: true, color: "1F1F1E" }, paragraph: { spacing: { before: 280, after: 100 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Arial", size: 22, bold: true }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [{ reference: "bolas", levels: [
    { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } },
    { level: 1, format: LevelFormat.BULLET, text: "◦", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1080, hanging: 270 } } } }] }] },
  features: { updateFields: true },
  sections: [{
    properties: { page: { margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [
      new TextRun({ text: "Grupo 4 · Panorama de ML · página ", color: CINZA, size: 16 }),
      new TextRun({ children: [PageNumber.CURRENT], color: CINZA, size: 16 })] })] }) },
    children: corpo,
  }],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(SAIDA, b); console.log(SAIDA); });
