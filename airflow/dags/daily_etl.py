from datetime import datetime, timedelta
from airflow import DAG
from airflow.providers.google.cloud.operators.dataflow import DataflowTemplatedJobStartOperator
from airflow.providers.google.cloud.sensors.dataflow import DataflowJobStatusSensor
from airflow.providers.google.cloud.operators.bigquery import BigQueryCheckOperator
from airflow.operators.python import PythonOperator

default_args = {
    'owner': 'data-eng',
    'depends_on_past': False,
    'email_on_failure': True,
    'email_on_retry': False,
    'email': ['alerts@yourcompany.com'],
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}

def validate_input(**context):
    """Pre-flight checks before starting pipeline"""
    from google.cloud import storage
    
    execution_date = context['ds']
    bucket_name = 'your-raw-data-bucket'
    prefix = f'raw_data/{execution_date}/'
    
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blobs = list(bucket.list_blobs(prefix=prefix))
    
    if not blobs:
        raise ValueError(f"No files found for {execution_date}")
    
    print(f"Found {len(blobs)} files to process")
    return True

with DAG(
    'daily_etl_pipeline',
    default_args=default_args,
    description='Daily ETL pipeline using Dataflow',
    schedule_interval='0 2 * * *',  # 2 AM daily
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=['dataflow', 'etl', 'production'],
) as dag:

    # Task 1: Validate input data exists
    validate = PythonOperator(
        task_id='validate_input_data',
        python_callable=validate_input,
        provide_context=True,
    )

    # Task 2: Run Dataflow job
    run_dataflow = DataflowTemplatedJobStartOperator(
        task_id='transform_data',
        template='gs://your-project-dataflow-templates/beam-etl-pipeline',
        project_id='your-project',
        location='us-central1',
        parameters={
            'input_path': 'gs://your-raw-data-bucket/raw_data/{{ ds }}/*.json',
            'output_table': 'your-project:processed_data.daily_facts',
            'date': '{{ ds }}',
            'temp_location': 'gs://your-project-dataflow-temp/temp',
        },
        dataflow_default_options={
            'serviceAccountEmail': 'dataflow@your-project.iam.gserviceaccount.com',
            'network': 'dataplatform-dev-vpc',
            'subnetwork': 'regions/us-central1/subnetworks/dataplatform-dev-gke-subnet',
            'ipConfiguration': 'WORKER_IP_PRIVATE',
            'maxNumWorkers': 20,
            'workerMachineType': 'n1-standard-4',
            'usePublicIps': False,
        },
        poll_sleep=10,
        wait_until_finished=True,
    )

    # Task 3: Validate output
    validate_output = BigQueryCheckOperator(
        task_id='validate_output',
        sql=f'''
            SELECT COUNT(*) > 0
            FROM `your-project.processed_data.daily_facts`
            WHERE DATE(timestamp) = DATE('{{{{ ds }}}}')
        ''',
        use_legacy_sql=False,
    )

    # Task 4: Send completion notification
    def send_notification(**context):
        """Send Slack/email notification"""
        from google.cloud import monitoring_v3
        
        # Log custom metric for monitoring
        print(f"Pipeline completed for {context['ds']}")
        # Add your notification logic here
        return True

    notify = PythonOperator(
        task_id='send_notification',
        python_callable=send_notification,
        provide_context=True,
    )

    # Define task dependencies
    validate >> run_dataflow >> validate_output >> notify
