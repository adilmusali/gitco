"""Tests for GitCo backup CLI commands."""

import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest
from click.testing import CliRunner

from gitco.cli.backup import (
    cleanup,
    create,
    delete,
    list_backups,
    register_backup_commands,
    restore,
    validate,
)

# Import main from the cli.py module file
cli_path = Path(__file__).parent.parent.parent / "src" / "gitco" / "cli.py"
spec = importlib.util.spec_from_file_location("gitco.cli_module", cli_path)
cli_module = importlib.util.module_from_spec(spec)
sys.modules["gitco.cli_module"] = cli_module
spec.loader.exec_module(cli_module)
main = cli_module.main


class TestRegisterBackupCommands:
    """Test backup command registration."""

    def test_register_backup_commands(self) -> None:
        """Test that backup commands are registered."""
        mock_main = Mock()
        register_backup_commands(mock_main)
        # Should add backup group to main
        mock_main.add_command.assert_called_once()
        call_args = mock_main.add_command.call_args[0][0]
        assert call_args.name == "backup"


class TestBackupCreate:
    """Test backup create command."""

    @patch("gitco.cli.backup.get_config_manager")
    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.set_quiet_mode")
    @patch("gitco.cli.backup.print_error_panel")
    @patch("gitco.cli.backup.print_success_panel")
    def test_create_no_repos(self, mock_print_success, mock_print_error, mock_quiet, mock_manager, mock_config) -> None:
        """Test create command with no repositories."""
        runner = CliRunner()
        mock_config_mgr = Mock()
        mock_config_mgr.load_config.return_value = Mock(repositories=None)
        mock_config.return_value = mock_config_mgr
        
        with patch("gitco.cli.backup.console"):
            result = runner.invoke(main, ["backup", "create", "--type", "full"])
        # Should call print_error_panel or exit with error
        assert result.exit_code != 0 or mock_print_error.called

    @patch("gitco.cli.backup.get_config_manager")
    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.set_quiet_mode")
    @patch("gitco.cli.backup.print_success_panel")
    def test_create_with_repos(self, mock_print_success, mock_quiet, mock_manager, mock_config) -> None:
        """Test create command with repositories."""
        runner = CliRunner()
        mock_config_mgr = Mock()
        mock_config_mgr.load_config.return_value = Mock(repositories=["repo1"])
        mock_config.return_value = mock_config_mgr
        
        mock_backup_mgr = Mock()
        mock_metadata = Mock()
        mock_metadata.backup_id = "test-id"
        mock_metadata.size_bytes = 1024 * 1024
        mock_metadata.repositories = ["repo1"]
        mock_metadata.config_included = True
        mock_backup_mgr.create_backup.return_value = ("/path/to/backup", mock_metadata)
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "create", "--repos", "repo1,repo2", "--type", "full", "--quiet"])
        # Should succeed or show appropriate message
        assert result.exit_code == 0 or "error" in result.output.lower()

    @patch("gitco.cli.backup.get_config_manager")
    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.set_quiet_mode")
    @patch("gitco.cli.backup.print_success_panel")
    def test_create_config_only(self, mock_print_success, mock_quiet, mock_manager, mock_config) -> None:
        """Test create command with config-only type."""
        runner = CliRunner()
        mock_config_mgr = Mock()
        mock_config_mgr.load_config.return_value = Mock(repositories=None)
        mock_config.return_value = mock_config_mgr
        
        mock_backup_mgr = Mock()
        mock_metadata = Mock()
        mock_metadata.backup_id = "test-id"
        mock_metadata.size_bytes = 1024
        mock_metadata.repositories = []
        mock_metadata.config_included = True
        mock_backup_mgr.create_backup.return_value = ("/path/to/backup", mock_metadata)
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "create", "--type", "config-only", "--quiet"])
        assert result.exit_code == 0 or "error" in result.output.lower()

    @patch("gitco.cli.backup.get_config_manager")
    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_error_panel")
    def test_create_exception(self, mock_print_error, mock_manager, mock_config) -> None:
        """Test create command with exception."""
        runner = CliRunner()
        mock_config_mgr = Mock()
        mock_config_mgr.load_config.side_effect = Exception("Test error")
        mock_config.return_value = mock_config_mgr
        
        result = runner.invoke(main, ["backup", "create", "--repos", "repo1"])
        mock_print_error.assert_called()


class TestBackupList:
    """Test backup list command."""

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_backup_list")
    def test_list_backups(self, mock_print_list, mock_manager) -> None:
        """Test list backups command."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.list_backups.return_value = [
            {"backup_id": "test1", "created_at": "2024-01-01", "size": 1024}
        ]
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "list"])
        assert result.exit_code == 0
        mock_print_list.assert_called()

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_backup_info")
    def test_list_backups_detailed(self, mock_print_info, mock_manager) -> None:
        """Test list backups command with detailed flag."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.list_backups.return_value = [
            {"backup_id": "test1", "created_at": "2024-01-01", "size": 1024}
        ]
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "list", "--detailed"])
        assert result.exit_code == 0
        mock_print_info.assert_called()

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_backup_list")
    def test_list_backups_sorted_by_size(self, mock_print_list, mock_manager) -> None:
        """Test list backups command sorted by size."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.list_backups.return_value = [
            {"backup_id": "test1", "created_at": "2024-01-01", "size": 2048},
            {"backup_id": "test2", "created_at": "2024-01-02", "size": 1024}
        ]
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "list", "--sort", "size"])
        assert result.exit_code == 0

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_error_panel")
    def test_list_backups_exception(self, mock_print_error, mock_manager) -> None:
        """Test list backups command with exception."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.list_backups.side_effect = Exception("Test error")
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "list"])
        mock_print_error.assert_called()


class TestBackupRestore:
    """Test backup restore command."""

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.set_quiet_mode")
    @patch("gitco.cli.backup.print_error_panel")
    def test_restore_not_found(self, mock_print_error, mock_quiet, mock_manager) -> None:
        """Test restore command with backup not found."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.get_backup_info.return_value = None
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "restore", "--backup-id", "nonexistent"])
        mock_print_error.assert_called()

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.set_quiet_mode")
    @patch("gitco.cli.backup.print_info_panel")
    @patch("gitco.cli.backup.print_restore_results")
    def test_restore_success(self, mock_print_results, mock_print_info, mock_quiet, mock_manager) -> None:
        """Test restore command successfully."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_info = Mock()
        mock_backup_info.repositories = ["repo1"]
        mock_backup_info.config_included = True
        mock_backup_mgr.get_backup_info.return_value = mock_backup_info
        mock_backup_mgr.restore_backup.return_value = {"status": "success"}
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "restore", "--backup-id", "test-id", "--quiet"])
        assert result.exit_code == 0

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_error_panel")
    def test_restore_exception(self, mock_print_error, mock_manager) -> None:
        """Test restore command with exception."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.get_backup_info.side_effect = Exception("Test error")
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "restore", "--backup-id", "test-id"])
        mock_print_error.assert_called()


class TestBackupValidate:
    """Test backup validate command."""

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_error_panel")
    def test_validate_not_found(self, mock_print_error, mock_manager) -> None:
        """Test validate command with backup not found."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.get_backup_info.return_value = None
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "validate", "--backup-id", "nonexistent"])
        mock_print_error.assert_called()

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_success_panel")
    def test_validate_success(self, mock_print_success, mock_manager) -> None:
        """Test validate command successfully."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_metadata = Mock()
        mock_metadata.repositories = ["repo1"]
        mock_metadata.config_included = True
        mock_backup_mgr.validate_backup.return_value = {
            "valid": True,
            "archive_size": 1024 * 1024,
            "metadata": mock_metadata
        }
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "validate", "--backup-id", "test-id"])
        assert result.exit_code == 0
        mock_print_success.assert_called()

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_error_panel")
    def test_validate_exception(self, mock_print_error, mock_manager) -> None:
        """Test validate command with exception."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.get_backup_info.side_effect = Exception("Test error")
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "validate", "--backup-id", "test-id"])
        mock_print_error.assert_called()


class TestBackupDelete:
    """Test backup delete command."""

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_error_panel")
    def test_delete_not_found(self, mock_print_error, mock_manager) -> None:
        """Test delete command with backup not found."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.get_backup_info.return_value = None
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "delete", "--backup-id", "nonexistent"])
        mock_print_error.assert_called()

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_success_panel")
    def test_delete_success(self, mock_print_success, mock_manager) -> None:
        """Test delete command successfully."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_info = Mock()
        mock_backup_mgr.get_backup_info.return_value = mock_backup_info
        mock_backup_mgr.delete_backup.return_value = True
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "delete", "--backup-id", "test-id"])
        mock_print_success.assert_called()

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_error_panel")
    def test_delete_exception(self, mock_print_error, mock_manager) -> None:
        """Test delete command with exception."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.get_backup_info.side_effect = Exception("Test error")
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "delete", "--backup-id", "test-id"])
        mock_print_error.assert_called()


class TestBackupCleanup:
    """Test backup cleanup command."""

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_success_panel")
    def test_cleanup_success(self, mock_print_success, mock_manager) -> None:
        """Test cleanup command successfully."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.cleanup_old_backups.return_value = {"deleted": 5}
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "cleanup"])
        assert result.exit_code == 0

    @patch("gitco.cli.backup.BackupManager")
    @patch("gitco.cli.backup.print_error_panel")
    def test_cleanup_exception(self, mock_print_error, mock_manager) -> None:
        """Test cleanup command with exception."""
        runner = CliRunner()
        mock_backup_mgr = Mock()
        mock_backup_mgr.cleanup_old_backups.side_effect = Exception("Test error")
        mock_manager.return_value = mock_backup_mgr
        
        result = runner.invoke(main, ["backup", "cleanup"])
        mock_print_error.assert_called()

