"""Tests for GitCo config CLI commands."""

import importlib.util
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest
import yaml
from click.testing import CliRunner

from gitco.cli.config import (
    edit,
    export,
    import_cmd,
    register_config_commands,
    show,
    validate,
)

# Import main from the cli.py module file
cli_path = Path(__file__).parent.parent.parent / "src" / "gitco" / "cli.py"
spec = importlib.util.spec_from_file_location("gitco.cli_module", cli_path)
cli_module = importlib.util.module_from_spec(spec)
sys.modules["gitco.cli_module"] = cli_module
spec.loader.exec_module(cli_module)
main = cli_module.main


class TestRegisterConfigCommands:
    """Test config command registration."""

    def test_register_config_commands(self) -> None:
        """Test that config commands are registered."""
        mock_main = Mock()
        register_config_commands(mock_main)
        # Should add config group to main
        mock_main.add_command.assert_called_once()
        call_args = mock_main.add_command.call_args[0][0]
        assert call_args.name == "config"


class TestConfigValidate:
    """Test config validate command."""

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_success_panel")
    def test_validate_success(self, mock_print_success, mock_config_manager_class) -> None:
        """Test validate command with valid config."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.repositories = []
        mock_config.settings = Mock(llm_provider="openai")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_validation_report.return_value = {
            "errors": [],
            "warnings": [],
        }
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_success"):
            result = runner.invoke(
                main,
                ["config", "validate"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_print_success.assert_called()

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_success_panel")
    def test_validate_detailed(self, mock_print_success, mock_config_manager_class) -> None:
        """Test validate command with detailed flag."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.repositories = [Mock()]
        mock_config.settings = Mock(llm_provider="openai")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_validation_report.return_value = {
            "errors": [],
            "warnings": [],
        }
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_success"):
            result = runner.invoke(
                main,
                ["config", "validate", "--detailed"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        assert mock_print_success.call_count >= 1

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_success_panel")
    def test_validate_strict(self, mock_print_success, mock_config_manager_class) -> None:
        """Test validate command with strict mode."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.repositories = []
        mock_config.settings = Mock(llm_provider="openai")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_validation_report.return_value = {
            "errors": [],
            "warnings": [],
        }
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_success"):
            result = runner.invoke(
                main,
                ["config", "validate", "--strict"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        # Verify strict mode was passed
        mock_config_manager.get_validation_report.assert_called_once_with(
            mock_config, strict=True
        )

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_warning_panel")
    def test_validate_with_warnings(self, mock_print_warning, mock_config_manager_class) -> None:
        """Test validate command with warnings."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.repositories = []
        mock_config.settings = Mock(llm_provider="openai")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_validation_report.return_value = {
            "errors": [],
            "warnings": ["Warning 1", "Warning 2"],
        }
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_success"):
            result = runner.invoke(
                main,
                ["config", "validate"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_print_warning.assert_called()

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_error_panel")
    def test_validate_with_errors(self, mock_print_error, mock_config_manager_class) -> None:
        """Test validate command with errors."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.repositories = []
        mock_config.settings = Mock(llm_provider="openai")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_validation_report.return_value = {
            "errors": ["Error 1", "Error 2"],
            "warnings": [],
        }
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "validate"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_error_panel")
    def test_validate_with_errors_detailed(self, mock_print_error, mock_config_manager_class) -> None:
        """Test validate command with errors in detailed mode."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.repositories = []
        mock_config.settings = Mock(llm_provider="openai")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_validation_report.return_value = {
            "errors": ["Error 1"],
            "warnings": ["Warning 1"],
        }
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "validate", "--detailed"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.config.ConfigManager")
    @patch("builtins.open", create=True)
    @patch("gitco.cli.config.print_success_panel")
    def test_validate_export_report(self, mock_print_success, mock_open, mock_config_manager_class, tmp_path) -> None:
        """Test validate command with export option."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.repositories = []
        mock_config.settings = Mock(llm_provider="openai")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_validation_report.return_value = {
            "errors": [],
            "warnings": [],
        }
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_config_manager_class.return_value = mock_config_manager

        export_file = tmp_path / "report.json"
        mock_file = MagicMock()
        mock_open.return_value.__enter__ = lambda x: mock_file
        mock_open.return_value.__exit__ = lambda *args: None

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_success"):
            result = runner.invoke(
                main,
                ["config", "validate", "--export", str(export_file)],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_open.assert_called()
        mock_file.write.assert_called()

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_error_panel")
    def test_validate_export_error(self, mock_print_error, mock_config_manager_class, tmp_path) -> None:
        """Test validate command with export error."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.repositories = []
        mock_config.settings = Mock(llm_provider="openai")
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.get_validation_report.return_value = {
            "errors": [],
            "warnings": [],
        }
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_config_manager_class.return_value = mock_config_manager

        export_file = tmp_path / "report.json"
        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("builtins.open", side_effect=IOError("Permission denied")):
            result = runner.invoke(
                main,
                ["config", "validate", "--export", str(export_file)],
                obj={"config": None},
            )
        assert result.exit_code == 0  # Export error doesn't fail validation
        mock_print_error.assert_called()

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_error_panel")
    def test_validate_file_not_found(self, mock_print_error, mock_config_manager_class) -> None:
        """Test validate command when config file not found."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.side_effect = FileNotFoundError("Config not found")
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "validate"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_error_panel")
    def test_validate_exception(self, mock_print_error, mock_config_manager_class) -> None:
        """Test validate command with exception."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.side_effect = Exception("Unexpected error")
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "validate"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestConfigShow:
    """Test config show command."""

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_success_panel")
    @patch("gitco.cli.config.print_info_panel")
    def test_show_success(self, mock_print_info, mock_print_success, mock_config_manager_class) -> None:
        """Test show command successfully."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config = Mock()
        mock_config.repositories = None
        mock_config.settings = Mock(
            llm_provider="openai",
            analysis_enabled=True,
            max_repos_per_batch=10,
        )
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_success"):
            result = runner.invoke(
                main,
                ["config", "show"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_print_success.assert_called()
        assert mock_print_info.call_count >= 3

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_info_panel")
    def test_show_with_repositories(self, mock_print_info, mock_config_manager_class) -> None:
        """Test show command with repositories."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_repo1 = Mock()
        mock_repo1.fork = "https://github.com/user/repo1"
        mock_repo1.upstream = "https://github.com/owner/repo1"
        mock_repo2 = Mock()
        # repo2 doesn't have fork/upstream attributes
        mock_config = Mock()
        mock_config.repositories = {"repo1": mock_repo1, "repo2": mock_repo2}
        mock_config.settings = Mock(
            llm_provider="openai",
            analysis_enabled=True,
            max_repos_per_batch=10,
        )
        mock_config_manager.load_config.return_value = mock_config
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_success"), patch(
            "gitco.cli.config.print_success_panel"
        ):
            result = runner.invoke(
                main,
                ["config", "show"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        # Should print repository details
        assert mock_print_info.call_count >= 4

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_error_panel")
    def test_show_file_not_found(self, mock_print_error, mock_config_manager_class) -> None:
        """Test show command when config file not found."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.side_effect = FileNotFoundError("Config not found")
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "show"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.config.ConfigManager")
    @patch("gitco.cli.config.print_error_panel")
    def test_show_exception(self, mock_print_error, mock_config_manager_class) -> None:
        """Test show command with exception."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.load_config.side_effect = Exception("Unexpected error")
        mock_config_manager_class.return_value = mock_config_manager

        with patch("gitco.cli.config.get_logger"), patch(
            "gitco.cli.config.log_operation_start"
        ), patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "show"],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestConfigEdit:
    """Test config edit command."""

    @patch("gitco.cli.config.get_config_manager")
    @patch("gitco.cli.config.subprocess.run")
    @patch("gitco.cli.config.print_success_panel")
    @patch.dict("os.environ", {"EDITOR": "vim"})
    def test_edit_success(self, mock_print_success, mock_subprocess, mock_get_config_manager) -> None:
        """Test edit command successfully."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_get_config_manager.return_value = mock_config_manager
        mock_subprocess.return_value = Mock(returncode=0)

        result = runner.invoke(
            main,
            ["config", "edit"],
            obj={"config": None},
        )
        assert result.exit_code == 0
        mock_subprocess.assert_called_once()
        mock_print_success.assert_called()

    @patch("gitco.cli.config.get_config_manager")
    @patch("gitco.cli.config.subprocess.run")
    @patch.dict("os.environ", {}, clear=True)
    def test_edit_default_editor(self, mock_subprocess, mock_get_config_manager) -> None:
        """Test edit command with default editor (nano)."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.config_path = "/path/to/config.yaml"
        mock_get_config_manager.return_value = mock_config_manager
        mock_subprocess.return_value = Mock(returncode=0)

        with patch("gitco.cli.config.print_success_panel"):
            result = runner.invoke(
                main,
                ["config", "edit"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        # Should use 'nano' as default editor
        call_args = mock_subprocess.call_args[0][0]
        assert call_args[0] == "nano"

    @patch("gitco.cli.config.get_config_manager")
    @patch("gitco.cli.config.print_error_panel")
    @patch("gitco.cli.config.log_operation_failure")
    def test_edit_exception(self, mock_log_failure, mock_print_error, mock_get_config_manager) -> None:
        """Test edit command with exception."""
        runner = CliRunner()
        mock_get_config_manager.side_effect = Exception("Config error")

        result = runner.invoke(
            main,
            ["config", "edit"],
            obj={"config": None},
        )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestConfigExport:
    """Test config export command."""

    @patch("gitco.cli.config.get_config_manager")
    @patch("builtins.open", create=True)
    @patch("gitco.cli.config.print_success_panel")
    def test_export_yaml(self, mock_print_success, mock_open, mock_get_config_manager, tmp_path) -> None:
        """Test export command with YAML format."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.get_config_dict.return_value = {"settings": {"llm_provider": "openai"}}
        mock_get_config_manager.return_value = mock_config_manager

        output_file = tmp_path / "export.yaml"
        mock_file = MagicMock()
        mock_open.return_value.__enter__ = lambda x: mock_file
        mock_open.return_value.__exit__ = lambda *args: None

        with patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "export", "--output", str(output_file), "--format", "yaml"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_open.assert_called()
        mock_file.write.assert_called()
        mock_print_success.assert_called()

    @patch("gitco.cli.config.get_config_manager")
    @patch("builtins.open", create=True)
    @patch("gitco.cli.config.print_success_panel")
    def test_export_json(self, mock_print_success, mock_open, mock_get_config_manager, tmp_path) -> None:
        """Test export command with JSON format."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.get_config_dict.return_value = {"settings": {"llm_provider": "openai"}}
        mock_get_config_manager.return_value = mock_config_manager

        output_file = tmp_path / "export.json"
        mock_file = MagicMock()
        mock_open.return_value.__enter__ = lambda x: mock_file
        mock_open.return_value.__exit__ = lambda *args: None

        with patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "export", "--output", str(output_file), "--format", "json"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_open.assert_called()
        # Verify json.dump was called
        assert mock_file.write.called or json.dump.called

    @patch("gitco.cli.config.get_config_manager")
    @patch("gitco.cli.config.print_error_panel")
    @patch("gitco.cli.config.log_operation_failure")
    def test_export_exception(self, mock_log_failure, mock_print_error, mock_get_config_manager) -> None:
        """Test export command with exception."""
        runner = CliRunner()
        mock_get_config_manager.side_effect = Exception("Export error")

        result = runner.invoke(
            main,
            ["config", "export", "--output", "/tmp/export.yaml"],
            obj={"config": None},
        )
        assert result.exit_code == 1
        mock_print_error.assert_called()


class TestConfigImport:
    """Test config import command."""

    @patch("gitco.cli.config.get_config_manager")
    @patch("gitco.cli.config.print_success_panel")
    def test_import_yaml(self, mock_print_success, mock_get_config_manager, tmp_path) -> None:
        """Test import command with YAML file."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_get_config_manager.return_value = mock_config_manager

        import_file = tmp_path / "import.yaml"
        import_file.write_text("settings:\n  llm_provider: openai\n")

        with patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "import", "--input", str(import_file)],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_config_manager.save_config_dict.assert_called_once()
        mock_print_success.assert_called()

    @patch("gitco.cli.config.get_config_manager")
    @patch("gitco.cli.config.print_success_panel")
    def test_import_json(self, mock_print_success, mock_get_config_manager, tmp_path) -> None:
        """Test import command with JSON file."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_get_config_manager.return_value = mock_config_manager

        import_file = tmp_path / "import.json"
        import_file.write_text('{"settings": {"llm_provider": "openai"}}')

        with patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "import", "--input", str(import_file)],
                obj={"config": None},
            )
        assert result.exit_code == 0
        mock_config_manager.save_config_dict.assert_called_once()
        mock_print_success.assert_called()

    @patch("gitco.cli.config.get_config_manager")
    @patch("gitco.cli.config.print_success_panel")
    def test_import_with_merge(self, mock_print_success, mock_get_config_manager, tmp_path) -> None:
        """Test import command with merge option."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.get_config_dict.return_value = {"existing": "config"}
        mock_get_config_manager.return_value = mock_config_manager

        import_file = tmp_path / "import.yaml"
        import_file.write_text("new: value\n")

        with patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "import", "--input", str(import_file), "--merge"],
                obj={"config": None},
            )
        assert result.exit_code == 0
        # Should merge configs
        mock_config_manager.get_config_dict.assert_called_once()
        mock_config_manager.save_config_dict.assert_called_once()
        mock_print_success.assert_called()

    @patch("gitco.cli.config.get_config_manager")
    @patch("gitco.cli.config.print_error_panel")
    @patch("gitco.cli.config.log_operation_failure")
    def test_import_file_not_found(self, mock_log_failure, mock_print_error, mock_get_config_manager) -> None:
        """Test import command when file not found."""
        runner = CliRunner()
        mock_get_config_manager.return_value = Mock()

        result = runner.invoke(
            main,
            ["config", "import", "--input", "/nonexistent/file.yaml"],
            obj={"config": None},
        )
        assert result.exit_code == 1
        mock_print_error.assert_called()

    @patch("gitco.cli.config.get_config_manager")
    @patch("gitco.cli.config.print_error_panel")
    @patch("gitco.cli.config.log_operation_failure")
    def test_import_exception(self, mock_log_failure, mock_print_error, mock_get_config_manager, tmp_path) -> None:
        """Test import command with exception."""
        runner = CliRunner()
        mock_config_manager = Mock()
        mock_config_manager.save_config_dict.side_effect = Exception("Save error")
        mock_get_config_manager.return_value = mock_config_manager

        import_file = tmp_path / "import.yaml"
        import_file.write_text("settings:\n  llm_provider: openai\n")

        with patch("gitco.cli.config.log_operation_failure"):
            result = runner.invoke(
                main,
                ["config", "import", "--input", str(import_file)],
                obj={"config": None},
            )
        assert result.exit_code == 1
        mock_print_error.assert_called()

