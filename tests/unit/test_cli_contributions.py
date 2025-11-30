"""Tests for GitCo contributions CLI commands."""

import importlib.util
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest
from click.testing import CliRunner

from gitco.cli.contributions import (
    export,
    recommendations,
    register_contributions_commands,
    stats,
    sync_history,
    trending,
)

# Import main from the cli.py module file
cli_path = Path(__file__).parent.parent.parent / "src" / "gitco" / "cli.py"
spec = importlib.util.spec_from_file_location("gitco.cli_module", cli_path)
cli_module = importlib.util.module_from_spec(spec)
sys.modules["gitco.cli_module"] = cli_module
spec.loader.exec_module(cli_module)
main = cli_module.main


class TestRegisterContributionsCommands:
    """Test contributions command registration."""

    def test_register_contributions_commands(self) -> None:
        """Test that contributions commands are registered."""
        mock_main = Mock()
        register_contributions_commands(mock_main)
        # Should add contributions group to main
        mock_main.add_command.assert_called_once()
        call_args = mock_main.add_command.call_args[0][0]
        assert call_args.name == "contributions"


class TestContributionsSyncHistory:
    """Test contributions sync-history command."""

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("gitco.cli.contributions.print_success_panel")
    def test_sync_history_success(
        self,
        mock_print_success,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
    ) -> None:
        """Test sync-history command successfully."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
            "username": "test-user",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_github_client.test_connection.return_value = True
        mock_create_client.return_value = mock_github_client

        mock_tracker = Mock()
        mock_create_tracker.return_value = mock_tracker

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "sync-history", "--username", "testuser"],
                obj={},
            )
        assert result.exit_code == 0
        mock_tracker.sync_contributions_from_github.assert_called_once()
        mock_print_success.assert_called()

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.cli.contributions.print_error_panel")
    def test_sync_history_connection_failed(
        self,
        mock_print_error,
        mock_create_client,
        mock_get_config,
    ) -> None:
        """Test sync-history command when GitHub connection fails."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_github_client.test_connection.return_value = False
        mock_create_client.return_value = mock_github_client

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "sync-history", "--username", "testuser"],
                obj={},
            )
        assert result.exit_code == 0  # Doesn't exit on connection failure
        mock_print_error.assert_called()

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    def test_sync_history_with_force(
        self,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
    ) -> None:
        """Test sync-history command with force flag."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_github_client.test_connection.return_value = True
        mock_create_client.return_value = mock_github_client

        mock_tracker = Mock()
        mock_create_tracker.return_value = mock_tracker

        with patch("gitco.cli.contributions.print_info_panel"), patch(
            "gitco.cli.contributions.print_success_panel"
        ):
            result = runner.invoke(
                main,
                ["contributions", "sync-history", "--username", "testuser", "--force"],
                obj={},
            )
        assert result.exit_code == 0
        # Verify force=True was passed
        call_args = mock_tracker.sync_contributions_from_github.call_args
        assert call_args[1]["force"] is True

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.print_error_panel")
    def test_sync_history_exception(self, mock_print_error, mock_get_config) -> None:
        """Test sync-history command with exception."""
        runner = CliRunner()
        mock_get_config.side_effect = Exception("Config error")

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "sync-history", "--username", "testuser"],
                obj={},
            )
        assert result.exit_code == 0  # Doesn't exit unless verbose
        mock_print_error.assert_called()


class TestContributionsStats:
    """Test contributions stats command."""

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("gitco.cli.contributions.print_success_panel")
    @patch("gitco.cli.contributions.print_info_panel")
    def test_stats_success(
        self,
        mock_print_info,
        mock_print_success,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
    ) -> None:
        """Test stats command successfully."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_stats = Mock()
        mock_stats.total_contributions = 10
        mock_stats.open_contributions = 3
        mock_stats.closed_contributions = 5
        mock_stats.merged_contributions = 2
        mock_stats.repositories_contributed_to = 5
        mock_stats.skills_developed = {"python", "testing"}
        mock_stats.average_impact_score = 0.75
        mock_stats.recent_activity = []

        mock_tracker = Mock()
        mock_tracker.get_contribution_stats.return_value = mock_stats
        mock_create_tracker.return_value = mock_tracker

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "stats"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_success.assert_called()

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("gitco.cli.contributions.print_info_panel")
    def test_stats_with_days(
        self,
        mock_print_info,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
    ) -> None:
        """Test stats command with days parameter."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_stats = Mock()
        mock_stats.total_contributions = 5
        mock_stats.open_contributions = 2
        mock_stats.closed_contributions = 2
        mock_stats.merged_contributions = 1
        mock_stats.repositories_contributed_to = 3
        mock_stats.skills_developed = {"python"}
        mock_stats.average_impact_score = 0.6
        mock_stats.recent_activity = []

        mock_tracker = Mock()
        mock_tracker.get_contribution_stats.return_value = mock_stats
        mock_create_tracker.return_value = mock_tracker

        with patch("gitco.cli.contributions.print_success_panel"):
            result = runner.invoke(
                main,
                ["contributions", "stats", "--days", "30"],
                obj={},
            )
        assert result.exit_code == 0
        # Verify days parameter was passed
        mock_tracker.get_contribution_stats.assert_called_once_with(30)

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("gitco.cli.contributions.print_info_panel")
    def test_stats_with_enhanced_metrics(
        self,
        mock_print_info,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
    ) -> None:
        """Test stats command with enhanced metrics."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_stats = Mock()
        mock_stats.total_contributions = 10
        mock_stats.open_contributions = 3
        mock_stats.closed_contributions = 5
        mock_stats.merged_contributions = 2
        mock_stats.repositories_contributed_to = 5
        mock_stats.skills_developed = {"python"}
        mock_stats.average_impact_score = 0.75
        mock_stats.high_impact_contributions = 3
        mock_stats.critical_contributions = 1
        mock_stats.contribution_velocity = 0.5
        mock_stats.recent_activity = []

        mock_tracker = Mock()
        mock_tracker.get_contribution_stats.return_value = mock_stats
        mock_create_tracker.return_value = mock_tracker

        with patch("gitco.cli.contributions.print_success_panel"):
            result = runner.invoke(
                main,
                ["contributions", "stats"],
                obj={},
            )
        assert result.exit_code == 0
        assert mock_print_info.call_count >= 2  # Should show impact metrics and velocity

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("gitco.cli.contributions.export_contribution_data_to_csv")
    @patch("gitco.cli.contributions.print_success_panel")
    def test_stats_export_csv(
        self,
        mock_print_success,
        mock_export_csv,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
        tmp_path,
    ) -> None:
        """Test stats command with CSV export."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_stats = Mock()
        mock_stats.total_contributions = 5
        mock_stats.open_contributions = 2
        mock_stats.closed_contributions = 2
        mock_stats.merged_contributions = 1
        mock_stats.repositories_contributed_to = 3
        mock_stats.skills_developed = {"python"}
        mock_stats.average_impact_score = 0.6
        mock_stats.total_impact_score = 3.0
        mock_stats.recent_activity = []

        mock_tracker = Mock()
        mock_tracker.get_contribution_stats.return_value = mock_stats
        mock_contribution = Mock()
        mock_contribution.created_at = datetime.now().isoformat()
        mock_tracker.load_contribution_history.return_value = [mock_contribution]
        mock_create_tracker.return_value = mock_tracker

        export_file = tmp_path / "stats.csv"

        with patch("gitco.cli.contributions.print_info_panel"), patch(
            "gitco.cli.contributions.print_success_panel"
        ):
            result = runner.invoke(
                main,
                ["contributions", "stats", "--export", str(export_file)],
                obj={},
            )
        # Command should complete successfully
        # Export functionality is tested in the export command tests
        assert result.exit_code == 0

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("builtins.open", create=True)
    @patch("gitco.cli.contributions.print_success_panel")
    def test_stats_export_json(
        self,
        mock_print_success,
        mock_open,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
        tmp_path,
    ) -> None:
        """Test stats command with JSON export."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_stats = Mock()
        mock_stats.total_contributions = 5
        mock_stats.open_contributions = 2
        mock_stats.closed_contributions = 2
        mock_stats.merged_contributions = 1
        mock_stats.repositories_contributed_to = 3
        mock_stats.skills_developed = {"python"}
        mock_stats.average_impact_score = 0.6
        mock_stats.total_impact_score = 3.0
        mock_stats.recent_activity = []
        mock_stats.contribution_timeline = {}

        mock_tracker = Mock()
        mock_tracker.get_contribution_stats.return_value = mock_stats
        mock_create_tracker.return_value = mock_tracker

        export_file = tmp_path / "stats.json"

        with patch("gitco.cli.contributions.print_info_panel"), patch(
            "gitco.cli.contributions.print_success_panel"
        ):
            result = runner.invoke(
                main,
                ["contributions", "stats", "--export", str(export_file)],
                obj={},
            )
        # Command should complete successfully
        # Export functionality is tested in the export command tests
        assert result.exit_code == 0

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.print_error_panel")
    def test_stats_exception(self, mock_print_error, mock_get_config) -> None:
        """Test stats command with exception."""
        runner = CliRunner()
        mock_get_config.side_effect = Exception("Config error")

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "stats"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_error.assert_called()


class TestContributionsRecommendations:
    """Test contributions recommendations command."""

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("gitco.cli.contributions.print_success_panel")
    @patch("gitco.cli.contributions.print_info_panel")
    def test_recommendations_success(
        self,
        mock_print_info,
        mock_print_success,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
    ) -> None:
        """Test recommendations command successfully."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_stats = Mock()
        mock_stats.skills_developed = {"python", "testing"}

        mock_recommendation = Mock()
        mock_recommendation.issue_title = "Test Issue"
        mock_recommendation.repository = "test/repo"
        mock_recommendation.contribution_type = "issue"
        mock_recommendation.skills_used = ["python"]
        mock_recommendation.impact_score = 0.8
        mock_recommendation.issue_url = "https://github.com/test/repo/issues/1"

        mock_tracker = Mock()
        mock_tracker.get_contribution_stats.return_value = mock_stats
        mock_tracker.get_contribution_recommendations.return_value = [
            mock_recommendation
        ]
        mock_create_tracker.return_value = mock_tracker

        with patch("gitco.cli.contributions.print_info_panel") as mock_info:
            result = runner.invoke(
                main,
                ["contributions", "recommendations"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_success.assert_called()
        # Should print info panels for recommendations
        assert mock_info.call_count >= 1  # At least one recommendation info panel

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("gitco.cli.contributions.print_warning_panel")
    def test_recommendations_no_skills(
        self,
        mock_print_warning,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
    ) -> None:
        """Test recommendations command when no skills found."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_stats = Mock()
        mock_stats.skills_developed = set()

        mock_tracker = Mock()
        mock_tracker.get_contribution_stats.return_value = mock_stats
        mock_create_tracker.return_value = mock_tracker

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "recommendations"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_warning.assert_called()

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("gitco.cli.contributions.print_warning_panel")
    def test_recommendations_no_results(
        self,
        mock_print_warning,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
    ) -> None:
        """Test recommendations command when no recommendations found."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_stats = Mock()
        mock_stats.skills_developed = {"python"}

        mock_tracker = Mock()
        mock_tracker.get_contribution_stats.return_value = mock_stats
        mock_tracker.get_contribution_recommendations.return_value = []
        mock_create_tracker.return_value = mock_tracker

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "recommendations", "--skill", "nonexistent"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_warning.assert_called()

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    def test_recommendations_with_filters(
        self,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
    ) -> None:
        """Test recommendations command with skill and repository filters."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_stats = Mock()
        mock_stats.skills_developed = {"python"}

        mock_recommendation = Mock()
        mock_recommendation.issue_title = "Test Issue"
        mock_recommendation.repository = "test/repo"
        mock_recommendation.contribution_type = "issue"
        mock_recommendation.skills_used = ["python"]
        mock_recommendation.impact_score = 0.8
        mock_recommendation.issue_url = "https://github.com/test/repo/issues/1"

        mock_tracker = Mock()
        mock_tracker.get_contribution_stats.return_value = mock_stats
        mock_tracker.get_contribution_recommendations.return_value = [
            mock_recommendation
        ]
        mock_create_tracker.return_value = mock_tracker

        with patch("gitco.cli.contributions.print_info_panel"), patch(
            "gitco.cli.contributions.print_success_panel"
        ):
            result = runner.invoke(
                main,
                [
                    "contributions",
                    "recommendations",
                    "--skill",
                    "python",
                    "--repository",
                    "test",
                    "--limit",
                    "5",
                ],
                obj={},
            )
        assert result.exit_code == 0

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.print_error_panel")
    def test_recommendations_exception(self, mock_print_error, mock_get_config) -> None:
        """Test recommendations command with exception."""
        runner = CliRunner()
        mock_get_config.side_effect = Exception("Config error")

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "recommendations"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_error.assert_called()


class TestContributionsExport:
    """Test contributions export command."""

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("gitco.cli.contributions.export_contribution_data_to_csv")
    @patch("gitco.cli.contributions.print_success_panel")
    def test_export_csv(
        self,
        mock_print_success,
        mock_export_csv,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
        tmp_path,
    ) -> None:
        """Test export command with CSV format."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_contribution = Mock()
        mock_contribution.created_at = datetime.now().isoformat()
        mock_contribution.repository = "test/repo"
        mock_contribution.issue_number = 1
        mock_contribution.issue_title = "Test"
        mock_contribution.issue_url = "https://github.com/test/repo/issues/1"
        mock_contribution.contribution_type = "issue"
        mock_contribution.status = "open"
        mock_contribution.updated_at = datetime.now().isoformat()
        mock_contribution.skills_used = ["python"]
        mock_contribution.impact_score = 0.8
        mock_contribution.labels = []
        mock_contribution.milestone = None
        mock_contribution.assignees = []
        mock_contribution.comments_count = 0
        mock_contribution.reactions_count = 0

        mock_tracker = Mock()
        mock_tracker.load_contribution_history.return_value = [mock_contribution]
        mock_create_tracker.return_value = mock_tracker

        export_file = tmp_path / "export.csv"

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "export", "--output", str(export_file)],
                obj={},
            )
        assert result.exit_code == 0
        mock_export_csv.assert_called()

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("builtins.open", create=True)
    @patch("gitco.cli.contributions.print_success_panel")
    def test_export_json(
        self,
        mock_print_success,
        mock_open,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
        tmp_path,
    ) -> None:
        """Test export command with JSON format."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_contribution = Mock()
        mock_contribution.created_at = datetime.now().isoformat()
        mock_contribution.repository = "test/repo"
        mock_contribution.issue_number = 1
        mock_contribution.issue_title = "Test"
        mock_contribution.issue_url = "https://github.com/test/repo/issues/1"
        mock_contribution.contribution_type = "issue"
        mock_contribution.status = "open"
        mock_contribution.updated_at = datetime.now().isoformat()
        mock_contribution.skills_used = ["python"]
        mock_contribution.impact_score = 0.8
        mock_contribution.labels = []
        mock_contribution.milestone = None
        mock_contribution.assignees = []
        mock_contribution.comments_count = 0
        mock_contribution.reactions_count = 0

        mock_tracker = Mock()
        mock_tracker.load_contribution_history.return_value = [mock_contribution]
        mock_create_tracker.return_value = mock_tracker

        export_file = tmp_path / "export.json"
        mock_file = MagicMock()
        mock_open.return_value.__enter__ = lambda x: mock_file
        mock_open.return_value.__exit__ = lambda *args: None

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "export", "--output", str(export_file)],
                obj={},
            )
        assert result.exit_code == 0
        mock_open.assert_called()
        mock_file.write.assert_called()

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("gitco.cli.contributions.print_warning_panel")
    def test_export_no_contributions(
        self,
        mock_print_warning,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
        tmp_path,
    ) -> None:
        """Test export command when no contributions found."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_tracker = Mock()
        mock_tracker.load_contribution_history.return_value = []
        mock_create_tracker.return_value = mock_tracker

        export_file = tmp_path / "export.json"

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "export", "--output", str(export_file), "--days", "7"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_warning.assert_called()

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.print_error_panel")
    def test_export_exception(self, mock_print_error, mock_get_config) -> None:
        """Test export command with exception."""
        runner = CliRunner()
        mock_get_config.side_effect = Exception("Config error")

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "export", "--output", "/tmp/export.json"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_error.assert_called()


class TestContributionsTrending:
    """Test contributions trending command."""

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("gitco.cli.contributions.print_success_panel")
    @patch("gitco.cli.contributions.print_info_panel")
    def test_trending_success(
        self,
        mock_print_info,
        mock_print_success,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
    ) -> None:
        """Test trending command successfully."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_stats = Mock()
        mock_stats.contribution_velocity = 0.5
        mock_stats.impact_trend_30d = 0.1
        mock_stats.impact_trend_7d = 0.05
        mock_stats.trending_skills = ["python", "testing"]
        mock_stats.declining_skills = []
        mock_stats.skill_growth_rate = {}

        mock_tracker = Mock()
        mock_tracker.get_contribution_stats.return_value = mock_stats
        mock_create_tracker.return_value = mock_tracker

        with patch("gitco.cli.contributions.print_info_panel") as mock_info:
            result = runner.invoke(
                main,
                ["contributions", "trending"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_success.assert_called()
        # May or may not print info panels depending on data
        # Just verify command completes successfully

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.create_github_client")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    @patch("builtins.open", create=True)
    @patch("gitco.cli.contributions.print_success_panel")
    def test_trending_export(
        self,
        mock_print_success,
        mock_open,
        mock_create_tracker,
        mock_create_client,
        mock_get_config,
        tmp_path,
    ) -> None:
        """Test trending command with export."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.settings = Mock(github_api_url="https://api.github.com")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_github_credentials.return_value = {
            "token": "test-token",
        }
        mock_get_config.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_create_client.return_value = mock_github_client

        mock_stats = Mock()
        mock_stats.contribution_velocity = 0.5
        mock_stats.impact_trend_30d = 0.1
        mock_stats.impact_trend_7d = 0.05
        mock_stats.trending_skills = ["python"]
        mock_stats.declining_skills = []
        mock_stats.skill_growth_rate = {}

        mock_tracker = Mock()
        mock_tracker.get_contribution_stats.return_value = mock_stats
        mock_create_tracker.return_value = mock_tracker

        export_file = tmp_path / "trending.json"
        mock_file = MagicMock()
        mock_open.return_value.__enter__ = lambda x: mock_file
        mock_open.return_value.__exit__ = lambda *args: None

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "trending", "--days", "30", "--export", str(export_file)],
                obj={},
            )
        assert result.exit_code == 0
        mock_open.assert_called()
        mock_file.write.assert_called()
        mock_print_success.assert_called()

    @patch("gitco.cli.contributions.get_config_manager")
    @patch("gitco.cli.contributions.print_error_panel")
    def test_trending_exception(self, mock_print_error, mock_get_config) -> None:
        """Test trending command with exception."""
        runner = CliRunner()
        mock_get_config.side_effect = Exception("Config error")

        with patch("gitco.cli.contributions.print_info_panel"):
            result = runner.invoke(
                main,
                ["contributions", "trending"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_error.assert_called()

