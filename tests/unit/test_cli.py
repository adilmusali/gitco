"""Tests for GitCo CLI module."""

import pytest
from click.testing import CliRunner

# Import main from the cli.py module file
import importlib.util
from pathlib import Path
import sys

cli_path = Path(__file__).parent.parent.parent / "src" / "gitco" / "cli.py"
spec = importlib.util.spec_from_file_location("gitco.cli_module", cli_path)
cli_module = importlib.util.module_from_spec(spec)
sys.modules["gitco.cli_module"] = cli_module
spec.loader.exec_module(cli_module)
main = cli_module.main


class TestMainCLI:
    """Test the main CLI entry point."""

    def test_main_help(self, cli_runner: CliRunner) -> None:
        """Test main CLI help command."""
        result = cli_runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "GitCo" in result.output

    def test_main_version(self, cli_runner: CliRunner) -> None:
        """Test main CLI version option."""
        result = cli_runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert "version" in result.output.lower() or "gitco" in result.output.lower()

    def test_main_verbose(self, cli_runner: CliRunner) -> None:
        """Test main CLI verbose flag."""
        result = cli_runner.invoke(main, ["--verbose", "--help"])
        assert result.exit_code == 0

    def test_main_quiet(self, cli_runner: CliRunner) -> None:
        """Test main CLI quiet flag."""
        result = cli_runner.invoke(main, ["--quiet", "--help"])
        assert result.exit_code == 0

    def test_main_debug(self, cli_runner: CliRunner) -> None:
        """Test main CLI debug flag."""
        result = cli_runner.invoke(main, ["--debug", "--help"])
        assert result.exit_code == 0

    def test_main_log_file(self, cli_runner: CliRunner, tmp_path) -> None:
        """Test main CLI log file option."""
        log_file = str(tmp_path / "test.log")
        result = cli_runner.invoke(main, ["--log-file", log_file, "--help"])
        assert result.exit_code == 0

    def test_main_detailed_log(self, cli_runner: CliRunner) -> None:
        """Test main CLI detailed log flag."""
        result = cli_runner.invoke(main, ["--detailed-log", "--help"])
        assert result.exit_code == 0

    def test_main_max_log_size(self, cli_runner: CliRunner) -> None:
        """Test main CLI max log size option."""
        result = cli_runner.invoke(main, ["--max-log-size", "5", "--help"])
        assert result.exit_code == 0

    def test_main_log_backups(self, cli_runner: CliRunner) -> None:
        """Test main CLI log backups option."""
        result = cli_runner.invoke(main, ["--log-backups", "3", "--help"])
        assert result.exit_code == 0

    def test_main_config_path(self, cli_runner: CliRunner, tmp_path) -> None:
        """Test main CLI config path option."""
        config_path = str(tmp_path / "config.yaml")
        result = cli_runner.invoke(main, ["--config", config_path, "--help"])
        assert result.exit_code == 0

    def test_main_log_level(self, cli_runner: CliRunner) -> None:
        """Test main CLI log level option."""
        for level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            result = cli_runner.invoke(main, ["--log-level", level, "--help"])
            assert result.exit_code == 0

    def test_main_output_format(self, cli_runner: CliRunner) -> None:
        """Test main CLI output format option."""
        for fmt in ["text", "json", "csv"]:
            result = cli_runner.invoke(main, ["--output-format", fmt, "--help"])
            assert result.exit_code == 0

    def test_main_no_color(self, cli_runner: CliRunner) -> None:
        """Test main CLI no color flag."""
        result = cli_runner.invoke(main, ["--no-color", "--help"])
        assert result.exit_code == 0

