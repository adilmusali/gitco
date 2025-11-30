"""Tests for GitCo upstream CLI commands."""

import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest
from click.testing import CliRunner

from gitco.cli.upstream import (
    add,
    fetch,
    merge,
    register_upstream_commands,
    remove,
    update,
    validate,
)

# Import main from the cli.py module file
cli_path = Path(__file__).parent.parent.parent / "src" / "gitco" / "cli.py"
spec = importlib.util.spec_from_file_location("gitco.cli_module", cli_path)
cli_module = importlib.util.module_from_spec(spec)
sys.modules["gitco.cli_module"] = cli_module
spec.loader.exec_module(cli_module)
main = cli_module.main


class TestRegisterUpstreamCommands:
    """Test upstream command registration."""

    def test_register_upstream_commands(self) -> None:
        """Test that upstream commands are registered."""
        mock_main = Mock()
        register_upstream_commands(mock_main)
        # Should add upstream group to main
        mock_main.add_command.assert_called_once()
        call_args = mock_main.add_command.call_args[0][0]
        assert call_args.name == "upstream"


class TestUpstreamAdd:
    """Test upstream add command."""

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    def test_add_success(self, mock_print_success, mock_git_manager_class) -> None:
        """Test add command successfully."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.setup_upstream_remote.return_value = True
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["upstream", "add", "--repo", "test-repo", "--url", "https://github.com/owner/repo"],
                obj={},
            )
        assert result.exit_code == 0
        mock_git_manager.setup_upstream_remote.assert_called_once_with(
            "test-repo", "https://github.com/owner/repo"
        )
        mock_print_success.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    def test_add_with_custom_name(self, mock_print_success, mock_git_manager_class) -> None:
        """Test add command with custom remote name."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.setup_upstream_remote.return_value = True
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                [
                    "upstream",
                    "add",
                    "--repo",
                    "test-repo",
                    "--url",
                    "https://github.com/owner/repo",
                    "--name",
                    "custom",
                ],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_success.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_add_invalid_repo_path(self, mock_print_error, mock_git_manager_class) -> None:
        """Test add command with invalid repository path."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (
            False,
            ["Path does not exist", "Not a git repository"],
        )
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "add", "--repo", "invalid-repo", "--url", "https://github.com/owner/repo"],
                obj={},
            )
        assert result.exit_code == 1
        assert mock_print_error.call_count >= 2  # At least error panel and individual errors

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_add_setup_failed(self, mock_print_error, mock_git_manager_class) -> None:
        """Test add command when setup fails."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.setup_upstream_remote.return_value = False
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "add", "--repo", "test-repo", "--url", "https://github.com/owner/repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_add_exception(self, mock_print_error, mock_git_manager_class) -> None:
        """Test add command with exception."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.side_effect = Exception("Unexpected error")
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "add", "--repo", "test-repo", "--url", "https://github.com/owner/repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestUpstreamRemove:
    """Test upstream remove command."""

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    def test_remove_success(self, mock_print_success, mock_git_manager_class) -> None:
        """Test remove command successfully."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.remove_upstream_remote.return_value = True
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["upstream", "remove", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 0
        mock_git_manager.remove_upstream_remote.assert_called_once_with("test-repo")
        mock_print_success.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_remove_invalid_repo_path(self, mock_print_error, mock_git_manager_class) -> None:
        """Test remove command with invalid repository path."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (False, ["Invalid path"])
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "remove", "--repo", "invalid-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_remove_failed(self, mock_print_error, mock_git_manager_class) -> None:
        """Test remove command when removal fails."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.remove_upstream_remote.return_value = False
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "remove", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_remove_exception(self, mock_print_error, mock_git_manager_class) -> None:
        """Test remove command with exception."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.side_effect = Exception("Unexpected error")
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "remove", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestUpstreamUpdate:
    """Test upstream update command."""

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    def test_update_success(self, mock_print_success, mock_git_manager_class) -> None:
        """Test update command successfully."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.update_upstream_remote.return_value = True
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                [
                    "upstream",
                    "update",
                    "--repo",
                    "test-repo",
                    "--url",
                    "https://github.com/newowner/repo",
                ],
                obj={},
            )
        assert result.exit_code == 0
        mock_git_manager.update_upstream_remote.assert_called_once_with(
            "test-repo", "https://github.com/newowner/repo"
        )
        mock_print_success.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_update_invalid_repo_path(self, mock_print_error, mock_git_manager_class) -> None:
        """Test update command with invalid repository path."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (False, ["Invalid path"])
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                [
                    "upstream",
                    "update",
                    "--repo",
                    "invalid-repo",
                    "--url",
                    "https://github.com/owner/repo",
                ],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_update_failed(self, mock_print_error, mock_git_manager_class) -> None:
        """Test update command when update fails."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.update_upstream_remote.return_value = False
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                [
                    "upstream",
                    "update",
                    "--repo",
                    "test-repo",
                    "--url",
                    "https://github.com/owner/repo",
                ],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_update_exception(self, mock_print_error, mock_git_manager_class) -> None:
        """Test update command with exception."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.side_effect = Exception("Unexpected error")
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                [
                    "upstream",
                    "update",
                    "--repo",
                    "test-repo",
                    "--url",
                    "https://github.com/owner/repo",
                ],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestUpstreamValidate:
    """Test upstream validate command."""

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    @patch("gitco.cli.upstream.print_info_panel")
    def test_validate_success(self, mock_print_info, mock_print_success, mock_git_manager_class) -> None:
        """Test validate command with valid upstream."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.validate_upstream_remote.return_value = {
            "has_upstream": True,
            "is_valid": True,
            "url": "https://github.com/owner/repo",
            "accessible": True,
        }
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["upstream", "validate", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_success.assert_called()
        assert mock_print_info.call_count >= 1

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    @patch("gitco.cli.upstream.print_info_panel")
    def test_validate_accessible(self, mock_print_info, mock_print_success, mock_git_manager_class) -> None:
        """Test validate command with accessible upstream."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.validate_upstream_remote.return_value = {
            "has_upstream": True,
            "is_valid": True,
            "url": "https://github.com/owner/repo",
            "accessible": True,
        }
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["upstream", "validate", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 0
        # Should print multiple success panels for accessible upstream
        assert mock_print_success.call_count >= 2

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_validate_invalid_upstream(self, mock_print_error, mock_git_manager_class) -> None:
        """Test validate command with invalid upstream."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.validate_upstream_remote.return_value = {
            "has_upstream": True,
            "is_valid": False,
            "url": "https://github.com/owner/repo",
            "error": "Connection failed",
        }
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["upstream", "validate", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 0  # Validation doesn't exit on error, just reports it
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_validate_no_upstream(self, mock_print_error, mock_git_manager_class) -> None:
        """Test validate command when no upstream exists."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.validate_upstream_remote.return_value = {
            "has_upstream": False,
            "is_valid": False,
        }
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["upstream", "validate", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_validate_invalid_repo_path(self, mock_print_error, mock_git_manager_class) -> None:
        """Test validate command with invalid repository path."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (False, ["Invalid path"])
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "validate", "--repo", "invalid-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_validate_exception(self, mock_print_error, mock_git_manager_class) -> None:
        """Test validate command with exception."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.side_effect = Exception("Unexpected error")
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "validate", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestUpstreamFetch:
    """Test upstream fetch command."""

    @patch("gitco.cli.upstream.GitRepository")
    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    def test_fetch_success(self, mock_print_success, mock_git_manager_class, mock_git_repo_class) -> None:
        """Test fetch command successfully."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": True}
        mock_git_manager_class.return_value = mock_git_manager

        mock_git_repo = Mock()
        mock_git_repo.fetch_upstream.return_value = True
        mock_git_repo_class.return_value = mock_git_repo

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["upstream", "fetch", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 0
        mock_git_repo.fetch_upstream.assert_called_once()
        mock_print_success.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_fetch_invalid_repo_path(self, mock_print_error, mock_git_manager_class) -> None:
        """Test fetch command with invalid repository path."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (False, ["Invalid path"])
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "fetch", "--repo", "invalid-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_fetch_not_git_repo(self, mock_print_error, mock_git_manager_class) -> None:
        """Test fetch command when not a git repository."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": False}
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "fetch", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepository")
    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_fetch_failed(self, mock_print_error, mock_git_manager_class, mock_git_repo_class) -> None:
        """Test fetch command when fetch fails."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": True}
        mock_git_manager_class.return_value = mock_git_manager

        mock_git_repo = Mock()
        mock_git_repo.fetch_upstream.return_value = False
        mock_git_repo_class.return_value = mock_git_repo

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "fetch", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_fetch_exception(self, mock_print_error, mock_git_manager_class) -> None:
        """Test fetch command with exception."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.side_effect = Exception("Unexpected error")
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "fetch", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestUpstreamMerge:
    """Test upstream merge command."""

    @patch("gitco.cli.upstream.GitRepository")
    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    def test_merge_success(self, mock_print_success, mock_git_manager_class, mock_git_repo_class) -> None:
        """Test merge command successfully."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": True}
        mock_git_manager_class.return_value = mock_git_manager

        mock_git_repo = Mock()
        mock_git_repo.get_merge_status.return_value = {"in_merge": False}
        mock_git_repo.get_default_branch_name.return_value = "main"
        mock_git_repo.merge_upstream.return_value = {"success": True}
        mock_git_repo_class.return_value = mock_git_repo

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["upstream", "merge", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 0
        mock_git_repo.merge_upstream.assert_called_once()
        mock_print_success.assert_called()

    @patch("gitco.cli.upstream.GitRepository")
    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    def test_merge_with_branch(self, mock_print_success, mock_git_manager_class, mock_git_repo_class) -> None:
        """Test merge command with specific branch."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": True}
        mock_git_manager_class.return_value = mock_git_manager

        mock_git_repo = Mock()
        mock_git_repo.get_merge_status.return_value = {"in_merge": False}
        mock_git_repo.merge_upstream.return_value = {"success": True}
        mock_git_repo_class.return_value = mock_git_repo

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["upstream", "merge", "--repo", "test-repo", "--branch", "develop"],
                obj={},
            )
        assert result.exit_code == 0
        mock_git_repo.merge_upstream.assert_called_once_with("develop", strategy="ours")

    @patch("gitco.cli.upstream.GitRepository")
    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    def test_merge_with_strategy(self, mock_print_success, mock_git_manager_class, mock_git_repo_class) -> None:
        """Test merge command with specific strategy."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": True}
        mock_git_manager_class.return_value = mock_git_manager

        mock_git_repo = Mock()
        mock_git_repo.get_merge_status.return_value = {"in_merge": False}
        mock_git_repo.get_default_branch_name.return_value = "main"
        mock_git_repo.merge_upstream.return_value = {"success": True}
        mock_git_repo_class.return_value = mock_git_repo

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["upstream", "merge", "--repo", "test-repo", "--strategy", "theirs"],
                obj={},
            )
        assert result.exit_code == 0
        mock_git_repo.merge_upstream.assert_called_once_with("main", strategy="theirs")

    @patch("gitco.cli.upstream.GitRepository")
    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    @patch("gitco.cli.upstream.print_info_panel")
    def test_merge_with_conflicts(self, mock_print_info, mock_print_success, mock_git_manager_class, mock_git_repo_class) -> None:
        """Test merge command with conflicts."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": True}
        mock_git_manager_class.return_value = mock_git_manager

        mock_git_repo = Mock()
        mock_git_repo.get_merge_status.return_value = {"in_merge": False}
        mock_git_repo.get_default_branch_name.return_value = "main"
        mock_git_repo.merge_upstream.return_value = {
            "success": False,
            "conflicts": ["file1.py", "file2.py"],
        }
        mock_git_repo_class.return_value = mock_git_repo

        with patch("gitco.cli.upstream.log_operation_start"):
            result = runner.invoke(
                main,
                ["upstream", "merge", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 0  # Conflicts don't cause exit
        assert mock_print_info.call_count >= 2  # Conflict info and individual conflicts

    @patch("gitco.cli.upstream.GitRepository")
    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_success_panel")
    def test_merge_abort_success(self, mock_print_success, mock_git_manager_class, mock_git_repo_class) -> None:
        """Test merge abort command successfully."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": True}
        mock_git_manager_class.return_value = mock_git_manager

        mock_git_repo = Mock()
        mock_git_repo.get_merge_status.return_value = {"in_merge": True}
        mock_git_repo.abort_merge.return_value = True
        mock_git_repo_class.return_value = mock_git_repo

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_success"
        ):
            result = runner.invoke(
                main,
                ["upstream", "merge", "--repo", "test-repo", "--abort"],
                obj={},
            )
        assert result.exit_code == 0
        mock_git_repo.abort_merge.assert_called_once()
        mock_print_success.assert_called()

    @patch("gitco.cli.upstream.GitRepository")
    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_info_panel")
    def test_merge_abort_no_merge(self, mock_print_info, mock_git_manager_class, mock_git_repo_class) -> None:
        """Test merge abort when no active merge."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": True}
        mock_git_manager_class.return_value = mock_git_manager

        mock_git_repo = Mock()
        mock_git_repo.get_merge_status.return_value = {"in_merge": False}
        mock_git_repo_class.return_value = mock_git_repo

        with patch("gitco.cli.upstream.log_operation_start"):
            result = runner.invoke(
                main,
                ["upstream", "merge", "--repo", "test-repo", "--abort"],
                obj={},
            )
        assert result.exit_code == 0
        mock_print_info.assert_called()

    @patch("gitco.cli.upstream.GitRepository")
    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_merge_abort_failed(self, mock_print_error, mock_git_manager_class, mock_git_repo_class) -> None:
        """Test merge abort when abort fails."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": True}
        mock_git_manager_class.return_value = mock_git_manager

        mock_git_repo = Mock()
        mock_git_repo.get_merge_status.return_value = {"in_merge": True}
        mock_git_repo.abort_merge.return_value = False
        mock_git_repo_class.return_value = mock_git_repo

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "merge", "--repo", "test-repo", "--abort"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepository")
    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_merge_failed(self, mock_print_error, mock_git_manager_class, mock_git_repo_class) -> None:
        """Test merge command when merge fails."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": True}
        mock_git_manager_class.return_value = mock_git_manager

        mock_git_repo = Mock()
        mock_git_repo.get_merge_status.return_value = {"in_merge": False}
        mock_git_repo.get_default_branch_name.return_value = "main"
        mock_git_repo.merge_upstream.return_value = {
            "success": False,
            "error": "Merge failed",
        }
        mock_git_repo_class.return_value = mock_git_repo

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "merge", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_merge_invalid_repo_path(self, mock_print_error, mock_git_manager_class) -> None:
        """Test merge command with invalid repository path."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (False, ["Invalid path"])
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "merge", "--repo", "invalid-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_merge_not_git_repo(self, mock_print_error, mock_git_manager_class) -> None:
        """Test merge command when not a git repository."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.return_value = (True, [])
        mock_git_manager.get_repository_info.return_value = {"is_git_repository": False}
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "merge", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.upstream.GitRepositoryManager")
    @patch("gitco.cli.upstream.print_error_panel")
    def test_merge_exception(self, mock_print_error, mock_git_manager_class) -> None:
        """Test merge command with exception."""
        runner = CliRunner()
        mock_git_manager = Mock()
        mock_git_manager.validate_repository_path.side_effect = Exception("Unexpected error")
        mock_git_manager_class.return_value = mock_git_manager

        with patch("gitco.cli.upstream.log_operation_start"), patch(
            "gitco.cli.upstream.log_operation_failure"
        ):
            result = runner.invoke(
                main,
                ["upstream", "merge", "--repo", "test-repo"],
                obj={},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

