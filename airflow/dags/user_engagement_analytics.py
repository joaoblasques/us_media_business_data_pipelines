"""
User Engagement Analytics Pipeline

This DAG processes user interaction data to generate engagement metrics
for a media business. It handles sessionization, engagement scoring, and
feature generation for ML models.

Business Value:
- Understand user behavior patterns
- Generate features for recommendation and churn models
- Identify highly engaged vs at-risk users
- Track content consumption trends

Schedule: Hourly
Owner: Data Engineering Team
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.providers.google.cloud.operators.bigquery import (
    BigQueryCreateEmptyTableOperator,
    BigQueryInsertJobOperator,
    BigQueryCheckOperator,
)
from airflow.providers.google.cloud.operators.gcs import GCSListObjectsOperator
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.operators.empty import EmptyOperator
from airflow.utils.trigger_rule import TriggerRule
from google.cloud import bigquery, storage
import json

# Configuration
PROJECT_ID = "{{ var.value.gcp_project_id }}"
DATASET_ID = "user_analytics"
RAW_BUCKET = "{{ var.value.raw_data_bucket }}"
PROCESSED_BUCKET = "{{ var.value.processed_data_bucket }}"

default_args = {
    'owner': 'data-eng',
    'depends_on_past': False,
    'email_on_failure': True,
    'email_on_retry': False,
    'email': ['data-eng@company.com'],
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'execution_timeout': timedelta(hours=2),
}


def validate_input_data(**context):
    """
    Validate that input data exists for processing window.

    Checks:
    - Files exist in GCS for the execution hour
    - Files are not empty
    - Minimum record count threshold is met
    """
    execution_date = context['logical_date']
    execution_hour = execution_date.strftime('%Y-%m-%d-%H')

    client = storage.Client()
    bucket = client.bucket(RAW_BUCKET.replace('gs://', ''))

    # Check for user events
    prefix = f'user_events/date={execution_date.strftime("%Y-%m-%d")}/hour={execution_date.hour:02d}/'
    blobs = list(bucket.list_blobs(prefix=prefix))

    if not blobs:
        raise ValueError(f"No user event files found for {execution_hour}")

    # Validate file sizes
    total_size = sum(blob.size for blob in blobs)
    if total_size < 1000:  # Less than 1KB suggests empty or corrupt files
        raise ValueError(f"Files too small for {execution_hour}: {total_size} bytes")

    context['ti'].xcom_push(key='file_count', value=len(blobs))
    context['ti'].xcom_push(key='total_size_mb', value=round(total_size / 1024 / 1024, 2))

    print(f"✅ Validation passed: {len(blobs)} files, {total_size / 1024 / 1024:.2f} MB")
    return True


def check_data_quality_gate(**context):
    """
    Decide whether to proceed with processing based on data availability.
    """
    file_count = context['ti'].xcom_pull(key='file_count', task_ids='validate_input_data')

    if file_count and file_count > 0:
        return 'sessionize_user_events'
    else:
        return 'skip_processing'


def calculate_engagement_metrics(**context):
    """
    Calculate advanced engagement metrics using Python.

    This demonstrates Python processing that could be done for custom
    business logic before writing to BigQuery.
    """
    from google.cloud import bigquery

    execution_date = context['logical_date']
    client = bigquery.Client()

    # Example: Calculate engagement score weights (could come from config)
    engagement_weights = {
        'video_play': 1.0,
        'video_complete': 5.0,
        'like': 2.0,
        'share': 3.0,
        'comment': 4.0,
        'search': 0.5,
        'click': 0.3,
    }

    # Store weights in XCom for SQL query
    context['ti'].xcom_push(key='engagement_weights', value=engagement_weights)

    print(f"📊 Engagement weights configured: {engagement_weights}")
    return engagement_weights


def send_pipeline_metrics(**context):
    """
    Send metrics about pipeline execution to monitoring system.

    In production, this would send to Prometheus, Cloud Monitoring, or similar.
    """
    execution_date = context['logical_date']

    # Get metrics from previous tasks
    file_count = context['ti'].xcom_pull(key='file_count', task_ids='validate_input_data')
    total_size_mb = context['ti'].xcom_pull(key='total_size_mb', task_ids='validate_input_data')

    metrics = {
        'pipeline': 'user_engagement_analytics',
        'execution_date': execution_date.isoformat(),
        'status': 'success',
        'input_files': file_count,
        'input_size_mb': total_size_mb,
        'duration_seconds': (datetime.now() - execution_date).total_seconds(),
    }

    # In production: Send to monitoring system
    print(f"📈 Pipeline Metrics: {json.dumps(metrics, indent=2)}")

    # Could send to Pub/Sub, Cloud Monitoring, etc.
    return metrics


with DAG(
    'user_engagement_analytics',
    default_args=default_args,
    description='Hourly user engagement analytics for media platform',
    schedule_interval='@hourly',
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=['production', 'analytics', 'user-engagement', 'hourly'],
    max_active_runs=3,
    doc_md=__doc__,
) as dag:

    # Task 1: Validate input data
    validate_input = PythonOperator(
        task_id='validate_input_data',
        python_callable=validate_input_data,
        provide_context=True,
    )

    # Task 2: Quality gate - decide if we have enough data
    quality_gate = BranchPythonOperator(
        task_id='quality_gate',
        python_callable=check_data_quality_gate,
        provide_context=True,
    )

    # Task 3a: Skip if no data
    skip_processing = EmptyOperator(
        task_id='skip_processing',
    )

    # Task 3b: Sessionize user events
    # Groups events into sessions (30-min inactivity threshold)
    sessionize = BigQueryInsertJobOperator(
        task_id='sessionize_user_events',
        configuration={
            "query": {
                "query": f"""
                    CREATE OR REPLACE TABLE `{PROJECT_ID}.{DATASET_ID}.user_sessions_{{{{ ds_nodash }}}}_{{{{ execution_date.hour }}}}`
                    PARTITION BY DATE(session_start_time)
                    CLUSTER BY user_id, platform
                    AS
                    WITH events_with_session_gap AS (
                      SELECT
                        user_id,
                        event_timestamp,
                        event_type,
                        content_id,
                        platform,
                        device_type,
                        country,
                        -- Calculate time since last event for this user
                        TIMESTAMP_DIFF(
                          event_timestamp,
                          LAG(event_timestamp) OVER (PARTITION BY user_id ORDER BY event_timestamp),
                          MINUTE
                        ) AS minutes_since_last_event,
                        -- New session if gap > 30 minutes or first event
                        CASE
                          WHEN LAG(event_timestamp) OVER (PARTITION BY user_id ORDER BY event_timestamp) IS NULL THEN 1
                          WHEN TIMESTAMP_DIFF(
                            event_timestamp,
                            LAG(event_timestamp) OVER (PARTITION BY user_id ORDER BY event_timestamp),
                            MINUTE
                          ) > 30 THEN 1
                          ELSE 0
                        END AS is_new_session
                      FROM `{PROJECT_ID}.{DATASET_ID}.raw_user_events`
                      WHERE DATE(event_timestamp) = '{{{{ ds }}}}'
                        AND EXTRACT(HOUR FROM event_timestamp) = {{{{ execution_date.hour }}}}
                    ),
                    sessions AS (
                      SELECT
                        user_id,
                        event_timestamp,
                        event_type,
                        content_id,
                        platform,
                        device_type,
                        country,
                        -- Create unique session ID
                        CONCAT(
                          user_id, '_',
                          CAST(SUM(is_new_session) OVER (
                            PARTITION BY user_id ORDER BY event_timestamp
                          ) AS STRING)
                        ) AS session_id
                      FROM events_with_session_gap
                    )
                    SELECT
                      session_id,
                      user_id,
                      MIN(event_timestamp) AS session_start_time,
                      MAX(event_timestamp) AS session_end_time,
                      TIMESTAMP_DIFF(MAX(event_timestamp), MIN(event_timestamp), SECOND) AS session_duration_seconds,
                      COUNT(*) AS event_count,
                      COUNT(DISTINCT content_id) AS unique_content_viewed,
                      ANY_VALUE(platform) AS platform,
                      ANY_VALUE(device_type) AS device_type,
                      ANY_VALUE(country) AS country,
                      -- Event type breakdown
                      COUNTIF(event_type = 'video_play') AS video_plays,
                      COUNTIF(event_type = 'video_complete') AS video_completes,
                      COUNTIF(event_type = 'like') AS likes,
                      COUNTIF(event_type = 'share') AS shares,
                      COUNTIF(event_type = 'comment') AS comments,
                      COUNTIF(event_type = 'search') AS searches,
                      COUNTIF(event_type = 'click') AS clicks,
                      CURRENT_TIMESTAMP() AS processed_at
                    FROM sessions
                    GROUP BY session_id, user_id
                    HAVING session_duration_seconds >= 10  -- Filter out very short sessions
                """,
                "useLegacySql": False,
                "priority": "INTERACTIVE",
            }
        },
    )

    # Task 4: Calculate engagement metrics
    calc_metrics = PythonOperator(
        task_id='calculate_engagement_metrics',
        python_callable=calculate_engagement_metrics,
        provide_context=True,
    )

    # Task 5: Aggregate to user-level daily metrics
    aggregate_daily = BigQueryInsertJobOperator(
        task_id='aggregate_daily_metrics',
        configuration={
            "query": {
                "query": f"""
                    CREATE OR REPLACE TABLE `{PROJECT_ID}.{DATASET_ID}.daily_user_engagement`
                    PARTITION BY DATE(activity_date)
                    CLUSTER BY user_id
                    AS
                    WITH hourly_sessions AS (
                      SELECT *
                      FROM `{PROJECT_ID}.{DATASET_ID}.user_sessions_*`
                      WHERE _TABLE_SUFFIX = FORMAT_TIMESTAMP('%Y%m%d_%H', TIMESTAMP('{{{{ ds }}}} {{{{ execution_date.hour }}}}:00:00'))
                    ),
                    user_daily_agg AS (
                      SELECT
                        user_id,
                        DATE(session_start_time) AS activity_date,
                        COUNT(DISTINCT session_id) AS session_count,
                        SUM(session_duration_seconds) AS total_time_seconds,
                        SUM(event_count) AS total_events,
                        SUM(unique_content_viewed) AS total_unique_content,
                        AVG(session_duration_seconds) AS avg_session_duration,
                        -- Engagement score: weighted sum of actions
                        (
                          SUM(video_plays) * 1.0 +
                          SUM(video_completes) * 5.0 +
                          SUM(likes) * 2.0 +
                          SUM(shares) * 3.0 +
                          SUM(comments) * 4.0 +
                          SUM(searches) * 0.5 +
                          SUM(clicks) * 0.3
                        ) AS engagement_score,
                        -- Activity breakdown
                        SUM(video_plays) AS total_video_plays,
                        SUM(video_completes) AS total_video_completes,
                        SUM(likes) AS total_likes,
                        SUM(shares) AS total_shares,
                        SUM(comments) AS total_comments,
                        -- Platform distribution
                        ARRAY_AGG(DISTINCT platform IGNORE NULLS) AS platforms_used,
                        -- Device distribution
                        ARRAY_AGG(DISTINCT device_type IGNORE NULLS) AS devices_used,
                        CURRENT_TIMESTAMP() AS processed_at
                      FROM hourly_sessions
                      GROUP BY user_id, activity_date
                    )
                    SELECT
                      user_id,
                      activity_date,
                      session_count,
                      total_time_seconds,
                      ROUND(total_time_seconds / 60.0, 2) AS total_time_minutes,
                      total_events,
                      total_unique_content,
                      ROUND(avg_session_duration, 2) AS avg_session_duration_seconds,
                      ROUND(engagement_score, 2) AS engagement_score,
                      -- Engagement tier classification
                      CASE
                        WHEN engagement_score >= 100 THEN 'highly_engaged'
                        WHEN engagement_score >= 50 THEN 'moderately_engaged'
                        WHEN engagement_score >= 20 THEN 'lightly_engaged'
                        ELSE 'minimally_engaged'
                      END AS engagement_tier,
                      -- Activity flags
                      total_video_plays > 0 AS watched_video,
                      total_video_completes > 0 AS completed_video,
                      total_comments > 0 AS is_commenter,
                      total_shares > 0 AS is_sharer,
                      platforms_used,
                      devices_used,
                      processed_at
                    FROM user_daily_agg
                    WHERE engagement_score > 0  -- Only users with actual engagement
                """,
                "useLegacySql": False,
                "writeDisposition": "WRITE_TRUNCATE",
            }
        },
    )

    # Task 6: Generate ML features for models
    generate_ml_features = BigQueryInsertJobOperator(
        task_id='generate_ml_features',
        configuration={
            "query": {
                "query": f"""
                    CREATE OR REPLACE TABLE `{PROJECT_ID}.{DATASET_ID}.user_engagement_features`
                    PARTITION BY feature_date
                    CLUSTER BY user_id
                    AS
                    WITH recent_7_days AS (
                      SELECT
                        user_id,
                        '{{{{ ds }}}}' AS feature_date,
                        -- 7-day rolling metrics
                        COUNT(DISTINCT activity_date) AS days_active_7d,
                        SUM(session_count) AS sessions_7d,
                        SUM(total_time_minutes) AS minutes_watched_7d,
                        SUM(total_unique_content) AS unique_content_7d,
                        AVG(engagement_score) AS avg_engagement_score_7d,
                        MAX(engagement_score) AS max_engagement_score_7d,
                        -- Trend indicators
                        (SUM(CASE WHEN activity_date >= DATE_SUB('{{{{ ds }}}}', INTERVAL 3 DAY) THEN engagement_score ELSE 0 END) /
                         NULLIF(SUM(CASE WHEN activity_date < DATE_SUB('{{{{ ds }}}}', INTERVAL 3 DAY) THEN engagement_score ELSE 0 END), 0)) AS engagement_trend_3d,
                        -- Content preferences
                        SUM(total_video_completes) AS video_completions_7d,
                        SUM(total_comments) AS comments_7d,
                        SUM(total_shares) AS shares_7d,
                        -- Behavioral flags
                        MAX(CASE WHEN engagement_tier = 'highly_engaged' THEN 1 ELSE 0 END) AS was_highly_engaged_7d,
                        MIN(CASE WHEN engagement_tier IN ('lightly_engaged', 'minimally_engaged') THEN 1 ELSE 0 END) AS had_low_engagement_7d
                      FROM `{PROJECT_ID}.{DATASET_ID}.daily_user_engagement`
                      WHERE activity_date BETWEEN DATE_SUB('{{{{ ds }}}}', INTERVAL 7 DAY) AND '{{{{ ds }}}}'
                      GROUP BY user_id
                    ),
                    recent_30_days AS (
                      SELECT
                        user_id,
                        -- 30-day rolling metrics
                        COUNT(DISTINCT activity_date) AS days_active_30d,
                        SUM(session_count) AS sessions_30d,
                        SUM(total_time_minutes) AS minutes_watched_30d,
                        AVG(engagement_score) AS avg_engagement_score_30d
                      FROM `{PROJECT_ID}.{DATASET_ID}.daily_user_engagement`
                      WHERE activity_date BETWEEN DATE_SUB('{{{{ ds }}}}', INTERVAL 30 DAY) AND '{{{{ ds }}}}'
                      GROUP BY user_id
                    )
                    SELECT
                      r7.user_id,
                      PARSE_DATE('%Y-%m-%d', r7.feature_date) AS feature_date,
                      -- 7-day features
                      r7.days_active_7d,
                      r7.sessions_7d,
                      r7.minutes_watched_7d,
                      r7.unique_content_7d,
                      ROUND(r7.avg_engagement_score_7d, 2) AS avg_engagement_score_7d,
                      r7.max_engagement_score_7d,
                      ROUND(r7.engagement_trend_3d, 2) AS engagement_trend_3d,
                      r7.video_completions_7d,
                      r7.comments_7d,
                      r7.shares_7d,
                      r7.was_highly_engaged_7d,
                      r7.had_low_engagement_7d,
                      -- 30-day features
                      r30.days_active_30d,
                      r30.sessions_30d,
                      r30.minutes_watched_30d,
                      ROUND(r30.avg_engagement_score_30d, 2) AS avg_engagement_score_30d,
                      -- Derived features
                      ROUND(r7.days_active_7d / 7.0, 2) AS activity_rate_7d,
                      ROUND(r30.days_active_30d / 30.0, 2) AS activity_rate_30d,
                      ROUND(r7.minutes_watched_7d / NULLIF(r7.sessions_7d, 0), 2) AS avg_minutes_per_session_7d,
                      -- Churn risk indicators
                      CASE
                        WHEN r7.days_active_7d = 0 THEN 'high_risk'
                        WHEN r7.days_active_7d <= 2 AND r7.avg_engagement_score_7d < 20 THEN 'medium_risk'
                        WHEN r7.engagement_trend_3d < 0.5 THEN 'medium_risk'
                        ELSE 'low_risk'
                      END AS churn_risk_segment,
                      CURRENT_TIMESTAMP() AS created_at
                    FROM recent_7_days r7
                    LEFT JOIN recent_30_days r30 ON r7.user_id = r30.user_id
                """,
                "useLegacySql": False,
                "writeDisposition": "WRITE_APPEND",
            }
        },
    )

    # Task 7: Data quality validation
    validate_output = BigQueryCheckOperator(
        task_id='validate_output',
        sql=f"""
            SELECT COUNT(*) > 0
            FROM `{PROJECT_ID}.{DATASET_ID}.daily_user_engagement`
            WHERE activity_date = '{{{{ ds }}}}'
        """,
        use_legacy_sql=False,
    )

    # Task 8: Check for anomalies
    check_anomalies = BigQueryCheckOperator(
        task_id='check_anomalies',
        sql=f"""
            WITH today_metrics AS (
              SELECT
                COUNT(DISTINCT user_id) AS active_users,
                AVG(engagement_score) AS avg_engagement,
                SUM(total_time_minutes) AS total_minutes
              FROM `{PROJECT_ID}.{DATASET_ID}.daily_user_engagement`
              WHERE activity_date = '{{{{ ds }}}}'
            ),
            historical_avg AS (
              SELECT
                AVG(COUNT(DISTINCT user_id)) AS avg_active_users,
                AVG(AVG(engagement_score)) AS avg_historical_engagement
              FROM `{PROJECT_ID}.{DATASET_ID}.daily_user_engagement`
              WHERE activity_date BETWEEN DATE_SUB('{{{{ ds }}}}', INTERVAL 14 DAY) AND DATE_SUB('{{{{ ds }}}}', INTERVAL 1 DAY)
              GROUP BY activity_date
            )
            SELECT
              -- Check if today's metrics are within 50% of historical average
              tm.active_users >= (ha.avg_active_users * 0.5) AND
              tm.avg_engagement >= (ha.avg_historical_engagement * 0.5)
            FROM today_metrics tm, historical_avg ha
        """,
        use_legacy_sql=False,
    )

    # Task 9: Send metrics
    send_metrics = PythonOperator(
        task_id='send_pipeline_metrics',
        python_callable=send_pipeline_metrics,
        provide_context=True,
        trigger_rule=TriggerRule.ALL_DONE,  # Run even if upstream tasks fail
    )

    # Task 10: Join point for skip branch
    join = EmptyOperator(
        task_id='join',
        trigger_rule=TriggerRule.NONE_FAILED_MIN_ONE_SUCCESS,
    )

    # Define task dependencies
    validate_input >> quality_gate
    quality_gate >> [skip_processing, sessionize]

    sessionize >> calc_metrics >> aggregate_daily >> generate_ml_features
    generate_ml_features >> validate_output >> check_anomalies >> join

    skip_processing >> join
    join >> send_metrics
