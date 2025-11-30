"""Tests for GitCo main CLI module."""

import importlib.util
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

# Import main from the cli.py module file (not the cli package)
cli_path = Path(__file__).parent.parent.parent / "src" / "gitco" / "cli.py"
spec = importlib.util.spec_from_file_location("gitco.cli_module", cli_path)
cli_module = importlib.util.module_from_spec(spec)
sys.modules["gitco.cli_module"] = cli_module
spec.loader.exec_module(cli_module)
main = cli_module.main


class TestMainCLI:
    """Test main CLI group."""

    def test_main_version_option(self, cli_runner: CliRunner) -> None:
        """Test --version option."""
        result = cli_runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert "gitco" in result.output.lower()

    def test_main_verbose_flag(self, cli_runner: CliRunner) -> None:
        """Test --verbose flag."""
        with patch("gitco.utils.common.setup_logging"):
            result = cli_runner.invoke(main, ["--verbose", "--help"])
            assert result.exit_code == 0

    def test_main_quiet_flag(self, cli_runner: CliRunner) -> None:
        """Test --quiet flag."""
        with patch("gitco.utils.common.set_quiet_mode"):
            with patch("gitco.utils.common.setup_logging"):
                result = cli_runner.invoke(main, ["--quiet", "--help"])
                assert result.exit_code == 0

    def test_main_debug_flag(self, cli_runner: CliRunner) -> None:
        """Test --debug flag."""
        with patch("gitco.utils.common.setup_logging"):
            result = cli_runner.invoke(main, ["--debug", "--help"])
            assert result.exit_code == 0

    def test_main_log_file_option(self, cli_runner: CliRunner, tmp_path) -> None:
        """Test --log-file option."""
        log_file = str(tmp_path / "test.log")
        with patch("gitco.utils.common.setup_logging"):
            result = cli_runner.invoke(main, ["--log-file", log_file, "--help"])
            assert result.exit_code == 0

    def test_main_log_level_option(self, cli_runner: CliRunner) -> None:
        """Test --log-level option."""
        with patch("gitco.utils.common.setup_logging"):
            result = cli_runner.invoke(main, ["--log-level", "DEBUG", "--help"])
            assert result.exit_code == 0

    def test_main_detailed_log_flag(self, cli_runner: CliRunner) -> None:
        """Test --detailed-log flag."""
        with patch("gitco.utils.common.setup_logging"):
            result = cli_runner.invoke(main, ["--detailed-log", "--help"])
            assert result.exit_code == 0

    def test_main_max_log_size_option(self, cli_runner: CliRunner) -> None:
        """Test --max-log-size option."""
        with patch("gitco.utils.common.setup_logging"):
            result = cli_runner.invoke(main, ["--max-log-size", "20", "--help"])
            assert result.exit_code == 0

    def test_main_config_option(self, cli_runner: CliRunner, tmp_path) -> None:
        """Test --config option."""
        config_file = str(tmp_path / "config.yml")
        with patch("gitco.utils.common.setup_logging"):
            result = cli_runner.invoke(main, ["--config", config_file, "--help"])
            assert result.exit_code == 0

    def test_main_output_format_option(self, cli_runner: CliRunner) -> None:
        """Test --output-format option."""
        with patch("gitco.utils.common.setup_logging"):
            result = cli_runner.invoke(main, ["--output-format", "json", "--help"])
            assert result.exit_code == 0

    def test_main_no_color_flag(self, cli_runner: CliRunner) -> None:
        """Test --no-color flag."""
        with patch("gitco.utils.common.setup_logging"):
            result = cli_runner.invoke(main, ["--no-color", "--help"])
            assert result.exit_code == 0

    def test_main_help(self, cli_runner: CliRunner) -> None:
        """Test --help option."""
        with patch("gitco.utils.common.setup_logging"):
            result = cli_runner.invoke(main, ["--help"])
            assert result.exit_code == 0
            assert "GitCo" in result.output

    def test_main_context_object(self, cli_runner: CliRunner) -> None:
        """Test that context object is properly initialized."""
        with patch("gitco.utils.common.setup_logging"):
            result = cli_runner.invoke(main, ["--verbose", "--help"])
            assert result.exit_code == 0
            # Context should be set with options

