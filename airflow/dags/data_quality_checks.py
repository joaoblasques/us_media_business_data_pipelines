"""
Data Quality Validation Pipeline

This DAG runs comprehensive data quality checks using Great Expectations
on all critical tables in the data warehouse.

Business Value:
- Prevent bad data from propagating downstream
- Catch data issues early before they affect analytics or ML models
- Build trust in data platform
- Provide data quality monitoring and alerting

Schedule: Hourly (after data ingestion)
Owner: Data Engineering Team
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.providers.google.cloud.operators.bigquery import BigQueryCheckOperator
from airflow.operators.empty import EmptyOperator
from airflow.utils.trigger_rule import TriggerRule
from google.cloud import bigquery
import json
import logging

logger = logging.getLogger(__name__)

# Configuration
PROJECT_ID = "{{ var.value.gcp_project_id }}"
DATASET_ID = "user_analytics"

default_args = {
    'owner': 'data-eng',
    'depends_on_past': False,
    'email_on_failure': True,
    'email_on_retry': False,
    'email': ['data-quality@company.com'],
    'retries': 1,
    'retry_delay': timedelta(minutes=3),
}


def check_table_exists(**context):
    """
    Check if required tables exist before running quality checks.
    """
    client = bigquery.Client()
    execution_date = context['logical_date']

    required_tables = [
        f"{DATASET_ID}.daily_user_engagement",
        f"{DATASET_ID}.user_engagement_features",
    ]

    missing_tables = []
    for table_id in required_tables:
        try:
            full_table_id = f"{PROJECT_ID}.{table_id}"
            client.get_table(full_table_id)
            logger.info(f"✅ Table exists: {table_id}")
        except Exception as e:
            logger.warning(f"❌ Table missing: {table_id}")
            missing_tables.append(table_id)

    if missing_tables:
        logger.warning(f"Missing tables: {missing_tables}")
        context['ti'].xcom_push(key='missing_tables', value=missing_tables)
        return 'skip_quality_checks'
    else:
        return 'validate_engagement_data'


def validate_engagement_data_quality(**context):
    """
    Run comprehensive data quality checks on user engagement data.

    This simulates Great Expectations validations.
    In production, use actual Great Expectations checkpoints.
    """
    client = bigquery.Client()
    execution_date = context['logical_date']

    validation_results = {
        "table": "daily_user_engagement",
        "execution_date": execution_date.isoformat(),
        "checks": [],
        "passed": 0,
        "failed": 0,
    }

    # Check 1: Row count validation
    query = f"""
        SELECT COUNT(*) as row_count
        FROM `{PROJECT_ID}.{DATASET_ID}.daily_user_engagement`
        WHERE activity_date = '{execution_date.strftime("%Y-%m-%d")}'
    """
    result = list(client.query(query).result())[0]
    row_count = result['row_count']

    if row_count > 0:
        validation_results["checks"].append({
            "check": "row_count_positive",
            "status": "passed",
            "value": row_count,
        })
        validation_results["passed"] += 1
    else:
        validation_results["checks"].append({
            "check": "row_count_positive",
            "status": "failed",
            "value": row_count,
            "message": "No records found for execution date",
        })
        validation_results["failed"] += 1

    # Check 2: Null rate validation for critical columns
    null_check_query = f"""
        SELECT
            COUNTIF(user_id IS NULL) as null_user_ids,
            COUNTIF(engagement_score IS NULL) as null_engagement_scores,
            COUNTIF(total_time_seconds IS NULL) as null_time_seconds,
            COUNT(*) as total_rows
        FROM `{PROJECT_ID}.{DATASET_ID}.daily_user_engagement`
        WHERE activity_date = '{execution_date.strftime("%Y-%m-%d")}'
    """
    result = list(client.query(null_check_query).result())[0]

    null_checks = [
        ("user_id", result['null_user_ids'], result['total_rows']),
        ("engagement_score", result['null_engagement_scores'], result['total_rows']),
        ("total_time_seconds", result['null_time_seconds'], result['total_rows']),
    ]

    for column, null_count, total in null_checks:
        null_rate = (null_count / total * 100) if total > 0 else 0
        threshold = 5.0  # 5% threshold

        if null_rate <= threshold:
            validation_results["checks"].append({
                "check": f"null_rate_{column}",
                "status": "passed",
                "value": round(null_rate, 2),
                "threshold": threshold,
            })
            validation_results["passed"] += 1
        else:
            validation_results["checks"].append({
                "check": f"null_rate_{column}",
                "status": "failed",
                "value": round(null_rate, 2),
                "threshold": threshold,
                "message": f"Null rate {null_rate:.2f}% exceeds threshold {threshold}%",
            })
            validation_results["failed"] += 1

    # Check 3: Data freshness (data should be from today)
    freshness_query = f"""
        SELECT
            MAX(processed_at) as latest_processed,
            TIMESTAMP_DIFF(CURRENT_TIMESTAMP(), MAX(processed_at), HOUR) as hours_since_update
        FROM `{PROJECT_ID}.{DATASET_ID}.daily_user_engagement`
        WHERE activity_date = '{execution_date.strftime("%Y-%m-%d")}'
    """
    result = list(client.query(freshness_query).result())[0]
    hours_since_update = result['hours_since_update'] if result['hours_since_update'] else 0

    freshness_threshold = 6  # 6 hours
    if hours_since_update <= freshness_threshold:
        validation_results["checks"].append({
            "check": "data_freshness",
            "status": "passed",
            "value": hours_since_update,
            "threshold": freshness_threshold,
        })
        validation_results["passed"] += 1
    else:
        validation_results["checks"].append({
            "check": "data_freshness",
            "status": "failed",
            "value": hours_since_update,
            "threshold": freshness_threshold,
            "message": f"Data is {hours_since_update} hours old, exceeds {freshness_threshold}h threshold",
        })
        validation_results["failed"] += 1

    # Check 4: Value range validation
    range_query = f"""
        SELECT
            MIN(engagement_score) as min_score,
            MAX(engagement_score) as max_score,
            AVG(engagement_score) as avg_score,
            STDDEV(engagement_score) as stddev_score
        FROM `{PROJECT_ID}.{DATASET_ID}.daily_user_engagement`
        WHERE activity_date = '{execution_date.strftime("%Y-%m-%d")}'
    """
    result = list(client.query(range_query).result())[0]

    if result['min_score'] >= 0 and result['max_score'] <= 1000:  # Reasonable range
        validation_results["checks"].append({
            "check": "engagement_score_range",
            "status": "passed",
            "min": round(result['min_score'], 2) if result['min_score'] else 0,
            "max": round(result['max_score'], 2) if result['max_score'] else 0,
            "avg": round(result['avg_score'], 2) if result['avg_score'] else 0,
        })
        validation_results["passed"] += 1
    else:
        validation_results["checks"].append({
            "check": "engagement_score_range",
            "status": "failed",
            "min": result['min_score'],
            "max": result['max_score'],
            "message": "Engagement scores outside expected range [0, 1000]",
        })
        validation_results["failed"] += 1

    # Check 5: Duplicate detection
    duplicate_query = f"""
        SELECT
            user_id,
            activity_date,
            COUNT(*) as duplicate_count
        FROM `{PROJECT_ID}.{DATASET_ID}.daily_user_engagement`
        WHERE activity_date = '{execution_date.strftime("%Y-%m-%d")}'
        GROUP BY user_id, activity_date
        HAVING COUNT(*) > 1
    """
    duplicates = list(client.query(duplicate_query).result())

    if len(duplicates) == 0:
        validation_results["checks"].append({
            "check": "no_duplicates",
            "status": "passed",
            "value": 0,
        })
        validation_results["passed"] += 1
    else:
        validation_results["checks"].append({
            "check": "no_duplicates",
            "status": "failed",
            "value": len(duplicates),
            "message": f"Found {len(duplicates)} duplicate user-date combinations",
        })
        validation_results["failed"] += 1

    # Store results
    context['ti'].xcom_push(key='validation_results', value=validation_results)

    logger.info(f"Data Quality Results: {validation_results['passed']} passed, {validation_results['failed']} failed")

    return validation_results


def validate_features_quality(**context):
    """
    Validate ML feature table quality.
    """
    client = bigquery.Client()
    execution_date = context['logical_date']

    validation_results = {
        "table": "user_engagement_features",
        "execution_date": execution_date.isoformat(),
        "checks": [],
        "passed": 0,
        "failed": 0,
    }

    # Check 1: Feature completeness
    completeness_query = f"""
        SELECT
            COUNT(*) as total_users,
            COUNTIF(days_active_7d IS NOT NULL) as has_days_active,
            COUNTIF(engagement_score_7d IS NOT NULL) as has_engagement_score,
            COUNTIF(churn_risk_segment IS NOT NULL) as has_churn_segment
        FROM `{PROJECT_ID}.{DATASET_ID}.user_engagement_features`
        WHERE feature_date = '{execution_date.strftime("%Y-%m-%d")}'
    """
    result = list(client.query(completeness_query).result())[0]
    total_users = result['total_users']

    if total_users > 0:
        completeness_rate = (result['has_days_active'] / total_users) * 100

        if completeness_rate >= 95:  # 95% threshold
            validation_results["checks"].append({
                "check": "feature_completeness",
                "status": "passed",
                "value": round(completeness_rate, 2),
            })
            validation_results["passed"] += 1
        else:
            validation_results["checks"].append({
                "check": "feature_completeness",
                "status": "failed",
                "value": round(completeness_rate, 2),
                "message": f"Only {completeness_rate:.2f}% of features are complete",
            })
            validation_results["failed"] += 1
    else:
        validation_results["checks"].append({
            "check": "feature_completeness",
            "status": "failed",
            "value": 0,
            "message": "No feature records found",
        })
        validation_results["failed"] += 1

    # Check 2: Feature value distribution
    distribution_query = f"""
        SELECT
            APPROX_QUANTILES(days_active_7d, 100)[OFFSET(50)] as median_days_active,
            APPROX_QUANTILES(avg_engagement_score_7d, 100)[OFFSET(50)] as median_engagement,
            COUNT(DISTINCT churn_risk_segment) as distinct_risk_segments
        FROM `{PROJECT_ID}.{DATASET_ID}.user_engagement_features`
        WHERE feature_date = '{execution_date.strftime("%Y-%m-%d")}'
    """
    result = list(client.query(distribution_query).result())[0]

    # Validate churn risk segments are populated
    if result['distinct_risk_segments'] >= 2:  # At least 2 different risk levels
        validation_results["checks"].append({
            "check": "churn_segment_distribution",
            "status": "passed",
            "value": result['distinct_risk_segments'],
        })
        validation_results["passed"] += 1
    else:
        validation_results["checks"].append({
            "check": "churn_segment_distribution",
            "status": "failed",
            "value": result['distinct_risk_segments'],
            "message": "Insufficient churn risk segment diversity",
        })
        validation_results["failed"] += 1

    context['ti'].xcom_push(key='feature_validation_results', value=validation_results)

    logger.info(f"Feature Quality Results: {validation_results['passed']} passed, {validation_results['failed']} failed")

    return validation_results


def evaluate_quality_gate(**context):
    """
    Decide whether data quality is sufficient to proceed.
    """
    engagement_results = context['ti'].xcom_pull(key='validation_results', task_ids='validate_engagement_data')
    feature_results = context['ti'].xcom_pull(key='feature_validation_results', task_ids='validate_features_quality')

    total_passed = (engagement_results['passed'] if engagement_results else 0) + \
                   (feature_results['passed'] if feature_results else 0)
    total_failed = (engagement_results['failed'] if engagement_results else 0) + \
                   (feature_results['failed'] if feature_results else 0)

    failure_rate = (total_failed / (total_passed + total_failed) * 100) if (total_passed + total_failed) > 0 else 100

    # Allow up to 20% failure rate
    if failure_rate <= 20:
        logger.info(f"✅ Quality gate PASSED: {failure_rate:.2f}% failure rate")
        return 'quality_passed'
    else:
        logger.error(f"❌ Quality gate FAILED: {failure_rate:.2f}% failure rate")
        return 'quality_failed'


def send_quality_report(**context):
    """
    Send data quality report to monitoring system.
    """
    engagement_results = context['ti'].xcom_pull(key='validation_results', task_ids='validate_engagement_data')
    feature_results = context['ti'].xcom_pull(key='feature_validation_results', task_ids='validate_features_quality')

    report = {
        "pipeline": "data_quality_checks",
        "execution_date": context['logical_date'].isoformat(),
        "tables_validated": 2,
        "engagement_data": engagement_results,
        "feature_data": feature_results,
        "overall_status": "passed" if engagement_results and feature_results else "failed",
    }

    # In production: Send to Slack, PagerDuty, Cloud Monitoring, etc.
    logger.info(f"📊 Data Quality Report:\n{json.dumps(report, indent=2)}")

    return report


def block_downstream_pipelines(**context):
    """
    Block downstream pipelines if quality is poor.

    In production, this would:
    - Update a status table that downstream DAGs check
    - Send alerts to on-call team
    - Create incidents in incident management system
    """
    logger.error("🚫 BLOCKING DOWNSTREAM PIPELINES due to data quality issues")
    logger.error("Action required: Investigate data quality failures before proceeding")

    # In production: Update status table
    # UPDATE quality_status SET status = 'FAILED' WHERE date = execution_date

    return "blocked"


with DAG(
    'data_quality_checks',
    default_args=default_args,
    description='Comprehensive data quality validation using Great Expectations patterns',
    schedule_interval='0 * * * *',  # Hourly
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=['production', 'data-quality', 'validation', 'critical'],
    doc_md=__doc__,
) as dag:

    # Task 1: Check if tables exist
    check_tables = BranchPythonOperator(
        task_id='check_table_exists',
        python_callable=check_table_exists,
        provide_context=True,
    )

    # Task 2: Skip if tables don't exist
    skip_checks = EmptyOperator(
        task_id='skip_quality_checks',
    )

    # Task 3: Validate engagement data
    validate_engagement = PythonOperator(
        task_id='validate_engagement_data',
        python_callable=validate_engagement_data_quality,
        provide_context=True,
    )

    # Task 4: Validate feature data
    validate_features = PythonOperator(
        task_id='validate_features_quality',
        python_callable=validate_features_quality,
        provide_context=True,
    )

    # Task 5: Quality gate decision
    quality_gate = BranchPythonOperator(
        task_id='evaluate_quality_gate',
        python_callable=evaluate_quality_gate,
        provide_context=True,
    )

    # Task 6a: Quality passed
    quality_passed = EmptyOperator(
        task_id='quality_passed',
    )

    # Task 6b: Quality failed
    quality_failed = PythonOperator(
        task_id='quality_failed',
        python_callable=block_downstream_pipelines,
        provide_context=True,
    )

    # Task 7: Send report (runs regardless of outcome)
    send_report = PythonOperator(
        task_id='send_quality_report',
        python_callable=send_quality_report,
        provide_context=True,
        trigger_rule=TriggerRule.ALL_DONE,
    )

    # Define task dependencies
    check_tables >> [skip_checks, validate_engagement]
    validate_engagement >> validate_features >> quality_gate
    quality_gate >> [quality_passed, quality_failed]
    [quality_passed, quality_failed, skip_checks] >> send_report
