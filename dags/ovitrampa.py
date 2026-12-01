"""DAGs do projeto. As tarefas rodam no ambiente do projeto (/opt/app, mesmas versões do uv.lock), não no do Airflow.

ovitrampa_ciclo   a cada minuto: há ciclo fechado sem ranking? -> ranking de armadilhas e PEs -> monitoramento
ovitrampa_treino  manual: treina a floresta com tudo o que tem rótulo e move o alias champion no MLflow
"""
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PY = "cd /opt/projeto && /opt/app/bin/python -m"
PADRAO = {"retries": 1, "retry_delay": timedelta(seconds=20)}

with DAG("ovitrampa_ciclo", schedule=timedelta(minutes=1), start_date=datetime(2026, 11, 1), catchup=False,
         max_active_runs=1, default_args=PADRAO, tags=["ovitrampa"],
         doc_md="Ciclo novo chega pelo MQTT -> ranking com o modelo champion -> monitoramento quando o rótulo chega."):
    verificar = BashOperator(task_id="verificar_ciclo_novo", bash_command=f"{PY} pipeline.inferencia verificar",
                             skip_on_exit_code=99)
    ranking = BashOperator(task_id="gerar_ranking", bash_command=f"{PY} pipeline.inferencia ranking")
    monitorar = BashOperator(task_id="monitorar", bash_command=f"{PY} pipeline.inferencia monitorar")
    verificar >> ranking >> monitorar

with DAG("ovitrampa_treino", schedule=None, start_date=datetime(2026, 11, 1), catchup=False, tags=["ovitrampa"],
         doc_md="Retreino manual do modelo de produção (floresta) e registro no MLflow com alias champion."):
    BashOperator(task_id="treinar_registrar", bash_command=f"{PY} pipeline.treino")
