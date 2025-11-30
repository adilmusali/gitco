"""Tests for GitCo logging utilities."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from gitco.utils.logging import (
    GitCoLogger,
    create_gitco_logger,
    get_gitco_logger,
    set_gitco_logger,
)


class TestGitCoLogger:
    """Test GitCoLogger class."""

    def test_initialization_default(self) -> None:
        """Test initializing GitCoLogger with defaults."""
        logger = GitCoLogger()
        assert logger.name == "gitco"
        assert logger.log_file is None
        assert logger.detailed is False

    def test_initialization_custom(self, tmp_path: Path) -> None:
        """Test initializing GitCoLogger with custom values."""
        log_file = str(tmp_path / "test.log")
        logger = GitCoLogger(
            name="test_logger",
            log_file=log_file,
            level="DEBUG",
            detailed=True,
            max_file_size=1024,
            backup_count=3,
        )
        assert logger.name == "test_logger"
        assert logger.log_file == log_file
        assert logger.detailed is True
        assert logger.max_file_size == 1024
        assert logger.backup_count == 3

    def test_log_structured(self) -> None:
        """Test logging structured message."""
        logger = GitCoLogger()
        logger.log_structured("INFO", "Test message", {"key": "value"})
        # Should not raise exception

    def test_start_operation(self) -> None:
        """Test starting an operation."""
        logger = GitCoLogger()
        logger.start_operation("test_op", {"key": "value"})
        assert "test_op" in logger.operation_timers

    def test_end_operation_success(self) -> None:
        """Test ending an operation successfully."""
        logger = GitCoLogger()
        logger.start_operation("test_op", {"key": "value"})
        logger.end_operation("test_op", success=True, context={"result": "ok"})
        assert "test_op" not in logger.operation_timers
        assert "test_op" in logger.performance_metrics

    def test_end_operation_failure(self) -> None:
        """Test ending an operation with failure."""
        logger = GitCoLogger()
        logger.start_operation("test_op", {"key": "value"})
        logger.end_operation("test_op", success=False, context={"error": "fail"})
        assert "test_op" not in logger.operation_timers

    def test_log_error(self) -> None:
        """Test logging error."""
        logger = GitCoLogger()
        error = ValueError("Test error")
        logger.log_error(error, "test_op", {"key": "value"})
        # Should not raise exception

    def test_log_configuration_change(self) -> None:
        """Test logging configuration change."""
        logger = GitCoLogger()
        logger.log_configuration_change("repositories", "added", {"repo": "test"})
        # Should not raise exception

    def test_log_api_call(self) -> None:
        """Test logging API call."""
        logger = GitCoLogger()
        logger.log_api_call("github", "/repos", "GET", 200, 0.5, True)
        # Should not raise exception

    def test_log_repository_operation(self) -> None:
        """Test logging repository operation."""
        logger = GitCoLogger()
        logger.log_repository_operation("repo", "sync", "started", {"branch": "main"})
        # Should not raise exception

    def test_log_validation(self) -> None:
        """Test logging validation."""
        logger = GitCoLogger()
        logger.log_validation("config", True, "Valid", {"key": "value"})
        # Should not raise exception

    @patch("gitco.utils.logging.console")
    def test_print_performance_summary(self, mock_console: MagicMock) -> None:
        """Test printing performance summary."""
        logger = GitCoLogger()
        logger.start_operation("op1")
        logger.end_operation("op1", success=True)
        logger.start_operation("op2")
        logger.end_operation("op2", success=False)
        logger.print_performance_summary()
        mock_console.print.assert_called()

    def test_get_performance_summary(self) -> None:
        """Test getting performance summary."""
        logger = GitCoLogger()
        logger.start_operation("test_op")
        logger.end_operation("test_op", success=True)
        summary = logger.get_performance_summary()
        assert "test_op" in summary["operations"]
        assert summary["total_operations"] == 1

    def test_get_performance_summary_empty(self) -> None:
        """Test getting performance summary with no operations."""
        logger = GitCoLogger()
        summary = logger.get_performance_summary()
        assert summary == {}

    def test_setup_handlers_with_file(self, tmp_path: Path) -> None:
        """Test setting up handlers with log file."""
        log_file = str(tmp_path / "test.log")
        logger = GitCoLogger(log_file=log_file)
        assert len(logger.logger.handlers) >= 1
        # Close handlers to avoid warnings
        for handler in logger.logger.handlers:
            handler.close()

    def test_setup_handlers_detailed(self) -> None:
        """Test setting up handlers with detailed format."""
        logger = GitCoLogger(detailed=True)
        # Check that detailed format is used
        assert logger.detailed is True
        # Close handlers to avoid warnings
        for handler in logger.logger.handlers:
            handler.close()

    def test_setup_handlers_creates_directory(self, tmp_path: Path) -> None:
        """Test that log directory is created if it doesn't exist."""
        log_file = str(tmp_path / "nested" / "test.log")
        logger = GitCoLogger(log_file=log_file)
        # Directory should be created
        assert (tmp_path / "nested").exists()
        # Close handlers to avoid warnings
        for handler in logger.logger.handlers:
            handler.close()

    def test_export_logs_json(self, tmp_path: Path) -> None:
        """Test exporting logs to JSON."""
        logger = GitCoLogger()
        logger.start_operation("test_op")
        logger.end_operation("test_op", success=True)
        
        output_file = str(tmp_path / "export.json")
        logger.export_logs(output_file, format="json")
        assert Path(output_file).exists()
        # Close handlers to avoid warnings
        for handler in logger.logger.handlers:
            handler.close()

    def test_export_logs_csv(self, tmp_path: Path) -> None:
        """Test exporting logs to CSV."""
        logger = GitCoLogger()
        logger.start_operation("test_op")
        logger.end_operation("test_op", success=True)
        
        output_file = str(tmp_path / "export.csv")
        logger.export_logs(output_file, format="csv")
        assert Path(output_file).exists()
        # Close handlers to avoid warnings
        for handler in logger.logger.handlers:
            handler.close()

    def test_end_operation_not_started(self) -> None:
        """Test ending an operation that wasn't started."""
        logger = GitCoLogger()
        logger.end_operation("test_op", success=True)
        # Should log warning but not crash


class TestLoggerFactory:
    """Test logger factory functions."""

    def test_create_gitco_logger_default(self) -> None:
        """Test creating GitCo logger with defaults."""
        logger = create_gitco_logger()
        assert isinstance(logger, GitCoLogger)
        assert logger.name == "gitco"

    def test_create_gitco_logger_custom(self, tmp_path: Path) -> None:
        """Test creating GitCo logger with custom values."""
        log_file = str(tmp_path / "test.log")
        logger = create_gitco_logger(
            log_file=log_file,
            level="DEBUG",
            detailed=True,
        )
        assert logger.log_file == log_file
        assert logger.detailed is True
        # Close handlers to avoid warnings
        for handler in logger.logger.handlers:
            handler.close()

    def test_get_gitco_logger_default(self) -> None:
        """Test getting default GitCo logger."""
        from gitco.utils.logging import set_gitco_logger
        # Reset global logger
        set_gitco_logger(None)
        logger = get_gitco_logger()
        assert isinstance(logger, GitCoLogger)

    def test_set_gitco_logger(self) -> None:
        """Test setting GitCo logger."""
        custom_logger = GitCoLogger(name="custom")
        set_gitco_logger(custom_logger)
        logger = get_gitco_logger()
        assert logger.name == "custom"

