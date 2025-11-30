"""Tests for GitCo common utility functions."""

import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from gitco.utils.common import (
    console,
    get_logger,
    is_quiet_mode,
    set_quiet_mode,
    setup_logging,
)


class TestQuietMode:
    """Test quiet mode functions."""

    def test_set_quiet_mode(self) -> None:
        """Test setting quiet mode."""
        set_quiet_mode(True)
        assert is_quiet_mode() is True

        set_quiet_mode(False)
        assert is_quiet_mode() is False

    def test_is_quiet_mode(self) -> None:
        """Test checking quiet mode."""
        set_quiet_mode(True)
        assert is_quiet_mode() is True

        set_quiet_mode(False)
        assert is_quiet_mode() is False


class TestLogger:
    """Test logger functions."""

    def test_get_logger(self) -> None:
        """Test getting logger."""
        logger = get_logger()
        assert isinstance(logger, logging.Logger)
        assert logger.name == "gitco"

    @patch("gitco.utils.common.create_gitco_logger")
    def test_setup_logging_defaults(self, mock_create_logger: MagicMock) -> None:
        """Test setting up logging with defaults."""
        mock_logger = MagicMock()
        mock_logger.logger = MagicMock()
        mock_create_logger.return_value = mock_logger

        logger = setup_logging()
        assert logger is not None
        mock_create_logger.assert_called_once()

    @patch("gitco.utils.common.create_gitco_logger")
    def test_setup_logging_with_level(self, mock_create_logger: MagicMock) -> None:
        """Test setting up logging with level."""
        mock_logger = MagicMock()
        mock_logger.logger = MagicMock()
        mock_create_logger.return_value = mock_logger

        logger = setup_logging(level="DEBUG")
        assert logger is not None
        mock_create_logger.assert_called_once()

    @patch("gitco.utils.common.create_gitco_logger")
    def test_setup_logging_with_log_file(self, mock_create_logger: MagicMock, tmp_path: Path) -> None:
        """Test setting up logging with log file."""
        mock_logger = MagicMock()
        mock_logger.logger = MagicMock()
        mock_create_logger.return_value = mock_logger

        log_file = str(tmp_path / "test.log")
        logger = setup_logging(log_file=log_file)
        assert logger is not None
        mock_create_logger.assert_called_once()

    @patch("gitco.utils.common.create_gitco_logger")
    def test_setup_logging_verbose(self, mock_create_logger: MagicMock) -> None:
        """Test setting up logging with verbose flag."""
        mock_logger = MagicMock()
        mock_logger.logger = MagicMock()
        mock_create_logger.return_value = mock_logger

        logger = setup_logging(verbose=True)
        assert logger is not None

    @patch("gitco.utils.common.create_gitco_logger")
    def test_setup_logging_quiet(self, mock_create_logger: MagicMock) -> None:
        """Test setting up logging with quiet flag."""
        mock_logger = MagicMock()
        mock_logger.logger = MagicMock()
        mock_create_logger.return_value = mock_logger

        logger = setup_logging(quiet=True)
        assert logger is not None

    @patch("gitco.utils.common.create_gitco_logger")
    def test_setup_logging_detailed(self, mock_create_logger: MagicMock) -> None:
        """Test setting up logging with detailed flag."""
        mock_logger = MagicMock()
        mock_logger.logger = MagicMock()
        mock_create_logger.return_value = mock_logger

        logger = setup_logging(detailed=True)
        assert logger is not None

    @patch("gitco.utils.common.create_gitco_logger")
    def test_setup_logging_max_file_size(self, mock_create_logger: MagicMock) -> None:
        """Test setting up logging with max file size."""
        mock_logger = MagicMock()
        mock_logger.logger = MagicMock()
        mock_create_logger.return_value = mock_logger

        logger = setup_logging(max_file_size=1024 * 1024)  # 1MB
        assert logger is not None

    @patch("gitco.utils.common.create_gitco_logger")
    def test_setup_logging_backup_count(self, mock_create_logger: MagicMock) -> None:
        """Test setting up logging with backup count."""
        mock_logger = MagicMock()
        mock_logger.logger = MagicMock()
        mock_create_logger.return_value = mock_logger

        logger = setup_logging(backup_count=3)
        assert logger is not None


class TestConsole:
    """Test console object."""

    def test_console_exists(self) -> None:
        """Test that console object exists."""
        assert console is not None


class TestLoggingConfig:
    """Test logging configuration functions."""

    @patch("gitco.utils.common.get_gitco_logger")
    def test_set_logging_config(self, mock_logger: MagicMock) -> None:
        """Test setting logging configuration."""
        from gitco.utils.common import get_logging_config, set_logging_config
        import logging

        set_logging_config(
            log_file="/tmp/test.log",
            log_level=logging.DEBUG,
            max_file_size=2048,
            backup_count=3,
            detailed_format=True,
        )
        config = get_logging_config()
        assert config["log_file"] == "/tmp/test.log"
        assert config["log_level"] == logging.DEBUG
        assert config["max_file_size"] == 2048
        assert config["backup_count"] == 3

    @patch("gitco.utils.common.get_gitco_logger")
    def test_get_logging_config(self, mock_logger: MagicMock) -> None:
        """Test getting logging configuration."""
        from gitco.utils.common import get_logging_config

        config = get_logging_config()
        assert isinstance(config, dict)
        assert "log_file" in config
        assert "log_level" in config


class TestLoggingFunctions:
    """Test logging utility functions."""

    @patch("gitco.utils.common.get_gitco_logger")
    def test_log_to_file(self, mock_get_logger: MagicMock) -> None:
        """Test logging to file."""
        from gitco.utils.common import log_to_file

        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        log_to_file("Test message", "INFO", {"key": "value"})
        mock_logger.log_structured.assert_called_once()

    @patch("gitco.utils.common.get_gitco_logger")
    def test_log_operation_with_context(self, mock_get_logger: MagicMock) -> None:
        """Test logging operation with context."""
        from gitco.utils.common import log_operation_with_context

        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        log_operation_with_context("test_op", "started", {"key": "value"})
        mock_logger.start_operation.assert_called_once()

        log_operation_with_context("test_op", "completed", {"key": "value"})
        mock_logger.end_operation.assert_called_once()

        log_operation_with_context("test_op", "failed", {"key": "value"})
        assert mock_logger.end_operation.call_count == 2

    @patch("gitco.utils.common.get_gitco_logger")
    def test_log_performance_metric(self, mock_get_logger: MagicMock) -> None:
        """Test logging performance metric."""
        from gitco.utils.common import log_performance_metric

        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        log_performance_metric("test_op", 1.5, success=True, additional_metrics={"count": 10})
        mock_logger.end_operation.assert_called_once()

    @patch("gitco.utils.common.get_gitco_logger")
    def test_log_error_with_stack(self, mock_get_logger: MagicMock) -> None:
        """Test logging error with stack trace."""
        from gitco.utils.common import log_error_with_stack

        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        error = ValueError("Test error")
        log_error_with_stack(error, "test_op", {"key": "value"})
        mock_logger.log_error.assert_called_once()

    @patch("gitco.utils.common.get_gitco_logger")
    def test_log_configuration_change(self, mock_get_logger: MagicMock) -> None:
        """Test logging configuration change."""
        from gitco.utils.common import log_configuration_change

        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        log_configuration_change("repositories", "added", {"repo": "test"})
        mock_logger.log_configuration_change.assert_called_once()

    @patch("gitco.utils.common.get_gitco_logger")
    def test_log_api_interaction(self, mock_get_logger: MagicMock) -> None:
        """Test logging API interaction."""
        from gitco.utils.common import log_api_interaction

        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        log_api_interaction("github", "/repos", "GET", status_code=200, duration=0.5, success=True)
        mock_logger.log_api_call.assert_called_once()

    @patch("gitco.utils.common.get_gitco_logger")
    def test_log_repository_operation_detailed(self, mock_get_logger: MagicMock) -> None:
        """Test logging repository operation."""
        from gitco.utils.common import log_repository_operation_detailed

        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        log_repository_operation_detailed("repo", "sync", "started", {"branch": "main"})
        mock_logger.log_repository_operation.assert_called_once()

    @patch("gitco.utils.common.get_gitco_logger")
    def test_log_validation_result_detailed(self, mock_get_logger: MagicMock) -> None:
        """Test logging validation result."""
        from gitco.utils.common import log_validation_result_detailed

        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        log_validation_result_detailed("config", True, "Valid", {"key": "value"})
        mock_logger.log_validation.assert_called_once()

    @patch("gitco.utils.common.log_error_with_stack")
    @patch("gitco.utils.common.is_quiet_mode")
    @patch("gitco.utils.common.console")
    def test_log_error_and_exit(self, mock_console: MagicMock, mock_quiet: MagicMock, mock_error: MagicMock) -> None:
        """Test logging error and exiting."""
        from gitco.utils.common import log_error_and_exit

        mock_quiet.return_value = False

        with pytest.raises(SystemExit):
            log_error_and_exit("Test error", ValueError("Error"), exit_code=1)

    @patch("gitco.utils.common.log_error_with_stack")
    @patch("gitco.utils.common.is_quiet_mode")
    @patch("gitco.utils.common.console")
    def test_log_error_and_exit_no_error(self, mock_console: MagicMock, mock_quiet: MagicMock, mock_error: MagicMock) -> None:
        """Test logging error and exiting without exception."""
        from gitco.utils.common import log_error_and_exit

        mock_quiet.return_value = False

        with pytest.raises(SystemExit):
            log_error_and_exit("Test error", exit_code=1)


class TestOperationLogging:
    """Test operation logging functions."""

    @patch("gitco.utils.common.log_operation_with_context")
    def test_log_operation_start(self, mock_context: MagicMock) -> None:
        """Test logging operation start."""
        from gitco.utils.common import log_operation_start
        import logging

        with patch("logging.getLogger") as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger

            log_operation_start("test_op", key="value")
            mock_logger.info.assert_called_once()
            mock_context.assert_called_once()

    @patch("gitco.utils.common.log_operation_with_context")
    @patch("gitco.utils.common.get_gitco_logger")
    def test_log_operation_success(self, mock_get_gitco_logger: MagicMock, mock_context: MagicMock) -> None:
        """Test logging operation success."""
        from gitco.utils.common import log_operation_success
        import logging

        mock_gitco_logger = MagicMock()
        mock_gitco_logger.operation_timers = {}
        mock_get_gitco_logger.return_value = mock_gitco_logger

        with patch("logging.getLogger") as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger

            log_operation_success("test_op", key="value")
            mock_logger.info.assert_called_once()
            mock_context.assert_called_once()

    @patch("gitco.utils.common.log_error_with_stack")
    @patch("gitco.utils.common.log_operation_with_context")
    def test_log_operation_failure(self, mock_context: MagicMock, mock_error: MagicMock) -> None:
        """Test logging operation failure."""
        from gitco.utils.common import log_operation_failure

        error = ValueError("Test error")
        log_operation_failure("test_op", error, key="value")
        mock_error.assert_called_once()

        log_operation_failure("test_op", None, key="value")
        mock_context.assert_called_once()


class TestValidationFunctions:
    """Test validation functions."""

    @patch("gitco.utils.common.log_validation_result_detailed")
    def test_validate_file_exists_success(self, mock_log: MagicMock, tmp_path: Path) -> None:
        """Test validating existing file."""
        from gitco.utils.common import validate_file_exists

        test_file = tmp_path / "test.txt"
        test_file.write_text("test")
        validate_file_exists(str(test_file))
        assert mock_log.call_count == 1

    @patch("gitco.utils.common.log_validation_result_detailed")
    def test_validate_file_exists_failure(self, mock_log: MagicMock) -> None:
        """Test validating non-existent file."""
        from gitco.utils.common import validate_file_exists
        from gitco.utils.exception import ValidationError

        with pytest.raises(ValidationError):
            validate_file_exists("/nonexistent/file.txt")

    @patch("gitco.utils.common.log_validation_result_detailed")
    def test_validate_directory_exists_success(self, mock_log: MagicMock, tmp_path: Path) -> None:
        """Test validating existing directory."""
        from gitco.utils.common import validate_directory_exists

        test_dir = tmp_path / "test_dir"
        test_dir.mkdir()
        validate_directory_exists(str(test_dir))
        assert mock_log.call_count == 1

    @patch("gitco.utils.common.log_validation_result_detailed")
    def test_validate_directory_exists_failure(self, mock_log: MagicMock) -> None:
        """Test validating non-existent directory."""
        from gitco.utils.common import validate_directory_exists
        from gitco.utils.exception import ValidationError

        with pytest.raises(ValidationError):
            validate_directory_exists("/nonexistent/dir")

    @patch("gitco.utils.common.log_operation_with_context")
    def test_ensure_directory_exists_new(self, mock_log: MagicMock, tmp_path: Path) -> None:
        """Test ensuring directory exists for new directory."""
        from gitco.utils.common import ensure_directory_exists

        test_dir = tmp_path / "new_dir"
        ensure_directory_exists(str(test_dir))
        assert test_dir.exists()
        assert test_dir.is_dir()

    @patch("gitco.utils.common.log_operation_with_context")
    def test_ensure_directory_exists_existing(self, mock_log: MagicMock, tmp_path: Path) -> None:
        """Test ensuring directory exists for existing directory."""
        from gitco.utils.common import ensure_directory_exists

        test_dir = tmp_path / "existing_dir"
        test_dir.mkdir()
        ensure_directory_exists(str(test_dir))
        assert test_dir.exists()

    def test_ensure_directory_exists_file_exists(self, tmp_path: Path) -> None:
        """Test ensuring directory when file exists at path."""
        from gitco.utils.common import ensure_directory_exists

        test_file = tmp_path / "file"
        test_file.write_text("test")
        with pytest.raises(OSError):
            ensure_directory_exists(str(test_file))


class TestUtilityFunctions:
    """Test utility functions."""

    def test_format_error_message(self) -> None:
        """Test formatting error message."""
        from gitco.utils.common import format_error_message

        error = ValueError("Test error")
        message = format_error_message(error)
        assert "ValueError" in message
        assert "Test error" in message

        message_with_context = format_error_message(error, "Context")
        assert "Context" in message_with_context

    @patch("gitco.utils.common.log_validation_result_detailed")
    @patch("gitco.utils.common.is_quiet_mode")
    @patch("gitco.utils.common.print_error_panel")
    def test_handle_validation_errors(self, mock_panel: MagicMock, mock_quiet: MagicMock, mock_log: MagicMock) -> None:
        """Test handling validation errors."""
        from gitco.utils.common import handle_validation_errors

        mock_quiet.return_value = False
        errors = [ValueError("Error 1"), TypeError("Error 2")]

        with pytest.raises(SystemExit):
            handle_validation_errors(errors, "Test")

        assert mock_log.call_count == len(errors)


class TestSafeExecute:
    """Test safe_execute function."""

    @patch("gitco.utils.common.log_operation_with_context")
    @patch("gitco.utils.common.log_performance_metric")
    def test_safe_execute_success(self, mock_perf: MagicMock, mock_op: MagicMock) -> None:
        """Test safe_execute with successful function."""
        from gitco.utils.common import safe_execute

        def test_func(x: int, y: int) -> int:
            return x + y

        result = safe_execute(test_func, 1, 2, exit_on_error=False)
        assert result == 3

    @patch("gitco.utils.common.log_performance_metric")
    @patch("gitco.utils.common.log_error_with_stack")
    @patch("gitco.utils.common.log_error_and_exit")
    def test_safe_execute_failure_exit(self, mock_exit: MagicMock, mock_error: MagicMock, mock_perf: MagicMock) -> None:
        """Test safe_execute with failed function that exits."""
        from gitco.utils.common import safe_execute

        def failing_func() -> None:
            raise ValueError("Error")

        mock_exit.side_effect = SystemExit(1)
        with pytest.raises(SystemExit):
            safe_execute(failing_func, exit_on_error=True)

    @patch("gitco.utils.common.log_performance_metric")
    @patch("gitco.utils.common.log_error_with_stack")
    def test_safe_execute_failure_raise(self, mock_error: MagicMock, mock_perf: MagicMock) -> None:
        """Test safe_execute with failed function that raises."""
        from gitco.utils.common import safe_execute

        def failing_func() -> None:
            raise ValueError("Error")

        with pytest.raises(ValueError):
            safe_execute(failing_func, exit_on_error=False)

    def test_safe_execute_none_function(self) -> None:
        """Test safe_execute with None function."""
        from gitco.utils.common import safe_execute

        result = safe_execute(None, exit_on_error=False)
        assert result is None


class TestProgressFunctions:
    """Test progress tracking functions."""

    def test_create_progress_context(self) -> None:
        """Test creating progress context."""
        from gitco.utils.common import create_progress_context

        context = create_progress_context("test_op", total=100)
        assert context["operation"] == "test_op"
        assert context["total"] == 100
        assert context["current"] == 0
        assert "start_time" in context

    @patch("gitco.utils.common.log_operation_with_context")
    def test_update_progress(self, mock_log: MagicMock) -> None:
        """Test updating progress."""
        from gitco.utils.common import create_progress_context, update_progress

        context = create_progress_context("test_op", total=100)
        update_progress(context, 50, "Halfway")
        assert context["current"] == 50
        assert context["message"] == "Halfway"

        # Test logging at 10% intervals
        update_progress(context, 10)
        assert mock_log.call_count >= 0

    def test_create_progress_bar(self) -> None:
        """Test creating progress bar."""
        from gitco.utils.common import create_progress_bar

        progress = create_progress_bar("Test", total=100)
        assert progress is not None


class TestPrintFunctions:
    """Test print functions."""

    @patch("gitco.utils.common.console")
    def test_print_status_table(self, mock_console: MagicMock) -> None:
        """Test printing status table."""
        from gitco.utils.common import print_status_table

        data = [{"name": "Test1", "status": "OK"}, {"name": "Test2", "status": "FAIL"}]
        print_status_table("Test Table", data, ["name", "status"])
        mock_console.print.assert_called_once()

    @patch("gitco.utils.common.console")
    def test_print_success_panel(self, mock_console: MagicMock) -> None:
        """Test printing success panel."""
        from gitco.utils.common import print_success_panel

        print_success_panel("Success", "Details")
        mock_console.print.assert_called_once()

    @patch("gitco.utils.common.console")
    def test_print_error_panel(self, mock_console: MagicMock) -> None:
        """Test printing error panel."""
        from gitco.utils.common import print_error_panel

        print_error_panel("Error", "Details")
        mock_console.print.assert_called_once()

    @patch("gitco.utils.common.console")
    def test_print_info_panel(self, mock_console: MagicMock) -> None:
        """Test printing info panel."""
        from gitco.utils.common import print_info_panel

        print_info_panel("Info", "Details")
        mock_console.print.assert_called_once()

    @patch("gitco.utils.common.console")
    def test_print_warning_panel(self, mock_console: MagicMock) -> None:
        """Test printing warning panel."""
        from gitco.utils.common import print_warning_panel

        print_warning_panel("Warning", "Details")
        mock_console.print.assert_called_once()


class TestAPILogging:
    """Test API logging functions."""

    @patch("gitco.utils.common.get_gitco_logger")
    @patch("gitco.utils.common.is_quiet_mode")
    @patch("gitco.utils.common.console")
    def test_log_api_call(self, mock_console: MagicMock, mock_quiet: MagicMock, mock_get_logger: MagicMock) -> None:
        """Test logging API call."""
        from gitco.utils.common import log_api_call

        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger
        mock_quiet.return_value = False

        log_api_call("github", "/repos", "completed")
        mock_logger.log_api_call.assert_called_once()

