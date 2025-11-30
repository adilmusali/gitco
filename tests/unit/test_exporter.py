"""Tests for GitCo exporter module."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from gitco.libs.exporter import (
    export_contribution_data_to_csv,
    export_discovery_results,
    export_health_data,
    export_sync_results,
)


class TestExportSyncResults:
    """Test export_sync_results function."""

    def test_export_sync_results(self, tmp_path: Path) -> None:
        """Test exporting sync results to JSON."""
        sync_data = {
            "total_repositories": 2,
            "successful_syncs": 2,
            "failed_syncs": 0,
            "overall_status": "success",
        }
        export_path = str(tmp_path / "sync_results.json")
        
        with patch("gitco.libs.exporter.print_success_panel"):
            export_sync_results(sync_data, export_path)
        
        assert Path(export_path).exists()
        with open(export_path) as f:
            data = json.load(f)
            assert data["summary"]["overall_status"] == "success"
            assert data["sync_metadata"]["total_repositories"] == 2

    def test_export_sync_results_with_repo_name(self, tmp_path: Path) -> None:
        """Test exporting sync results with repository name."""
        sync_data = {
            "total_repositories": 1,
            "successful_syncs": 1,
            "failed_syncs": 0,
        }
        export_path = str(tmp_path / "sync_results.json")
        
        with patch("gitco.libs.exporter.print_success_panel"):
            export_sync_results(sync_data, export_path, repo_name="test-repo")
        
        assert Path(export_path).exists()
        with open(export_path) as f:
            data = json.load(f)
            assert data.get("single_repository", {}).get("name") == "test-repo"


class TestExportDiscoveryResults:
    """Test export_discovery_results function."""

    def test_export_discovery_results(self, tmp_path: Path) -> None:
        """Test exporting discovery results."""
        # Create mock recommendation objects
        mock_issue = MagicMock()
        mock_issue.number = 1
        mock_issue.title = "Test issue"
        mock_issue.state = "open"
        mock_issue.labels = ["bug"]
        mock_issue.html_url = "https://github.com/user/repo/issues/1"
        mock_issue.created_at = "2024-01-01T00:00:00Z"
        mock_issue.updated_at = "2024-01-01T00:00:00Z"
        
        mock_repo = MagicMock()
        mock_repo.name = "test-repo"
        mock_repo.fork = "https://github.com/user/test-repo"
        mock_repo.upstream = "https://github.com/owner/test-repo"
        mock_repo.language = "Python"
        
        mock_match = MagicMock()
        mock_match.skill = "python"
        mock_match.confidence = 0.9
        mock_match.match_type = "exact"
        mock_match.evidence = ["python code"]
        
        mock_recommendation = MagicMock()
        mock_recommendation.issue = mock_issue
        mock_recommendation.repository = mock_repo
        mock_recommendation.skill_matches = [mock_match]
        mock_recommendation.overall_score = 0.85
        mock_recommendation.difficulty_level = "intermediate"
        mock_recommendation.estimated_time = "medium"
        mock_recommendation.tags = ["python", "testing"]
        
        recommendations = [mock_recommendation]
        export_path = str(tmp_path / "discovery_results.json")
        
        with patch("gitco.libs.exporter.print_success_panel"):
            export_discovery_results(recommendations, export_path)
        
        assert Path(export_path).exists()
        with open(export_path) as f:
            data = json.load(f)
            assert len(data) == 1
            assert data[0]["issue"]["number"] == 1
            assert data[0]["overall_score"] == 0.85


class TestExportContributionDataToCSV:
    """Test export_contribution_data_to_csv function."""

    def test_export_contribution_data_to_csv(self, tmp_path: Path) -> None:
        """Test exporting contribution data to CSV."""
        # Create mock contribution objects
        mock_contribution = MagicMock()
        mock_contribution.repository = "user/repo"
        mock_contribution.issue_number = 1
        mock_contribution.issue_title = "Test issue"
        mock_contribution.issue_url = "https://github.com/user/repo/issues/1"
        mock_contribution.contribution_type = "pr"
        mock_contribution.status = "merged"
        mock_contribution.created_at = "2024-01-01T00:00:00Z"
        mock_contribution.updated_at = "2024-01-02T00:00:00Z"
        mock_contribution.skills_used = ["python"]
        mock_contribution.impact_score = 0.8
        mock_contribution.labels = ["feature"]
        mock_contribution.milestone = None
        mock_contribution.assignees = ["user1"]
        mock_contribution.comments_count = 5
        mock_contribution.reactions_count = 3
        
        contributions = [mock_contribution]
        export_path = str(tmp_path / "contributions.csv")
        
        with patch("gitco.libs.exporter.print_success_panel"):
            export_contribution_data_to_csv(contributions, export_path, include_stats=False)
        
        assert Path(export_path).exists()
        content = Path(export_path).read_text()
        assert "Repository" in content
        assert "Test issue" in content

    def test_export_contribution_data_with_stats(self, tmp_path: Path) -> None:
        """Test exporting contribution data with stats."""
        mock_contribution = MagicMock()
        mock_contribution.repository = "user/repo"
        mock_contribution.issue_number = 1
        mock_contribution.issue_title = "Test"
        mock_contribution.issue_url = "https://github.com/user/repo/issues/1"
        mock_contribution.contribution_type = "pr"
        mock_contribution.status = "merged"
        mock_contribution.created_at = "2024-01-01T00:00:00Z"
        mock_contribution.updated_at = "2024-01-02T00:00:00Z"
        mock_contribution.skills_used = []
        mock_contribution.impact_score = 0.5
        mock_contribution.labels = []
        mock_contribution.milestone = None
        mock_contribution.assignees = []
        mock_contribution.comments_count = 0
        mock_contribution.reactions_count = 0
        
        contributions = [mock_contribution]
        export_path = str(tmp_path / "contributions.csv")
        
        with patch("gitco.libs.exporter.print_success_panel"):
            export_contribution_data_to_csv(contributions, export_path, include_stats=True)
        
        assert Path(export_path).exists()
        stats_path = tmp_path / "contributions.stats.csv"
        assert stats_path.exists()


class TestExportHealthData:
    """Test export_health_data function."""

    def test_export_health_data(self, tmp_path: Path) -> None:
        """Test exporting health data."""
        # Create mock repository and metrics
        mock_repo = MagicMock()
        mock_repo.name = "test-repo"
        mock_repo.local_path = "/path/to/repo"
        
        mock_metrics = MagicMock()
        mock_metrics.health_score = 0.85
        mock_metrics.health_status = "healthy"
        mock_metrics.activity_metrics.commit_count = 100
        mock_metrics.activity_metrics.contributor_count = 5
        mock_metrics.activity_metrics.last_commit_days = 1
        mock_metrics.github_metrics.stars = 50
        mock_metrics.github_metrics.forks = 20
        mock_metrics.github_metrics.issues = 10
        mock_metrics.github_metrics.language = "Python"
        mock_metrics.sync_health.status = "synced"
        mock_metrics.sync_health.last_sync_days = 0
        mock_metrics.engagement_metrics.contributor_engagement = 0.8
        mock_metrics.engagement_metrics.issue_activity = 0.7
        mock_metrics.trending_metrics.growth_rate = 0.1
        mock_metrics.trending_metrics.activity_trend = "increasing"
        
        mock_summary = MagicMock()
        mock_summary.total_repositories = 1
        mock_summary.excellent_health = 1
        mock_summary.good_health = 0
        mock_summary.fair_health = 0
        mock_summary.poor_health = 0
        mock_summary.critical_health = 0
        mock_summary.average_health_score = 0.85
        mock_summary.trending_repositories = 1
        mock_summary.declining_repositories = 0
        
        mock_calculator = MagicMock()
        mock_calculator.calculate_repository_health.return_value = mock_metrics
        mock_calculator.calculate_health_summary.return_value = mock_summary
        
        repositories = [mock_repo]
        export_path = str(tmp_path / "health_data.json")
        
        with patch("gitco.libs.exporter.print_success_panel"):
            export_health_data(repositories, mock_calculator, export_path)
        
        assert Path(export_path).exists()
        with open(export_path) as f:
            data = json.load(f)
            assert data["summary"]["total_repositories"] == 1
            assert len(data["repositories"]) == 1

    def test_export_sync_results_error(self, tmp_path: Path) -> None:
        """Test exporting sync results with error."""
        sync_data = {}
        export_path = str(tmp_path / "invalid" / "sync_results.json")
        
        with patch("gitco.libs.exporter.print_error_panel"):
            with patch("gitco.libs.exporter.get_logger"):
                export_sync_results(sync_data, export_path)

    def test_export_discovery_results_error(self, tmp_path: Path) -> None:
        """Test exporting discovery results with error."""
        export_path = "/invalid/path/discovery_results.json"
        
        with patch("gitco.libs.exporter.print_error_panel"):
            with patch("gitco.libs.exporter.get_logger"):
                export_discovery_results([], export_path)

    def test_export_contribution_data_error(self, tmp_path: Path) -> None:
        """Test exporting contribution data with error."""
        export_path = "/invalid/path/contributions.csv"
        
        with patch("gitco.libs.exporter.print_error_panel"):
            with patch("gitco.libs.exporter.get_logger"):
                export_contribution_data_to_csv([], export_path)

    def test_export_health_data_error(self, tmp_path: Path) -> None:
        """Test exporting health data with error."""
        mock_repo = MagicMock()
        mock_calculator = MagicMock()
        mock_calculator.calculate_repository_health.side_effect = ValueError("Error")
        export_path = str(tmp_path / "health_data.json")
        
        with patch("gitco.libs.exporter.print_error_panel"):
            with patch("gitco.libs.exporter.get_logger"):
                export_health_data([mock_repo], mock_calculator, export_path)

    def test_export_contribution_data_empty_with_stats(self, tmp_path: Path) -> None:
        """Test exporting empty contribution data with stats."""
        export_path = str(tmp_path / "contributions.csv")
        
        with patch("gitco.libs.exporter.print_success_panel"):
            export_contribution_data_to_csv([], export_path, include_stats=True)
        
        assert Path(export_path).exists()
        # Stats file should not be created for empty list
        stats_path = tmp_path / "contributions.stats.csv"
        assert not stats_path.exists()

    def test_export_contribution_data_multiple_statuses(self, tmp_path: Path) -> None:
        """Test exporting contribution data with multiple statuses."""
        contributions = []
        for status in ["open", "closed", "merged"]:
            mock_contribution = MagicMock()
            mock_contribution.repository = "user/repo"
            mock_contribution.issue_number = 1
            mock_contribution.issue_title = f"Test {status}"
            mock_contribution.issue_url = "https://github.com/user/repo/issues/1"
            mock_contribution.contribution_type = "pr"
            mock_contribution.status = status
            mock_contribution.created_at = "2024-01-01T00:00:00Z"
            mock_contribution.updated_at = "2024-01-02T00:00:00Z"
            mock_contribution.skills_used = ["python"]
            mock_contribution.impact_score = 0.8
            mock_contribution.labels = []
            mock_contribution.milestone = None
            mock_contribution.assignees = []
            mock_contribution.comments_count = 0
            mock_contribution.reactions_count = 0
            contributions.append(mock_contribution)
        
        export_path = str(tmp_path / "contributions.csv")
        
        with patch("gitco.libs.exporter.print_success_panel"):
            export_contribution_data_to_csv(contributions, export_path, include_stats=True)
        
        assert Path(export_path).exists()
        stats_path = tmp_path / "contributions.stats.csv"
        assert stats_path.exists()
        content = stats_path.read_text()
        assert "Open Contributions" in content
        assert "Closed Contributions" in content
        assert "Merged Contributions" in content

