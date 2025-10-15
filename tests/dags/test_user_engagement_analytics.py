"""
Unit tests for user_engagement_analytics DAG

Tests DAG structure, task dependencies, and configuration.
"""

import pytest
from datetime import datetime, timedelta
from airflow.models import DagBag
from airflow.utils.dag_cycle_tester import check_cycle


class TestUserEngagementAnalyticsDAG:
    """Test suite for user_engagement_analytics DAG."""

    @pytest.fixture(scope="class")
    def dagbag(self):
        """Load all DAGs from the dags folder."""
        return DagBag(dag_folder='airflow/dags', include_examples=False)

    @pytest.fixture(scope="class")
    def dag(self, dagbag):
        """Get the specific DAG we're testing."""
        dag_id = 'user_engagement_analytics'
        assert dag_id in dagbag.dags, f"DAG '{dag_id}' not found in DagBag"
        return dagbag.dags[dag_id]

    def test_dag_loaded(self, dag):
        """Test that DAG is loaded without errors."""
        assert dag is not None
        assert dag.dag_id == 'user_engagement_analytics'

    def test_dag_has_tags(self, dag):
        """Test that DAG has appropriate tags."""
        assert 'production' in dag.tags
        assert 'analytics' in dag.tags
        assert 'user-engagement' in dag.tags

    def test_dag_schedule_interval(self, dag):
        """Test that DAG has correct schedule interval."""
        assert dag.schedule_interval == '@hourly'

    def test_dag_has_owner(self, dag):
        """Test that DAG has an owner configured."""
        assert dag.default_args.get('owner') == 'data-eng'

    def test_dag_has_retries(self, dag):
        """Test that DAG has retry configuration."""
        assert dag.default_args.get('retries') == 2
        assert dag.default_args.get('retry_delay') == timedelta(minutes=5)

    def test_dag_has_email_config(self, dag):
        """Test that DAG has email alerting configured."""
        assert dag.default_args.get('email_on_failure') == True
        assert 'email' in dag.default_args
        assert len(dag.default_args.get('email', [])) > 0

    def test_dag_no_cycles(self, dag):
        """Test that DAG has no circular dependencies."""
        check_cycle(dag)  # Will raise if there's a cycle

    def test_dag_task_count(self, dag):
        """Test that DAG has expected number of tasks."""
        # Should have at least 10 tasks based on the implementation
        assert len(dag.tasks) >= 10

    def test_required_tasks_present(self, dag):
        """Test that all required tasks are present."""
        required_tasks = [
            'validate_input_data',
            'quality_gate',
            'sessionize_user_events',
            'calculate_engagement_metrics',
            'aggregate_daily_metrics',
            'generate_ml_features',
            'validate_output',
            'check_anomalies',
            'send_pipeline_metrics',
        ]

        dag_task_ids = [task.task_id for task in dag.tasks]

        for task_id in required_tasks:
            assert task_id in dag_task_ids, f"Required task '{task_id}' not found in DAG"

    def test_task_dependencies(self, dag):
        """Test that task dependencies are set up correctly."""
        # Get task objects
        tasks_dict = {task.task_id: task for task in dag.tasks}

        # Test: validate_input should come before quality_gate
        validate_task = tasks_dict.get('validate_input_data')
        quality_gate_task = tasks_dict.get('quality_gate')

        assert validate_task is not None
        assert quality_gate_task is not None
        assert quality_gate_task in validate_task.downstream_list

        # Test: sessionize should come after quality_gate
        sessionize_task = tasks_dict.get('sessionize_user_events')
        assert sessionize_task is not None
        assert sessionize_task in quality_gate_task.downstream_list

        # Test: aggregate should come after sessionize and calc_metrics
        aggregate_task = tasks_dict.get('aggregate_daily_metrics')
        calc_metrics_task = tasks_dict.get('calculate_engagement_metrics')

        assert aggregate_task is not None
        assert calc_metrics_task is not None
        assert aggregate_task in calc_metrics_task.downstream_list

        # Test: generate_ml_features should come after aggregate
        features_task = tasks_dict.get('generate_ml_features')
        assert features_task is not None
        assert features_task in aggregate_task.downstream_list

    def test_dag_catchup_disabled(self, dag):
        """Test that catchup is disabled."""
        assert dag.catchup == False

    def test_dag_max_active_runs(self, dag):
        """Test that max_active_runs is set."""
        assert dag.max_active_runs == 3

    def test_branch_task_exists(self, dag):
        """Test that branching task exists for quality gate."""
        task_ids = [task.task_id for task in dag.tasks]
        assert 'quality_gate' in task_ids

        # Get the task
        quality_gate = next(task for task in dag.tasks if task.task_id == 'quality_gate')

        # Should be a BranchPythonOperator
        assert quality_gate.task_type == 'BranchPythonOperator'

    def test_validation_tasks_configured(self, dag):
        """Test that validation tasks have proper configuration."""
        validation_tasks = [
            'validate_input_data',
            'validate_output',
            'check_anomalies',
        ]

        for task_id in validation_tasks:
            task = next((t for t in dag.tasks if t.task_id == task_id), None)
            assert task is not None, f"Validation task '{task_id}' not found"

    def test_sql_operators_configured(self, dag):
        """Test that SQL operators have proper configuration."""
        sql_task_ids = [
            'sessionize_user_events',
            'aggregate_daily_metrics',
            'generate_ml_features',
        ]

        for task_id in sql_task_ids:
            task = next((t for t in dag.tasks if t.task_id == task_id), None)
            assert task is not None, f"SQL task '{task_id}' not found"
            # Should be BigQueryInsertJobOperator
            assert 'BigQuery' in task.task_type

    def test_dag_documentation(self, dag):
        """Test that DAG has documentation."""
        assert dag.doc_md is not None
        assert len(dag.doc_md) > 0
        assert 'Business Value' in dag.doc_md or 'business' in dag.doc_md.lower()

    def test_dag_description(self, dag):
        """Test that DAG has a description."""
        assert dag.description is not None
        assert len(dag.description) > 0

    def test_execution_timeout_configured(self, dag):
        """Test that execution timeout is configured."""
        assert dag.default_args.get('execution_timeout') is not None
        assert dag.default_args.get('execution_timeout') == timedelta(hours=2)

    def test_no_dummy_operators_at_end(self, dag):
        """Test that final tasks are not dummy operators."""
        # Get leaf tasks (tasks with no downstream)
        leaf_tasks = [task for task in dag.tasks if not task.downstream_list]

        for task in leaf_tasks:
            # Final task should do something meaningful, not just be a dummy operator
            # (except for join/skip tasks which are intentionally empty)
            if task.task_id not in ['join', 'skip_processing']:
                assert task.task_type not in ['EmptyOperator', 'DummyOperator']


class TestDAGLoading:
    """Test that all DAGs load without errors."""

    def test_no_import_errors(self):
        """Test that all DAGs import without errors."""
        dagbag = DagBag(dag_folder='airflow/dags', include_examples=False)

        assert len(dagbag.import_errors) == 0, \
            f"DAG import errors: {dagbag.import_errors}"

    def test_all_dags_have_owners(self):
        """Test that all DAGs have owners configured."""
        dagbag = DagBag(dag_folder='airflow/dags', include_examples=False)

        for dag_id, dag in dagbag.dags.items():
            assert dag.default_args.get('owner') is not None, \
                f"DAG '{dag_id}' has no owner"
            assert dag.default_args.get('owner') != 'airflow', \
                f"DAG '{dag_id}' has default 'airflow' owner - should be customized"

    def test_all_dags_have_tags(self):
        """Test that all DAGs have tags."""
        dagbag = DagBag(dag_folder='airflow/dags', include_examples=False)

        for dag_id, dag in dagbag.dags.items():
            assert len(dag.tags) > 0, \
                f"DAG '{dag_id}' has no tags"

    def test_all_dags_have_descriptions(self):
        """Test that all DAGs have descriptions."""
        dagbag = DagBag(dag_folder='airflow/dags', include_examples=False)

        for dag_id, dag in dagbag.dags.items():
            assert dag.description is not None, \
                f"DAG '{dag_id}' has no description"
            assert len(dag.description) > 0, \
                f"DAG '{dag_id}' has empty description"


# Run tests with: pytest tests/dags/test_user_engagement_analytics.py -v
