from datetime import datetime
from airflow import DAG
from airflow.providers.google.cloud.operators.dataflow import DataflowStartFlexTemplateOperator
from airflow.operators.dummy import DummyOperator

default_args = {
    'owner': 'data-eng',
    'depends_on_past': False,
}

with DAG(
    'streaming_pipeline_manager',
    default_args=default_args,
    description='Manage long-running streaming Dataflow jobs',
    schedule_interval=None,  # Manual trigger only
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=['dataflow', 'streaming'],
) as dag:

    start_stream = DataflowStartFlexTemplateOperator(
        task_id='start_pubsub_to_bigquery_stream',
        project_id='your-project',
        location='us-central1',
        body={
            'launchParameter': {
                'containerSpecGcsPath': 'gs://your-project-dataflow-templates/flex/streaming-pipeline.json',
                'jobName': 'streaming-pipeline-{{ ts_nodash | lower }}',
                'parameters': {
                    'input_subscription': 'projects/your-project/subscriptions/events-sub',
                    'output_table': 'your-project:processed_data.streaming_events',
                    'window_size': '60s',
                },
                'environment': {
                    'maxWorkers': 10,
                    'serviceAccountEmail': 'dataflow@your-project.iam.gserviceaccount.com',
                    'network': 'dataplatform-dev-vpc',
                    'subnetwork': 'regions/us-central1/subnetworks/dataplatform-dev-gke-subnet',
                    'ipConfiguration': 'WORKER_IP_PRIVATE',
                    'enableStreamingEngine': True,
                },
            },
        },
    )
