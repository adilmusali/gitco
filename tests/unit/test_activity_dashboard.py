"""Tests for GitCo activity dashboard module."""

from unittest.mock import MagicMock, patch

import pytest

from gitco.libs.activity_dashboard import (
    ActivityDashboard,
    ActivityMetrics,
    ActivitySummary,
    create_activity_dashboard,
)


class TestActivityMetrics:
    """Test ActivityMetrics dataclass."""

    def test_metrics_creation_minimal(self) -> None:
        """Test creating ActivityMetrics with minimal data."""
        metrics = ActivityMetrics(
            repository_name="test-repo",
            repository_path="/path/to/repo",
        )
        assert metrics.repository_name == "test-repo"
        assert metrics.repository_path == "/path/to/repo"
        assert metrics.total_commits == 0
        assert metrics.activity_score == 0.0

    def test_metrics_creation_full(self) -> None:
        """Test creating ActivityMetrics with all fields."""
        metrics = ActivityMetrics(
            repository_name="test-repo",
            repository_path="/path/to/repo",
            commits_last_7d=10,
            total_commits=100,
            active_contributors_7d=5,
            activity_score=0.85,
            engagement_score=0.75,
            overall_activity_health="excellent",
        )
        assert metrics.commits_last_7d == 10
        assert metrics.activity_score == 0.85
        assert metrics.overall_activity_health == "excellent"


class TestActivitySummary:
    """Test ActivitySummary dataclass."""

    def test_summary_creation_default(self) -> None:
        """Test creating ActivitySummary with defaults."""
        summary = ActivitySummary()
        assert summary.total_repositories == 0
        assert summary.active_repositories_7d == 0
        assert summary.trending_repositories == []

    def test_summary_creation_with_data(self) -> None:
        """Test creating ActivitySummary with data."""
        summary = ActivitySummary(
            total_repositories=10,
            active_repositories_7d=8,
            trending_repositories=["repo1", "repo2"],
            average_activity_score=0.75,
        )
        assert summary.total_repositories == 10
        assert len(summary.trending_repositories) == 2
        assert summary.average_activity_score == 0.75


class TestActivityDashboard:
    """Test ActivityDashboard class."""

    @patch("gitco.libs.activity_dashboard.GitHubClient")
    def test_initialization(self, mock_client: MagicMock, sample_config_object) -> None:
        """Test initializing ActivityDashboard."""
        dashboard = ActivityDashboard(sample_config_object, mock_client)
        assert dashboard.config == sample_config_object
        assert dashboard.github_client == mock_client

    def test_calculate_repository_activity_minimal(
        self,
        sample_config_object,
    ) -> None:
        """Test calculating repository activity with minimal config."""
        mock_client = MagicMock()
        dashboard = ActivityDashboard(sample_config_object, mock_client)
        
        repo_config = {
            "name": "test-repo",
            "local_path": "/nonexistent/path",
        }
        
        metrics = dashboard.calculate_repository_activity(repo_config)
        assert metrics.repository_name == "test-repo"
        assert isinstance(metrics, ActivityMetrics)

    def test_calculate_activity_summary_empty(
        self,
        sample_config_object,
    ) -> None:
        """Test calculating activity summary with empty repositories."""
        mock_client = MagicMock()
        dashboard = ActivityDashboard(sample_config_object, mock_client)
        
        summary = dashboard.calculate_activity_summary([])
        assert summary.total_repositories == 0
        assert isinstance(summary, ActivitySummary)

    def test_calculate_activity_summary_with_repos(
        self,
        sample_config_object,
    ) -> None:
        """Test calculating activity summary with repositories."""
        mock_client = MagicMock()
        dashboard = ActivityDashboard(sample_config_object, mock_client)
        
        repo_configs = [
            {"name": "repo1", "local_path": "/path/to/repo1"},
            {"name": "repo2", "local_path": "/path/to/repo2"},
        ]
        
        summary = dashboard.calculate_activity_summary(repo_configs)
        assert summary.total_repositories == 2
        assert isinstance(summary, ActivitySummary)


class TestCreateActivityDashboard:
    """Test create_activity_dashboard function."""

    def test_create_activity_dashboard(self, sample_config_object) -> None:
        """Test creating an activity dashboard."""
        mock_client = MagicMock()
        dashboard = create_activity_dashboard(sample_config_object, mock_client)
        assert isinstance(dashboard, ActivityDashboard)
        assert dashboard.config == sample_config_object
        assert dashboard.github_client == mock_client

