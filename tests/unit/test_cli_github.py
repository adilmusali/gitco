"""Tests for GitCo GitHub CLI commands."""

import importlib.util
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest
from click.testing import CliRunner

from gitco.cli.github import (
    connection_status,
    create_github_client_with_fallback,
    get_issues,
    get_issues_multi,
    get_repo,
    rate_limit_status,
    register_github_commands,
)

# Import main from the cli.py module file
cli_path = Path(__file__).parent.parent.parent / "src" / "gitco" / "cli.py"
spec = importlib.util.spec_from_file_location("gitco.cli_module", cli_path)
cli_module = importlib.util.module_from_spec(spec)
sys.modules["gitco.cli_module"] = cli_module
spec.loader.exec_module(cli_module)
main = cli_module.main


class TestRegisterGitHubCommands:
    """Test GitHub command registration."""

    def test_register_github_commands(self) -> None:
        """Test that GitHub commands are registered."""
        mock_main = Mock()
        register_github_commands(mock_main)
        # Should add github group to main
        mock_main.add_command.assert_called_once()
        call_args = mock_main.add_command.call_args[0][0]
        assert call_args.name == "github"


class TestCreateGitHubClientWithFallback:
    """Test create_github_client_with_fallback function."""

    @patch("gitco.cli.github.detect_github_auth")
    @patch("gitco.cli.github.test_github_auth")
    @patch("gitco.cli.github.create_github_client")
    @patch("gitco.cli.github.print_info_panel")
    def test_fallback_git_auth_success(
        self,
        mock_print_info,
        mock_create_client,
        mock_test_auth,
        mock_detect_auth,
    ) -> None:
        """Test fallback with successful Git authentication."""
        mock_config_manager = Mock()
        mock_config_manager.get_github_credentials.return_value = {
            "use_git_auth": True,
            "token": "fallback-token",
        }

        mock_auth_info = Mock()
        mock_auth_info.method = "ssh"
        mock_detect_auth.return_value = mock_auth_info
        mock_test_auth.return_value = True

        mock_client = Mock()
        mock_create_client.return_value = mock_client

        result = create_github_client_with_fallback(mock_config_manager, "/path/to/repo")

        assert result == mock_client
        mock_create_client.assert_called_once()
        mock_print_info.assert_called()

    @patch("gitco.cli.github.detect_github_auth")
    @patch("gitco.cli.github.create_github_client")
    @patch("gitco.cli.github.print_info_panel")
    @patch("gitco.cli.github.print_warning_panel")
    def test_fallback_configured_credentials(
        self,
        mock_print_warning,
        mock_print_info,
        mock_create_client,
        mock_detect_auth,
    ) -> None:
        """Test fallback to configured credentials."""
        mock_config_manager = Mock()
        mock_config_manager.get_github_credentials.return_value = {
            "use_git_auth": True,
            "token": "config-token",
        }

        mock_auth_info = Mock()
        mock_auth_info.method = "none"
        mock_detect_auth.return_value = mock_auth_info

        mock_client = Mock()
        mock_create_client.return_value = mock_client

        result = create_github_client_with_fallback(mock_config_manager)

        assert result == mock_client
        mock_create_client.assert_called_once()
        # Should use fallback authentication
        call_kwargs = mock_create_client.call_args[1]
        assert call_kwargs.get("use_git_auth") is False

    @patch("gitco.cli.github.detect_github_auth")
    @patch("gitco.cli.github.create_github_client")
    @patch("gitco.cli.github.print_warning_panel")
    def test_fallback_anonymous_access(
        self,
        mock_print_warning,
        mock_create_client,
        mock_detect_auth,
    ) -> None:
        """Test fallback to anonymous access."""
        mock_config_manager = Mock()
        mock_config_manager.get_github_credentials.return_value = {
            "use_git_auth": False,
        }

        mock_auth_info = Mock()
        mock_auth_info.method = "none"
        mock_detect_auth.return_value = mock_auth_info

        mock_client = Mock()
        mock_create_client.return_value = mock_client

        result = create_github_client_with_fallback(mock_config_manager)

        assert result == mock_client
        mock_create_client.assert_called_once()
        mock_print_warning.assert_called()


class TestGitHubConnectionStatus:
    """Test GitHub connection-status command."""

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.create_github_client_with_fallback")
    @patch("gitco.cli.github.print_success_panel")
    @patch("gitco.cli.github.print_info_panel")
    def test_connection_status_success(
        self,
        mock_print_info,
        mock_print_success,
        mock_create_client,
        mock_config_manager_class,
    ) -> None:
        """Test connection-status command successfully."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.return_value = Mock()
        mock_config_manager_class.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_github_client.test_connection.return_value = True
        mock_github_client.get_rate_limit_status.return_value = {
            "core": {"remaining": 5000, "limit": 5000},
            "search": {"remaining": 30, "limit": 30},
        }
        mock_create_client.return_value = mock_github_client

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["github", "connection-status"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_print_success.assert_called()
        mock_print_info.assert_called()

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.create_github_client_with_fallback")
    @patch("gitco.cli.github.print_error_panel")
    def test_connection_status_failed(
        self,
        mock_print_error,
        mock_create_client,
        mock_config_manager_class,
    ) -> None:
        """Test connection-status command when connection fails."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.return_value = Mock()
        mock_config_manager_class.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_github_client.test_connection.return_value = False
        mock_create_client.return_value = mock_github_client

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["github", "connection-status"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.create_github_client_with_fallback")
    @patch("gitco.cli.github.print_warning_panel")
    def test_connection_status_rate_limit_error(
        self,
        mock_print_warning,
        mock_create_client,
        mock_config_manager_class,
    ) -> None:
        """Test connection-status command when rate limit check fails."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.return_value = Mock()
        mock_config_manager_class.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_github_client.test_connection.return_value = True
        mock_github_client.get_rate_limit_status.side_effect = Exception("Rate limit error")
        mock_create_client.return_value = mock_github_client

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_success"
        ), patch("gitco.cli.github.print_success_panel"):
            result = runner.invoke(
                main,
                ["github", "connection-status"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_print_warning.assert_called()

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.print_error_panel")
    def test_connection_status_exception(
        self,
        mock_print_error,
        mock_config_manager_class,
    ) -> None:
        """Test connection-status command with exception."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.side_effect = Exception("Config error")
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["github", "connection-status"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestGitHubRateLimitStatus:
    """Test GitHub rate-limit-status command."""

    @patch("gitco.utils.rate_limiter.get_rate_limiter_status")
    @patch("gitco.cli.github.print_info_panel")
    def test_rate_limit_status_success(
        self,
        mock_print_info,
        mock_get_status,
    ) -> None:
        """Test rate-limit-status command successfully."""
        runner = CliRunner()
        mock_get_status.return_value = {
            "github": {
                "requests_last_minute": 10,
                "requests_last_hour": 100,
                "total_requests_tracked": 500,
                "time_since_last_request": 5,
            }
        }

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["github", "rate-limit-status"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_info.assert_called()

    @patch("gitco.utils.rate_limiter.get_rate_limiter_status")
    @patch("gitco.cli.github.print_warning_panel")
    def test_rate_limit_status_no_limiters(
        self,
        mock_print_warning,
        mock_get_status,
    ) -> None:
        """Test rate-limit-status command when no limiters found."""
        runner = CliRunner()
        mock_get_status.return_value = None

        with patch("gitco.cli.github.log_operation_start"):
            result = runner.invoke(
                main,
                ["github", "rate-limit-status"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_warning.assert_called()

    @patch("gitco.utils.rate_limiter.get_rate_limiter_status")
    @patch("gitco.cli.github.print_info_panel")
    def test_rate_limit_status_detailed(
        self,
        mock_print_info,
        mock_get_status,
    ) -> None:
        """Test rate-limit-status command with detailed flag."""
        runner = CliRunner()
        mock_get_status.return_value = {
            "github": {
                "requests_last_minute": 10,
                "requests_last_hour": 100,
                "total_requests_tracked": 500,
                "time_since_last_request": 5,
                "rate_limit_remaining": 4000,
                "rate_limit_limit": 5000,
                "rate_limit_reset": 1234567890,
            }
        }

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["github", "rate-limit-status", "--detailed"],
                obj={},
            )
        assert result.exit_code == 0
        # Should print more info panels with detailed flag
        assert mock_print_info.call_count >= 2

    @patch("gitco.utils.rate_limiter.get_rate_limiter_status")
    @patch("gitco.cli.github.print_error_panel")
    def test_rate_limit_status_exception(
        self,
        mock_print_error,
        mock_get_status,
    ) -> None:
        """Test rate-limit-status command with exception."""
        runner = CliRunner()
        mock_get_status.side_effect = Exception("Status error")

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["github", "rate-limit-status"],
                obj={},
            )
        assert result.exit_code == 0  # Doesn't exit on error
        mock_print_error.assert_called()


class TestGitHubGetRepo:
    """Test GitHub get-repo command."""

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.create_github_client_with_fallback")
    @patch("gitco.cli.github.print_success_panel")
    @patch("gitco.cli.github.print_info_panel")
    def test_get_repo_success(
        self,
        mock_print_info,
        mock_print_success,
        mock_create_client,
        mock_config_manager_class,
    ) -> None:
        """Test get-repo command successfully."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.return_value = Mock()
        mock_config_manager_class.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_repo = Mock()
        mock_repo.name = "test-repo"
        mock_repo.full_name = "owner/test-repo"
        mock_repo.description = "Test repository"
        mock_repo.language = "Python"
        mock_repo.stargazers_count = 100
        mock_repo.forks_count = 20
        mock_repo.open_issues_count = 5
        mock_repo.default_branch = "main"
        mock_repo.updated_at = "2024-01-01T00:00:00Z"
        mock_repo.html_url = "https://github.com/owner/test-repo"
        mock_repo.topics = ["python", "testing"]
        mock_github_client.get_repository.return_value = mock_repo
        mock_create_client.return_value = mock_github_client

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["github", "get-repo", "--repo", "owner/test-repo"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_print_success.assert_called()
        mock_print_info.assert_called()

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.create_github_client_with_fallback")
    @patch("gitco.cli.github.print_error_panel")
    def test_get_repo_not_found(
        self,
        mock_print_error,
        mock_create_client,
        mock_config_manager_class,
    ) -> None:
        """Test get-repo command when repository not found."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.return_value = Mock()
        mock_config_manager_class.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_github_client.get_repository.return_value = None
        mock_create_client.return_value = mock_github_client

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["github", "get-repo", "--repo", "owner/nonexistent"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.print_error_panel")
    def test_get_repo_exception(
        self,
        mock_print_error,
        mock_config_manager_class,
    ) -> None:
        """Test get-repo command with exception."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.side_effect = Exception("Config error")
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["github", "get-repo", "--repo", "owner/repo"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestGitHubGetIssues:
    """Test GitHub get-issues command."""

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.create_github_client_with_fallback")
    @patch("gitco.cli.github.print_success_panel")
    @patch("gitco.cli.github.print_info_panel")
    def test_get_issues_success(
        self,
        mock_print_info,
        mock_print_success,
        mock_create_client,
        mock_config_manager_class,
    ) -> None:
        """Test get-issues command successfully."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.return_value = Mock()
        mock_config_manager_class.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_issue = Mock()
        mock_issue.number = 1
        mock_issue.title = "Test Issue"
        mock_issue.state = "open"
        mock_issue.labels = ["bug", "enhancement"]
        mock_issue.assignees = ["user1"]
        mock_issue.created_at = "2024-01-01T00:00:00Z"
        mock_issue.html_url = "https://github.com/owner/repo/issues/1"
        mock_github_client.get_issues.return_value = [mock_issue]
        mock_create_client.return_value = mock_github_client

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["github", "get-issues", "--repo", "owner/repo"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_print_success.assert_called()
        assert mock_print_info.call_count >= 1

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.create_github_client_with_fallback")
    def test_get_issues_with_filters(
        self,
        mock_create_client,
        mock_config_manager_class,
    ) -> None:
        """Test get-issues command with filters."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.return_value = Mock()
        mock_config_manager_class.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_github_client.get_issues.return_value = []
        mock_create_client.return_value = mock_github_client

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_success"
        ), patch("gitco.cli.github.print_success_panel"), patch(
            "gitco.cli.github.print_info_panel"
        ):
            result = runner.invoke(
                main,
                [
                    "github",
                    "get-issues",
                    "--repo",
                    "owner/repo",
                    "--state",
                    "closed",
                    "--labels",
                    "bug,enhancement",
                    "--exclude-labels",
                    "wontfix",
                    "--assignee",
                    "user1",
                    "--limit",
                    "10",
                ],
                obj={"config": None},
            )
        assert result.exit_code == 0
        # Verify filters were passed correctly
        call_kwargs = mock_github_client.get_issues.call_args[1]
        assert call_kwargs["state"] == "closed"
        assert "bug" in call_kwargs["labels"]
        assert "wontfix" in call_kwargs["exclude_labels"]
        assert call_kwargs["assignee"] == "user1"
        assert call_kwargs["limit"] == 10

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.create_github_client_with_fallback")
    @patch("builtins.open", create=True)
    @patch("gitco.cli.github.print_success_panel")
    def test_get_issues_export(
        self,
        mock_print_success,
        mock_open,
        mock_create_client,
        mock_config_manager_class,
        tmp_path,
    ) -> None:
        """Test get-issues command with export."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.return_value = Mock()
        mock_config_manager_class.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_issue = Mock()
        mock_issue.number = 1
        mock_issue.title = "Test Issue"
        mock_issue.state = "open"
        mock_issue.labels = ["bug"]
        mock_issue.assignees = []
        mock_issue.created_at = "2024-01-01T00:00:00Z"
        mock_issue.html_url = "https://github.com/owner/repo/issues/1"
        mock_github_client.get_issues.return_value = [mock_issue]
        mock_create_client.return_value = mock_github_client

        export_file = tmp_path / "issues.json"
        mock_file = MagicMock()
        mock_open.return_value.__enter__ = lambda x: mock_file
        mock_open.return_value.__exit__ = lambda *args: None

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_success"
        ), patch("gitco.cli.github.print_success_panel") as mock_success, patch(
            "gitco.cli.github.print_info_panel"
        ):
            result = runner.invoke(
                main,
                ["github", "get-issues", "--repo", "owner/repo", "--export", str(export_file)],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_open.assert_called()
        mock_file.write.assert_called()
        # Should have success panels for both issues and export
        assert mock_success.call_count >= 2

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.print_error_panel")
    def test_get_issues_exception(
        self,
        mock_print_error,
        mock_config_manager_class,
    ) -> None:
        """Test get-issues command with exception."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.side_effect = Exception("Config error")
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["github", "get-issues", "--repo", "owner/repo"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestGitHubGetIssuesMulti:
    """Test GitHub get-issues-multi command."""

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.create_github_client_with_fallback")
    @patch("gitco.cli.github.print_success_panel")
    @patch("gitco.cli.github.print_info_panel")
    def test_get_issues_multi_success(
        self,
        mock_print_info,
        mock_print_success,
        mock_create_client,
        mock_config_manager_class,
    ) -> None:
        """Test get-issues-multi command successfully."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.return_value = Mock()
        mock_config_manager_class.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_issue = Mock()
        mock_issue.number = 1
        mock_issue.title = "Test Issue"
        mock_issue.state = "open"
        mock_issue.labels = ["bug"]
        mock_issue.assignees = []
        mock_issue.created_at = "2024-01-01T00:00:00Z"
        mock_issue.html_url = "https://github.com/owner/repo/issues/1"
        mock_github_client.get_issues_for_repositories.return_value = {
            "owner/repo1": [mock_issue],
            "owner/repo2": [],
        }
        mock_create_client.return_value = mock_github_client

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["github", "get-issues-multi", "--repos", "owner/repo1,owner/repo2"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_print_success.assert_called()
        assert mock_print_info.call_count >= 1

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.create_github_client_with_fallback")
    def test_get_issues_multi_with_filters(
        self,
        mock_create_client,
        mock_config_manager_class,
    ) -> None:
        """Test get-issues-multi command with filters."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.return_value = Mock()
        mock_config_manager_class.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_github_client.get_issues_for_repositories.return_value = {
            "owner/repo1": [],
        }
        mock_create_client.return_value = mock_github_client

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_success"
        ), patch("gitco.cli.github.print_success_panel"), patch(
            "gitco.cli.github.print_info_panel"
        ):
            result = runner.invoke(
                main,
                [
                    "github",
                    "get-issues-multi",
                    "--repos",
                    "owner/repo1",
                    "--state",
                    "closed",
                    "--labels",
                    "bug",
                    "--limit",
                    "5",
                ],
                obj={"config": None},
            )
        assert result.exit_code == 0
        # Verify filters were passed correctly
        call_kwargs = mock_github_client.get_issues_for_repositories.call_args[1]
        assert call_kwargs["state"] == "closed"
        assert "bug" in call_kwargs["labels"]
        assert call_kwargs["limit_per_repo"] == 5

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.create_github_client_with_fallback")
    @patch("builtins.open", create=True)
    @patch("gitco.cli.github.print_success_panel")
    def test_get_issues_multi_export(
        self,
        mock_print_success,
        mock_open,
        mock_create_client,
        mock_config_manager_class,
        tmp_path,
    ) -> None:
        """Test get-issues-multi command with export."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.return_value = Mock()
        mock_config_manager_class.return_value = mock_config_manager

        mock_github_client = Mock()
        mock_issue = Mock()
        mock_issue.number = 1
        mock_issue.title = "Test Issue"
        mock_issue.state = "open"
        mock_issue.labels = ["bug"]
        mock_issue.assignees = []
        mock_issue.created_at = "2024-01-01T00:00:00Z"
        mock_issue.html_url = "https://github.com/owner/repo/issues/1"
        mock_github_client.get_issues_for_repositories.return_value = {
            "owner/repo1": [mock_issue],
        }
        mock_create_client.return_value = mock_github_client

        export_file = tmp_path / "issues.json"
        mock_file = MagicMock()
        mock_open.return_value.__enter__ = lambda x: mock_file
        mock_open.return_value.__exit__ = lambda *args: None

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_success"
        ), patch("gitco.cli.github.print_success_panel") as mock_success, patch(
            "gitco.cli.github.print_info_panel"
        ):
            result = runner.invoke(
                main,
                [
                    "github",
                    "get-issues-multi",
                    "--repos",
                    "owner/repo1",
                    "--export",
                    str(export_file),
                ],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_open.assert_called()
        mock_file.write.assert_called()
        assert mock_success.call_count >= 2

    @patch("gitco.cli.github.ConfigManager")
    @patch("gitco.cli.github.print_error_panel")
    def test_get_issues_multi_exception(
        self,
        mock_print_error,
        mock_config_manager_class,
    ) -> None:
        """Test get-issues-multi command with exception."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.side_effect = Exception("Config error")
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.github.log_operation_start"), patch(
            "gitco.cli.github.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["github", "get-issues-multi", "--repos", "owner/repo1"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

