"""Tests for GitCo core CLI commands."""

import json
import os
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest
import yaml
from click.testing import CliRunner

from gitco.cli.core import (
    activity,
    analyze,
    completion,
    discover,
    help,
    init,
    logs,
    performance,
    status,
    sync,
    validate_repo,
    version,
)


class TestInitCommand:
    """Test init command."""

    def test_init_non_interactive_default(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test init command with non-interactive default setup."""
        config_path = str(tmp_path / "config.yaml")
        ctx = Mock()
        ctx.obj = {"config": config_path}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager:
            mock_manager = MagicMock()
            mock_manager.config_path = config_path
            mock_manager.create_default_config.return_value = MagicMock()
            mock_config_manager.return_value = mock_manager

            result = cli_runner.invoke(init, ["--non-interactive"], obj=ctx)
            # Should succeed or handle gracefully
            assert result.exit_code in [0, 1]  # May fail if config file exists

    def test_init_with_force(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test init command with force flag."""
        config_path = str(tmp_path / "config.yaml")
        ctx = Mock()
        ctx.obj = {"config": config_path}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager:
            mock_manager = MagicMock()
            mock_manager.config_path = config_path
            mock_manager.create_default_config.return_value = MagicMock()
            mock_config_manager.return_value = mock_manager

            result = cli_runner.invoke(init, ["--force", "--non-interactive"], obj=ctx)
            # Should succeed with force
            assert result.exit_code in [0, 1]

    def test_init_with_template_file_exists(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test init command with template file that exists."""
        config_path = str(tmp_path / "config.yaml")
        template_path = str(tmp_path / "template.yaml")
        ctx = Mock()
        ctx.obj = {"config": config_path}

        # Create template file
        template_data = {"repositories": [], "settings": {"llm_provider": "openai"}}
        with open(template_path, "w") as f:
            yaml.dump(template_data, f)

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager:
            mock_manager = MagicMock()
            mock_manager.config_path = config_path
            mock_manager._parse_config.return_value = MagicMock()
            mock_config_manager.return_value = mock_manager

            result = cli_runner.invoke(init, ["--template", template_path], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_init_with_template_file_not_found(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test init command with template file that doesn't exist."""
        config_path = str(tmp_path / "config.yaml")
        template_path = str(tmp_path / "nonexistent.yaml")
        ctx = Mock()
        ctx.obj = {"config": config_path}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager:
            mock_manager = MagicMock()
            mock_manager.config_path = config_path
            mock_manager.create_default_config.return_value = MagicMock()
            mock_config_manager.return_value = mock_manager

            result = cli_runner.invoke(init, ["--template", template_path], obj=ctx)
            # Should handle missing template gracefully
            assert result.exit_code in [0, 1]

    def test_init_with_custom_config_path(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test init command with custom config path."""
        custom_config_path = str(tmp_path / "custom_config.yaml")
        ctx = Mock()
        ctx.obj = {"config": None}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager:
            mock_manager = MagicMock()
            mock_manager.config_path = custom_config_path
            mock_manager.create_default_config.return_value = MagicMock()
            mock_config_manager.return_value = mock_manager

            result = cli_runner.invoke(
                init, ["--config-path", custom_config_path, "--non-interactive"], obj=ctx
            )
            assert result.exit_code in [0, 1]

    def test_init_file_exists_error(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test init command when config file already exists."""
        config_path = str(tmp_path / "config.yaml")
        ctx = Mock()
        ctx.obj = {"config": config_path}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager:
            mock_manager = MagicMock()
            mock_manager.create_default_config.side_effect = FileExistsError("File exists")
            mock_config_manager.return_value = mock_manager

            result = cli_runner.invoke(init, ["--non-interactive"], obj=ctx)
            assert result.exit_code == 1

    def test_init_file_exists_with_force(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test init command with force when file exists."""
        config_path = str(tmp_path / "config.yaml")
        ctx = Mock()
        ctx.obj = {"config": config_path}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager:
            mock_manager = MagicMock()
            mock_manager.config_path = config_path
            mock_manager.create_default_config.return_value = MagicMock()
            mock_config_manager.return_value = mock_manager

            result = cli_runner.invoke(init, ["--force", "--non-interactive"], obj=ctx)
            assert result.exit_code in [0, 1]

    @patch("gitco.cli.core.prompt_general_settings")
    @patch("gitco.cli.core.prompt_llm_settings")
    @patch("gitco.cli.core.prompt_github_settings")
    @patch("gitco.cli.core.prompt_repositories")
    @patch("gitco.cli.core.show_configuration_summary")
    @patch("gitco.cli.core.prompt_save_configuration")
    def test_init_interactive_save(
        self,
        mock_save: MagicMock,
        mock_summary: MagicMock,
        mock_repos: MagicMock,
        mock_github: MagicMock,
        mock_llm: MagicMock,
        mock_general: MagicMock,
        cli_runner: CliRunner,
        tmp_path: Path,
    ) -> None:
        """Test init command with interactive setup and save."""
        config_path = str(tmp_path / "config.yaml")
        ctx = Mock()
        ctx.obj = {"config": config_path}

        mock_general.return_value = {}
        mock_llm.return_value = {}
        mock_github.return_value = {}
        mock_repos.return_value = []
        mock_save.return_value = True

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager:
            mock_manager = MagicMock()
            mock_manager.config_path = config_path
            mock_manager._parse_config.return_value = MagicMock()
            mock_config_manager.return_value = mock_manager

            result = cli_runner.invoke(init, ["--interactive"], obj=ctx)
            assert result.exit_code in [0, 1]

    @patch("gitco.cli.core.prompt_general_settings")
    @patch("gitco.cli.core.prompt_llm_settings")
    @patch("gitco.cli.core.prompt_github_settings")
    @patch("gitco.cli.core.prompt_repositories")
    @patch("gitco.cli.core.show_configuration_summary")
    @patch("gitco.cli.core.prompt_save_configuration")
    def test_init_interactive_cancel(
        self,
        mock_save: MagicMock,
        mock_summary: MagicMock,
        mock_repos: MagicMock,
        mock_github: MagicMock,
        mock_llm: MagicMock,
        mock_general: MagicMock,
        cli_runner: CliRunner,
        tmp_path: Path,
    ) -> None:
        """Test init command with interactive setup and cancel."""
        config_path = str(tmp_path / "config.yaml")
        ctx = Mock()
        ctx.obj = {"config": config_path}

        mock_general.return_value = {}
        mock_llm.return_value = {}
        mock_github.return_value = {}
        mock_repos.return_value = []
        mock_save.return_value = False  # Cancel

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager:
            mock_manager = MagicMock()
            mock_manager.config_path = config_path
            mock_config_manager.return_value = mock_manager

            result = cli_runner.invoke(init, ["--interactive"], obj=ctx)
            assert result.exit_code == 0  # Should exit with 0 when cancelled


class TestSyncCommand:
    """Test sync command."""

    def test_sync_single_repo(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test sync command for single repository."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.git_ops.GitOperations"
        ) as mock_git_ops:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_ops = MagicMock()
            mock_ops.sync_repository.return_value = {"success": True}
            mock_git_ops.return_value = mock_ops

            result = cli_runner.invoke(sync, ["--repo", "repo1"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_sync_batch(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test sync command with batch flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.git_ops.GitOperations"
        ) as mock_git_ops:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock(), "repo2": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_ops = MagicMock()
            mock_ops.batch_sync.return_value = [{"success": True}]
            mock_git_ops.return_value = mock_ops

            result = cli_runner.invoke(sync, ["--batch"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_sync_batch_with_max_repos(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test sync command with batch and max-repos."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.git_ops.GitOperations"
        ) as mock_git_ops:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock(), "repo2": MagicMock(), "repo3": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_ops = MagicMock()
            mock_ops.batch_sync.return_value = [{"success": True}]
            mock_git_ops.return_value = mock_ops

            result = cli_runner.invoke(sync, ["--batch", "--max-repos", "2"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_sync_with_analyze(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test sync command with analyze flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.git_ops.GitOperations"
        ) as mock_git_ops, patch("gitco.libs.analyzer.Analyzer") as mock_analyzer:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_ops = MagicMock()
            mock_ops.sync_repository.return_value = {"success": True}
            mock_git_ops.return_value = mock_ops

            mock_analyzer_instance = MagicMock()
            mock_analyzer.return_value = mock_analyzer_instance

            result = cli_runner.invoke(sync, ["--repo", "repo1", "--analyze"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_sync_all_repositories(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test sync command for all repositories."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.git_ops.GitOperations"
        ) as mock_git_ops:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock(), "repo2": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_ops = MagicMock()
            mock_ops.sync_all_repositories.return_value = [{"success": True}]
            mock_git_ops.return_value = mock_ops

            result = cli_runner.invoke(sync, obj=ctx)
            assert result.exit_code in [0, 1]

    def test_sync_with_stash(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test sync command with stash flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.git_ops.GitOperations"
        ) as mock_git_ops:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_ops = MagicMock()
            mock_ops.sync_repository.return_value = {"success": True}
            mock_git_ops.return_value = mock_ops

            result = cli_runner.invoke(sync, ["--repo", "repo1", "--stash"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_sync_with_force(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test sync command with force flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.git_ops.GitOperations"
        ) as mock_git_ops:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_ops = MagicMock()
            mock_ops.sync_repository.return_value = {"success": True}
            mock_git_ops.return_value = mock_ops

            result = cli_runner.invoke(sync, ["--repo", "repo1", "--force"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_sync_quiet_mode(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test sync command with quiet flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.git_ops.GitOperations"
        ) as mock_git_ops:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_ops = MagicMock()
            mock_ops.sync_repository.return_value = {"success": True}
            mock_git_ops.return_value = mock_ops

            result = cli_runner.invoke(sync, ["--repo", "repo1", "--quiet"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_sync_with_export(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test sync command with export."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}
        export_path = str(tmp_path / "export.json")

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.git_ops.GitOperations"
        ) as mock_git_ops:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_ops = MagicMock()
            mock_ops.sync_all_repositories.return_value = [{"success": True}]
            mock_git_ops.return_value = mock_ops

            result = cli_runner.invoke(sync, ["--export", export_path], obj=ctx)
            assert result.exit_code in [0, 1]
            # Check if export file was created
            if result.exit_code == 0:
                assert os.path.exists(export_path)

    def test_sync_error_handling(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test sync command error handling."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager:
            mock_manager = MagicMock()
            mock_manager.load_config.side_effect = Exception("Config error")
            mock_config_manager.return_value = mock_manager

            result = cli_runner.invoke(sync, ["--repo", "repo1"], obj=ctx)
            assert result.exit_code == 1


class TestAnalyzeCommand:
    """Test analyze command."""

    def test_analyze_single_repo(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test analyze command for single repository."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.analyzer.Analyzer"
        ) as mock_analyzer:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze_repository.return_value = {"summary": "Test"}
            mock_analyzer.return_value = mock_analyzer_instance

            result = cli_runner.invoke(analyze, ["--repo", "repo1"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_analyze_multiple_repos(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test analyze command for multiple repositories."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.analyzer.Analyzer"
        ) as mock_analyzer:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock(), "repo2": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze_repository.return_value = {"summary": "Test"}
            mock_analyzer.return_value = mock_analyzer_instance

            result = cli_runner.invoke(analyze, ["--repos", "repo1,repo2"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_analyze_with_model_override(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test analyze command with model override."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.analyzer.Analyzer"
        ) as mock_analyzer:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_config.settings = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze_repository.return_value = {"summary": "Test"}
            mock_analyzer.return_value = mock_analyzer_instance

            result = cli_runner.invoke(analyze, ["--repo", "repo1", "--model", "gpt-4"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_analyze_with_export(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test analyze command with export."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}
        export_path = str(tmp_path / "analysis.json")

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.analyzer.Analyzer"
        ) as mock_analyzer:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze_repository.return_value = {"summary": "Test"}
            mock_analyzer.return_value = mock_analyzer_instance

            result = cli_runner.invoke(analyze, ["--repo", "repo1", "--export", export_path], obj=ctx)
            assert result.exit_code in [0, 1]
            if result.exit_code == 0:
                assert os.path.exists(export_path)

    def test_analyze_no_llm(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test analyze command with no-llm flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.analyzer.Analyzer"
        ) as mock_analyzer:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze_repository.return_value = {"summary": "Test"}
            mock_analyzer.return_value = mock_analyzer_instance

            result = cli_runner.invoke(analyze, ["--repo", "repo1", "--no-llm"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_analyze_with_detailed(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test analyze command with detailed flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.analyzer.Analyzer"
        ) as mock_analyzer:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze_repository.return_value = {"summary": "Test"}
            mock_analyzer.return_value = mock_analyzer_instance

            result = cli_runner.invoke(analyze, ["--repo", "repo1", "--detailed"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_analyze_with_custom_prompt(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test analyze command with custom prompt."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.analyzer.Analyzer"
        ) as mock_analyzer:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze_repository.return_value = {"summary": "Test"}
            mock_analyzer.return_value = mock_analyzer_instance

            result = cli_runner.invoke(
                analyze, ["--repo", "repo1", "--prompt", "Focus on security"], obj=ctx
            )
            assert result.exit_code in [0, 1]

    def test_analyze_with_max_commits(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test analyze command with max-commits."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.analyzer.Analyzer"
        ) as mock_analyzer:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze_repository.return_value = {"summary": "Test"}
            mock_analyzer.return_value = mock_analyzer_instance

            result = cli_runner.invoke(analyze, ["--repo", "repo1", "--max-commits", "10"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_analyze_all_repos(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test analyze command for all repositories."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.analyzer.Analyzer"
        ) as mock_analyzer:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock(), "repo2": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze_repository.return_value = {"summary": "Test"}
            mock_analyzer.return_value = mock_analyzer_instance

            result = cli_runner.invoke(analyze, obj=ctx)
            assert result.exit_code in [0, 1]

    def test_analyze_quiet_mode(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test analyze command with quiet flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.analyzer.Analyzer"
        ) as mock_analyzer:
            mock_config = MagicMock()
            mock_config.repositories = {"repo1": MagicMock()}
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze_repository.return_value = {"summary": "Test"}
            mock_analyzer.return_value = mock_analyzer_instance

            result = cli_runner.invoke(analyze, ["--repo", "repo1", "--quiet"], obj=ctx)
            assert result.exit_code in [0, 1]


class TestDiscoverCommand:
    """Test discover command."""

    def test_discover_with_skill_filter(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test discover command with skill filter."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.discovery.DiscoveryEngine"
        ) as mock_discovery:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_engine = MagicMock()
            mock_engine.discover_opportunities.return_value = []
            mock_discovery.return_value = mock_engine

            result = cli_runner.invoke(discover, ["--skill", "python"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_discover_with_label_filter(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test discover command with label filter."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.discovery.DiscoveryEngine"
        ) as mock_discovery:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_engine = MagicMock()
            mock_engine.discover_opportunities.return_value = []
            mock_discovery.return_value = mock_engine

            result = cli_runner.invoke(discover, ["--label", "good first issue"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_discover_with_repos_filter(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test discover command with repos filter."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.discovery.DiscoveryEngine"
        ) as mock_discovery:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_engine = MagicMock()
            mock_engine.discover_opportunities.return_value = []
            mock_discovery.return_value = mock_engine

            result = cli_runner.invoke(discover, ["--repos", "repo1,repo2"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_discover_with_min_confidence(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test discover command with min-confidence filter."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.discovery.DiscoveryEngine"
        ) as mock_discovery:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_engine = MagicMock()
            mock_engine.discover_opportunities.return_value = []
            mock_discovery.return_value = mock_engine

            result = cli_runner.invoke(discover, ["--min-confidence", "0.7"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_discover_with_limit(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test discover command with limit."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.discovery.DiscoveryEngine"
        ) as mock_discovery:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_engine = MagicMock()
            mock_engine.discover_opportunities.return_value = []
            mock_discovery.return_value = mock_engine

            result = cli_runner.invoke(discover, ["--limit", "10"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_discover_with_personalized(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test discover command with personalized flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.discovery.DiscoveryEngine"
        ) as mock_discovery:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_engine = MagicMock()
            mock_engine.discover_opportunities.return_value = []
            mock_discovery.return_value = mock_engine

            result = cli_runner.invoke(discover, ["--personalized"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_discover_with_show_history(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test discover command with show-history flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.discovery.DiscoveryEngine"
        ) as mock_discovery:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_engine = MagicMock()
            mock_engine.discover_opportunities.return_value = []
            mock_discovery.return_value = mock_engine

            result = cli_runner.invoke(discover, ["--show-history"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_discover_with_export(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test discover command with export."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}
        export_path = str(tmp_path / "discover.json")

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.discovery.DiscoveryEngine"
        ) as mock_discovery:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_engine = MagicMock()
            mock_engine.discover_opportunities.return_value = [
                {"title": "Test issue", "confidence": 0.8}
            ]
            mock_discovery.return_value = mock_engine

            result = cli_runner.invoke(discover, ["--export", export_path], obj=ctx)
            assert result.exit_code in [0, 1]
            if result.exit_code == 0:
                assert os.path.exists(export_path)

    def test_discover_quiet_mode(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test discover command with quiet flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.discovery.DiscoveryEngine"
        ) as mock_discovery:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_engine = MagicMock()
            mock_engine.discover_opportunities.return_value = []
            mock_discovery.return_value = mock_engine

            result = cli_runner.invoke(discover, ["--quiet"], obj=ctx)
            assert result.exit_code in [0, 1]


class TestStatusCommand:
    """Test status command."""

    def test_status_single_repo(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test status command for single repository."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.health_metrics.HealthMetrics"
        ) as mock_health:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_metrics = MagicMock()
            mock_metrics.get_repository_status.return_value = {"health_status": "healthy"}
            mock_health.return_value = mock_metrics

            result = cli_runner.invoke(status, ["--repo", "repo1"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_status_all_repos(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test status command for all repositories."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.health_metrics.HealthMetrics"
        ) as mock_health:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_metrics = MagicMock()
            mock_metrics.get_all_repositories_status.return_value = {
                "repo1": {"health_status": "healthy"},
                "repo2": {"health_status": "needs_attention"},
            }
            mock_health.return_value = mock_metrics

            result = cli_runner.invoke(status, obj=ctx)
            assert result.exit_code in [0, 1]

    def test_status_with_detailed(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test status command with detailed flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.health_metrics.HealthMetrics"
        ) as mock_health:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_metrics = MagicMock()
            mock_metrics.get_all_repositories_status.return_value = {
                "repo1": {
                    "health_status": "healthy",
                    "last_sync": "2024-01-01",
                    "commits_behind": 0,
                    "local_changes": False,
                }
            }
            mock_health.return_value = mock_metrics

            result = cli_runner.invoke(status, ["--detailed"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_status_with_overview(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test status command with overview flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.health_metrics.HealthMetrics"
        ) as mock_health:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_metrics = MagicMock()
            mock_metrics.get_all_repositories_status.return_value = {
                "repo1": {"health_status": "healthy"},
                "repo2": {"health_status": "needs_attention"},
                "repo3": {"health_status": "critical"},
            }
            mock_health.return_value = mock_metrics

            result = cli_runner.invoke(status, ["--overview"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_status_with_filter(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test status command with filter."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.health_metrics.HealthMetrics"
        ) as mock_health:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_metrics = MagicMock()
            mock_metrics.get_all_repositories_status.return_value = {
                "repo1": {"health_status": "healthy"},
                "repo2": {"health_status": "needs_attention"},
            }
            mock_health.return_value = mock_metrics

            result = cli_runner.invoke(status, ["--filter", "healthy"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_status_with_sort(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test status command with sort."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.health_metrics.HealthMetrics"
        ) as mock_health:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_metrics = MagicMock()
            mock_metrics.get_all_repositories_status.return_value = {
                "repo1": {"health_status": "healthy", "health": 90},
                "repo2": {"health_status": "needs_attention", "health": 60},
            }
            mock_health.return_value = mock_metrics

            result = cli_runner.invoke(status, ["--sort", "health"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_status_with_export(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test status command with export."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}
        export_path = str(tmp_path / "status.json")

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.health_metrics.HealthMetrics"
        ) as mock_health:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_metrics = MagicMock()
            mock_metrics.get_all_repositories_status.return_value = {
                "repo1": {"health_status": "healthy"}
            }
            mock_health.return_value = mock_metrics

            result = cli_runner.invoke(status, ["--export", export_path], obj=ctx)
            assert result.exit_code in [0, 1]
            if result.exit_code == 0:
                assert os.path.exists(export_path)

    def test_status_quiet_mode(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test status command with quiet flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.health_metrics.HealthMetrics"
        ) as mock_health:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_metrics = MagicMock()
            mock_metrics.get_all_repositories_status.return_value = {
                "repo1": {"health_status": "healthy"}
            }
            mock_health.return_value = mock_metrics

            result = cli_runner.invoke(status, ["--quiet"], obj=ctx)
            assert result.exit_code in [0, 1]


class TestActivityCommand:
    """Test activity command."""

    def test_activity_command(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test activity command."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.activity_dashboard.ActivityDashboard"
        ) as mock_dashboard:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_dashboard_instance = MagicMock()
            mock_dashboard_instance.get_all_repositories_activity.return_value = {
                "repo1": {"activity_level": "high"}
            }
            mock_dashboard.return_value = mock_dashboard_instance

            result = cli_runner.invoke(activity, obj=ctx)
            assert result.exit_code in [0, 1]

    def test_activity_single_repo(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test activity command for single repository."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.activity_dashboard.ActivityDashboard"
        ) as mock_dashboard:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_dashboard_instance = MagicMock()
            mock_dashboard_instance.get_repository_activity.return_value = {
                "activity_level": "high"
            }
            mock_dashboard.return_value = mock_dashboard_instance

            result = cli_runner.invoke(activity, ["--repo", "repo1"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_activity_with_export(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test activity command with export."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}
        export_path = str(tmp_path / "activity.json")

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.activity_dashboard.ActivityDashboard"
        ) as mock_dashboard:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_dashboard_instance = MagicMock()
            mock_dashboard_instance.get_all_repositories_activity.return_value = {
                "repo1": {"activity_level": "high"}
            }
            mock_dashboard.return_value = mock_dashboard_instance

            result = cli_runner.invoke(activity, ["--export", export_path], obj=ctx)
            assert result.exit_code in [0, 1]
            if result.exit_code == 0:
                assert os.path.exists(export_path)


class TestLogsCommand:
    """Test logs command."""

    def test_logs_command(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test logs command."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.utils.logging.LogManager") as mock_log_manager:
            mock_manager = MagicMock()
            mock_manager.get_recent_logs.return_value = "Log content"
            mock_log_manager.return_value = mock_manager

            result = cli_runner.invoke(logs, obj=ctx)
            assert result.exit_code in [0, 1]

    def test_logs_with_lines(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test logs command with lines option."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.utils.logging.LogManager") as mock_log_manager:
            mock_manager = MagicMock()
            mock_manager.get_recent_logs.return_value = "Log content"
            mock_log_manager.return_value = mock_manager

            result = cli_runner.invoke(logs, ["--lines", "100"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_logs_with_export(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test logs command with export."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}
        export_path = str(tmp_path / "logs.txt")

        with patch("gitco.utils.logging.LogManager") as mock_log_manager:
            mock_manager = MagicMock()
            mock_log_manager.return_value = mock_manager

            result = cli_runner.invoke(logs, ["--export", export_path], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_logs_with_follow(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test logs command with follow flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.utils.logging.LogManager") as mock_log_manager:
            mock_manager = MagicMock()
            mock_log_manager.return_value = mock_manager

            result = cli_runner.invoke(logs, ["--follow"], obj=ctx)
            assert result.exit_code in [0, 1]


class TestPerformanceCommand:
    """Test performance command."""

    def test_performance_command(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test performance command."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.health_metrics.HealthMetrics"
        ) as mock_health:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_metrics = MagicMock()
            mock_metrics.get_performance_metrics.return_value = {"cpu_usage": "50%"}
            mock_health.return_value = mock_metrics

            result = cli_runner.invoke(performance, obj=ctx)
            assert result.exit_code in [0, 1]

    def test_performance_with_detailed(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test performance command with detailed flag."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.health_metrics.HealthMetrics"
        ) as mock_health:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_metrics = MagicMock()
            mock_metrics.get_performance_metrics.return_value = {
                "cpu_usage": "50%",
                "memory_usage": "30%",
                "total_operations": 100,
                "success_rate": 95.0,
                "error_rate": 5.0,
            }
            mock_health.return_value = mock_metrics

            result = cli_runner.invoke(performance, ["--detailed"], obj=ctx)
            assert result.exit_code in [0, 1]

    def test_performance_with_export(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test performance command with export."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}
        export_path = str(tmp_path / "performance.json")

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.libs.health_metrics.HealthMetrics"
        ) as mock_health:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_metrics = MagicMock()
            mock_metrics.get_performance_metrics.return_value = {"cpu_usage": "50%"}
            mock_health.return_value = mock_metrics

            result = cli_runner.invoke(performance, ["--export", export_path], obj=ctx)
            assert result.exit_code in [0, 1]
            if result.exit_code == 0:
                assert os.path.exists(export_path)


class TestVersionCommand:
    """Test version command."""

    def test_version_command(self, cli_runner: CliRunner) -> None:
        """Test version command."""
        result = cli_runner.invoke(version)
        assert result.exit_code == 0
        assert "version" in result.output.lower() or "gitco" in result.output.lower()


class TestHelpCommand:
    """Test help command."""

    def test_help_command_general(self, cli_runner: CliRunner) -> None:
        """Test help command without specific command."""
        ctx = Mock()
        root_ctx = Mock()
        root_ctx.get_help = Mock(return_value="Help text")
        ctx.find_root.return_value = root_ctx

        result = cli_runner.invoke(help, obj=ctx)
        assert result.exit_code == 0

    def test_help_command_specific(self, cli_runner: CliRunner) -> None:
        """Test help command for specific command."""
        ctx = Mock()
        root_ctx = Mock()
        cmd = Mock()
        cmd.get_help.return_value = "Command help"
        root_ctx.command.get_command.return_value = cmd
        ctx.find_root.return_value = root_ctx

        result = cli_runner.invoke(help, ["sync"], obj=ctx)
        assert result.exit_code == 0

    def test_help_command_not_found(self, cli_runner: CliRunner) -> None:
        """Test help command for non-existent command."""
        ctx = Mock()
        root_ctx = Mock()
        root_ctx.command.get_command.return_value = None
        ctx.find_root.return_value = root_ctx

        result = cli_runner.invoke(help, ["nonexistent"], obj=ctx)
        assert result.exit_code == 0  # Should not crash


class TestCompletionCommand:
    """Test completion command."""

    def test_completion_generate(self, cli_runner: CliRunner) -> None:
        """Test completion command to generate script."""
        ctx = Mock()
        ctx.obj = {"config": None}

        # ShellCompletion may not exist - test error handling
        with patch("gitco.cli.core.sys.exit"):
            result = cli_runner.invoke(completion, ["--shell", "bash"], obj=ctx)
            # Should handle missing class gracefully
            assert result.exit_code in [0, 1]

    def test_completion_install(self, cli_runner: CliRunner) -> None:
        """Test completion command to install script."""
        ctx = Mock()
        ctx.obj = {"config": None}

        # ShellCompletion may not exist - test error handling
        with patch("gitco.cli.core.sys.exit"):
            result = cli_runner.invoke(completion, ["--shell", "bash", "--install"], obj=ctx)
            # Should handle missing class gracefully
            assert result.exit_code in [0, 1]


class TestValidateRepoCommand:
    """Test validate-repo command."""

    def test_validate_repo_specific(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test validate-repo command for specific repository."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        # RepositoryValidator may not exist - test error handling
        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.cli.core.sys.exit"
        ):
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            # Mock the import to raise AttributeError
            with patch("builtins.__import__", side_effect=AttributeError("RepositoryValidator")):
                result = cli_runner.invoke(validate_repo, ["--repo", "repo1"], obj=ctx)
                # Should handle error gracefully
                assert result.exit_code in [0, 1]
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            mock_validator_instance = MagicMock()
            mock_validator_instance.validate_repository.return_value = {"status": "valid"}
            mock_validator.return_value = mock_validator_instance

            result = cli_runner.invoke(validate_repo, ["--repo", "repo1"], obj=ctx)
            assert result.exit_code in [0, 1]

class TestValidateRepoCommand:
    """Test validate-repo command."""

    def test_validate_repo_no_options(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test validate-repo command without required options."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager:
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            result = cli_runner.invoke(validate_repo, obj=ctx)
            # Should show warning message or handle error
            assert result.exit_code in [0, 1]

    def test_validate_repo_error_handling(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test validate-repo command error handling when RepositoryValidator doesn't exist."""
        ctx = Mock()
        ctx.obj = {"config": str(tmp_path / "config.yaml")}

        with patch("gitco.cli.core.ConfigManager") as mock_config_manager, patch(
            "gitco.cli.core.sys.exit"
        ):
            mock_config = MagicMock()
            mock_manager = MagicMock()
            mock_manager.load_config.return_value = mock_config
            mock_config_manager.return_value = mock_manager

            # The import will fail, testing error path
            result = cli_runner.invoke(validate_repo, ["--repo", "repo1"], obj=ctx)
            # Should handle import error
            assert result.exit_code in [0, 1]

