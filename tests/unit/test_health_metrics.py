"""Tests for GitCo health metrics module."""

from unittest.mock import MagicMock, patch

import pytest

from gitco.libs.health_metrics import (
    HealthSummary,
    RepositoryHealthCalculator,
    RepositoryHealthMetrics,
)


class TestRepositoryHealthMetrics:
    """Test RepositoryHealthMetrics dataclass."""

    def test_metrics_creation_minimal(self) -> None:
        """Test creating RepositoryHealthMetrics with minimal data."""
        metrics = RepositoryHealthMetrics(
            repository_name="test-repo",
            repository_path="/path/to/repo",
        )
        assert metrics.repository_name == "test-repo"
        assert metrics.repository_path == "/path/to/repo"
        assert metrics.total_commits == 0
        assert metrics.overall_health_score == 0.0

    def test_metrics_creation_full(self) -> None:
        """Test creating RepositoryHealthMetrics with all fields."""
        metrics = RepositoryHealthMetrics(
            repository_name="test-repo",
            repository_path="/path/to/repo",
            upstream_url="https://github.com/owner/repo",
            last_commit_days_ago=1,
            total_commits=100,
            stars_count=50,
            forks_count=20,
            overall_health_score=0.85,
            health_status="excellent",
        )
        assert metrics.stars_count == 50
        assert metrics.overall_health_score == 0.85
        assert metrics.health_status == "excellent"


class TestHealthSummary:
    """Test HealthSummary dataclass."""

    def test_summary_creation_default(self) -> None:
        """Test creating HealthSummary with defaults."""
        summary = HealthSummary()
        assert summary.total_repositories == 0
        assert summary.healthy_repositories == 0
        assert summary.trending_repositories == []

    def test_summary_creation_with_data(self) -> None:
        """Test creating HealthSummary with data."""
        summary = HealthSummary(
            total_repositories=10,
            healthy_repositories=8,
            needs_attention_repositories=2,
            trending_repositories=["repo1", "repo2"],
        )
        assert summary.total_repositories == 10
        assert summary.healthy_repositories == 8
        assert len(summary.trending_repositories) == 2


class TestRepositoryHealthCalculator:
    """Test RepositoryHealthCalculator class."""

    @patch("gitco.libs.health_metrics.GitHubClient")
    def test_initialization(self, mock_client: MagicMock, sample_config_object) -> None:
        """Test initializing RepositoryHealthCalculator."""
        calculator = RepositoryHealthCalculator(sample_config_object, mock_client)
        assert calculator.config == sample_config_object
        assert calculator.github_client == mock_client

    @patch("gitco.libs.health_metrics.GitRepository")
    @patch("gitco.libs.health_metrics.Path")
    def test_calculate_repository_health_minimal(
        self,
        mock_path: MagicMock,
        mock_git_repo: MagicMock,
        sample_config_object,
    ) -> None:
        """Test calculating repository health with minimal config."""
        mock_path_instance = MagicMock()
        mock_path_instance.exists.return_value = False
        mock_path.return_value = mock_path_instance
        
        mock_client = MagicMock()
        calculator = RepositoryHealthCalculator(sample_config_object, mock_client)
        
        repo_config = {
            "name": "test-repo",
            "local_path": "/nonexistent/path",
        }
        
        metrics = calculator.calculate_repository_health(repo_config)
        assert metrics.repository_name == "test-repo"
        assert isinstance(metrics, RepositoryHealthMetrics)

    @patch("gitco.libs.health_metrics.log_operation_success")
    @patch("gitco.libs.health_metrics.log_operation_start")
    def test_calculate_health_summary_empty(
        self,
        mock_start: MagicMock,
        mock_success: MagicMock,
        sample_config_object,
    ) -> None:
        """Test calculating health summary with empty repositories."""
        mock_client = MagicMock()
        calculator = RepositoryHealthCalculator(sample_config_object, mock_client)
        
        summary = calculator.calculate_health_summary([])
        assert summary.total_repositories == 0
        assert isinstance(summary, HealthSummary)

    @patch("gitco.libs.health_metrics.log_operation_success")
    @patch("gitco.libs.health_metrics.log_operation_start")
    def test_calculate_health_summary_with_repos(
        self,
        mock_start: MagicMock,
        mock_success: MagicMock,
        sample_config_object,
    ) -> None:
        """Test calculating health summary with repositories."""
        mock_client = MagicMock()
        calculator = RepositoryHealthCalculator(sample_config_object, mock_client)
        
        # Create mock repositories with health metrics
        mock_repo1 = MagicMock()
        mock_repo1.name = "repo1"
        mock_repo1.local_path = "/path/to/repo1"
        
        mock_repo2 = MagicMock()
        mock_repo2.name = "repo2"
        mock_repo2.local_path = "/path/to/repo2"
        
        # Mock calculate_repository_health to return metrics
        mock_metrics1 = RepositoryHealthMetrics(
            repository_name="repo1",
            repository_path="/path/to/repo1",
            overall_health_score=0.9,
            health_status="excellent",
        )
        mock_metrics2 = RepositoryHealthMetrics(
            repository_name="repo2",
            repository_path="/path/to/repo2",
            overall_health_score=0.7,
            health_status="good",
        )
        
        calculator.calculate_repository_health = MagicMock(
            side_effect=[mock_metrics1, mock_metrics2]
        )
        
        repo_configs = [
            {"name": "repo1", "local_path": "/path/to/repo1"},
            {"name": "repo2", "local_path": "/path/to/repo2"},
        ]
        
        summary = calculator.calculate_health_summary(repo_configs)
        assert summary.total_repositories == 2
        assert isinstance(summary, HealthSummary)



