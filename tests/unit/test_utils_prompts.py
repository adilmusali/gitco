"""Tests for GitCo utils.prompts module."""

import os
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from rich.prompt import Confirm, IntPrompt, Prompt

from gitco.utils.prompts import (
    PromptConfig,
    PromptManager,
    PromptTemplate,
    get_prompt_manager,
    prompt_choice,
    prompt_confirm,
    prompt_general_settings,
    prompt_github_settings,
    prompt_llm_settings,
    prompt_list,
    prompt_path,
    prompt_repository_info,
    prompt_repositories,
    prompt_save_configuration,
    prompt_text,
    reset_prompt_manager,
    show_configuration_summary,
)


class TestPromptConfig:
    """Test PromptConfig dataclass."""

    def test_prompt_config_defaults(self) -> None:
        """Test PromptConfig with default values."""
        config = PromptConfig()
        assert config.max_tokens == 1000
        assert config.temperature == 0.7
        assert config.top_p == 1.0
        assert config.frequency_penalty == 0.0
        assert config.presence_penalty == 0.0

    def test_prompt_config_custom(self) -> None:
        """Test PromptConfig with custom values."""
        config = PromptConfig(
            max_tokens=2000,
            temperature=0.9,
            top_p=0.8,
            frequency_penalty=0.5,
            presence_penalty=0.3,
        )
        assert config.max_tokens == 2000
        assert config.temperature == 0.9
        assert config.top_p == 0.8
        assert config.frequency_penalty == 0.5
        assert config.presence_penalty == 0.3


class TestPromptTemplate:
    """Test PromptTemplate dataclass."""

    def test_prompt_template_creation(self) -> None:
        """Test creating PromptTemplate."""
        template = PromptTemplate(
            name="test",
            content="Hello {name}!",
            variables=["name"],
        )
        assert template.name == "test"
        assert template.content == "Hello {name}!"
        assert template.variables == ["name"]

    def test_prompt_template_defaults(self) -> None:
        """Test PromptTemplate with default values."""
        template = PromptTemplate()
        assert template.name is None
        assert template.content is None
        assert template.variables is None


class TestPromptManager:
    """Test PromptManager class."""

    def test_initialization_default(self) -> None:
        """Test PromptManager initialization with default config."""
        manager = PromptManager()
        assert manager.config is None
        assert manager.logger is not None
        assert isinstance(manager.templates, dict)

    def test_initialization_with_config(self) -> None:
        """Test PromptManager initialization with config."""
        config = PromptConfig(max_tokens=2000)
        manager = PromptManager(config)
        assert manager.config == config

    def test_get_prompt_template_existing(self) -> None:
        """Test getting existing prompt template."""
        manager = PromptManager()
        template = PromptTemplate(name="test", content="Test content")
        manager.templates["test"] = template
        result = manager.get_prompt_template("test")
        assert result == template

    def test_get_prompt_template_nonexistent(self) -> None:
        """Test getting non-existent prompt template."""
        manager = PromptManager()
        result = manager.get_prompt_template("nonexistent")
        assert result is None

    def test_format_prompt_with_template_object(self) -> None:
        """Test formatting prompt with template object."""
        manager = PromptManager()
        template = PromptTemplate(
            name="test",
            content="Hello {name}!",
            variables=["name"],
        )
        variables = {"name": "World"}
        result = manager.format_prompt(template, variables)
        assert result == "Hello World!"

    def test_format_prompt_with_template_name(self) -> None:
        """Test formatting prompt with template name."""
        manager = PromptManager()
        template = PromptTemplate(
            name="test",
            content="Hello {name}!",
            variables=["name"],
        )
        manager.templates["test"] = template
        variables = {"name": "World"}
        result = manager.format_prompt("test", variables)
        assert result == "Hello World!"

    def test_format_prompt_no_template(self) -> None:
        """Test formatting prompt with no template."""
        manager = PromptManager()
        result = manager.format_prompt(None, {})
        assert result == ""

    def test_format_prompt_no_variables(self) -> None:
        """Test formatting prompt without variables."""
        manager = PromptManager()
        template = PromptTemplate(name="test", content="Hello World!")
        result = manager.format_prompt(template, None)
        assert result == "Hello World!"

    def test_format_prompt_multiple_variables(self) -> None:
        """Test formatting prompt with multiple variables."""
        manager = PromptManager()
        template = PromptTemplate(
            name="test",
            content="{greeting} {name}! Welcome to {place}.",
            variables=["greeting", "name", "place"],
        )
        variables = {"greeting": "Hello", "name": "World", "place": "GitCo"}
        result = manager.format_prompt(template, variables)
        assert result == "Hello World! Welcome to GitCo."

    def test_format_prompt_nonexistent_template_name(self) -> None:
        """Test formatting prompt with nonexistent template name."""
        manager = PromptManager()
        result = manager.format_prompt("nonexistent", {})
        assert result == ""


class TestPromptManagerSingleton:
    """Test PromptManager singleton functions."""

    def test_get_prompt_manager(self) -> None:
        """Test getting prompt manager instance."""
        manager1 = get_prompt_manager()
        manager2 = get_prompt_manager()
        # Should return same instance (singleton)
        assert manager1 is manager2

    def test_reset_prompt_manager(self) -> None:
        """Test resetting prompt manager."""
        manager1 = get_prompt_manager()
        reset_prompt_manager()
        manager2 = get_prompt_manager()
        # Should be different instances after reset
        assert manager1 is not manager2


class TestPromptText:
    """Test prompt_text function."""

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_text_with_default(self, mock_ask: Mock) -> None:
        """Test prompting for text with default value."""
        mock_ask.return_value = "test_value"
        result = prompt_text("Enter value:", default="default_value")
        assert result == "test_value"
        mock_ask.assert_called_once()

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_text_required_empty(self, mock_ask: Mock) -> None:
        """Test prompting for required text with empty input."""
        mock_ask.side_effect = ["", "valid_value"]
        result = prompt_text("Enter value:", required=True)
        assert result == "valid_value"
        assert mock_ask.call_count == 2

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_text_with_validator_success(self, mock_ask: Mock) -> None:
        """Test prompting for text with validator that passes."""
        mock_ask.return_value = "valid_value"
        
        def validator(value: str) -> None:
            if len(value) < 5:
                raise ValueError("Too short")

        result = prompt_text("Enter value:", validator=validator)
        assert result == "valid_value"

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_text_with_validator_failure(self, mock_ask: Mock) -> None:
        """Test prompting for text with validator that fails."""
        mock_ask.side_effect = ["short", "valid_long_value"]
        
        def validator(value: str) -> None:
            if len(value) < 10:
                raise ValueError("Too short")

        result = prompt_text("Enter value:", validator=validator)
        assert result == "valid_long_value"

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_text_not_required_empty(self, mock_ask: Mock) -> None:
        """Test prompting for text not required with empty input."""
        mock_ask.return_value = ""
        result = prompt_text("Enter value:", required=False)
        assert result == ""


class TestPromptChoice:
    """Test prompt_choice function."""

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_choice_valid_selection(self, mock_ask: Mock) -> None:
        """Test prompting for choice with valid selection."""
        mock_ask.return_value = "1"
        choices = ["option1", "option2", "option3"]
        result = prompt_choice("Select option:", choices)
        assert result == "option1"

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_choice_with_default(self, mock_ask: Mock) -> None:
        """Test prompting for choice with default."""
        mock_ask.return_value = "2"
        choices = ["option1", "option2", "option3"]
        result = prompt_choice("Select option:", choices, default="option2")
        assert result == "option2"

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_choice_invalid_selection(self, mock_ask: Mock) -> None:
        """Test prompting for choice with invalid selection."""
        mock_ask.side_effect = ["10", "1"]
        choices = ["option1", "option2", "option3"]
        result = prompt_choice("Select option:", choices)
        assert result == "option1"

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_choice_empty_input(self, mock_ask: Mock) -> None:
        """Test prompting for choice with empty input."""
        mock_ask.side_effect = ["", "1"]
        choices = ["option1", "option2"]
        result = prompt_choice("Select option:", choices)
        assert result == "option1"

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_choice_invalid_number(self, mock_ask: Mock) -> None:
        """Test prompting for choice with invalid number."""
        mock_ask.side_effect = ["abc", "2"]
        choices = ["option1", "option2"]
        result = prompt_choice("Select option:", choices)
        assert result == "option2"


class TestPromptConfirm:
    """Test prompt_confirm function."""

    @patch("gitco.utils.prompts.Confirm.ask")
    def test_prompt_confirm_true(self, mock_confirm: Mock) -> None:
        """Test prompting for confirmation with True result."""
        mock_confirm.return_value = True
        result = prompt_confirm("Continue?", default=True)
        assert result is True

    @patch("gitco.utils.prompts.Confirm.ask")
    def test_prompt_confirm_false(self, mock_confirm: Mock) -> None:
        """Test prompting for confirmation with False result."""
        mock_confirm.return_value = False
        result = prompt_confirm("Continue?", default=False)
        assert result is False


class TestPromptList:
    """Test prompt_list function."""

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_list_with_values(self, mock_ask: Mock) -> None:
        """Test prompting for list with values."""
        mock_ask.return_value = "item1, item2, item3"
        result = prompt_list("Enter items:", allow_empty=False)
        assert result == ["item1", "item2", "item3"]

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_list_with_default(self, mock_ask: Mock) -> None:
        """Test prompting for list with default values."""
        mock_ask.return_value = "default1, default2"
        result = prompt_list("Enter items:", default=["default1", "default2"])
        assert result == ["default1", "default2"]

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_list_empty_with_allow_empty(self, mock_ask: Mock) -> None:
        """Test prompting for list with empty input allowed."""
        mock_ask.return_value = ""
        result = prompt_list("Enter items:", allow_empty=True)
        assert result == []

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_list_empty_not_allowed(self, mock_ask: Mock) -> None:
        """Test prompting for list with empty input not allowed."""
        mock_ask.side_effect = ["", "item1, item2"]
        result = prompt_list("Enter items:", allow_empty=False)
        assert result == ["item1", "item2"]


class TestPromptPath:
    """Test prompt_path function."""

    @patch("gitco.utils.prompts.Prompt.ask")
    @patch("os.path.expanduser")
    def test_prompt_path_success(
        self, mock_expanduser: Mock, mock_ask: Mock, tmp_path: Path
    ) -> None:
        """Test prompting for path successfully."""
        mock_ask.return_value = str(tmp_path)
        mock_expanduser.return_value = str(tmp_path)
        
        with patch("os.path.exists", return_value=True):
            result = prompt_path("Enter path:", must_exist=True)
            assert result == str(tmp_path)

    @patch("gitco.utils.prompts.Prompt.ask")
    @patch("os.path.expanduser")
    def test_prompt_path_not_exists_must_exist(
        self, mock_expanduser: Mock, mock_ask: Mock, tmp_path: Path
    ) -> None:
        """Test prompting for path that must exist but doesn't."""
        mock_ask.side_effect = ["/nonexistent", str(tmp_path)]
        mock_expanduser.side_effect = lambda x: x
        
        with patch("os.path.exists", side_effect=[False, True]):
            result = prompt_path("Enter path:", must_exist=True)
            assert result == str(tmp_path)

    @patch("gitco.utils.prompts.Prompt.ask")
    @patch("os.path.expanduser")
    @patch("os.makedirs")
    def test_prompt_path_create_if_missing(
        self, mock_makedirs: Mock, mock_expanduser: Mock, mock_ask: Mock, tmp_path: Path
    ) -> None:
        """Test prompting for path with create_if_missing."""
        new_path = tmp_path / "new_dir"
        mock_ask.return_value = str(new_path)
        mock_expanduser.return_value = str(new_path)
        
        with patch("os.path.exists", return_value=False):
            result = prompt_path("Enter path:", create_if_missing=True)
            assert result == str(new_path)
            mock_makedirs.assert_called_once()

    @patch("gitco.utils.prompts.Prompt.ask")
    def test_prompt_path_empty(self, mock_ask: Mock) -> None:
        """Test prompting for path with empty input."""
        mock_ask.side_effect = ["", "/valid/path"]
        
        with patch("os.path.expanduser", return_value="/valid/path"):
            with patch("os.path.exists", return_value=True):
                result = prompt_path("Enter path:")
                assert result == "/valid/path"


class TestPromptRepositoryInfo:
    """Test prompt_repository_info function."""

    @patch("gitco.utils.prompts.prompt_confirm")
    @patch("gitco.utils.prompts.prompt_list")
    @patch("gitco.utils.prompts.prompt_path")
    @patch("gitco.utils.prompts.prompt_text")
    def test_prompt_repository_info_success(
        self,
        mock_text: Mock,
        mock_path: Mock,
        mock_list: Mock,
        mock_confirm: Mock,
        tmp_path: Path,
    ) -> None:
        """Test prompting for repository info successfully."""
        mock_text.side_effect = ["test-repo", "user/fork", "owner/upstream"]
        mock_path.return_value = str(tmp_path)
        mock_list.return_value = ["python", "testing"]
        mock_confirm.return_value = True
        
        result = prompt_repository_info()
        assert result["name"] == "test-repo"
        assert result["fork"] == "user/fork"
        assert result["upstream"] == "owner/upstream"
        assert result["skills"] == ["python", "testing"]
        assert result["analysis_enabled"] is True


class TestPromptLLMSettings:
    """Test prompt_llm_settings function."""

    @patch("gitco.utils.prompts.prompt_text")
    def test_prompt_llm_settings_success(self, mock_text: Mock) -> None:
        """Test prompting for LLM settings successfully."""
        mock_text.return_value = "OPENAI_API_KEY"
        result = prompt_llm_settings()
        assert result["llm_provider"] == "openai"
        assert result["api_key_env"] == "OPENAI_API_KEY"


class TestPromptGitHubSettings:
    """Test prompt_github_settings function."""

    @patch("gitco.utils.prompts.prompt_text")
    @patch("gitco.utils.prompts.prompt_choice")
    @patch("gitco.utils.prompts.prompt_confirm")
    def test_prompt_github_settings_with_git_auth(
        self, mock_confirm: Mock, mock_choice: Mock, mock_text: Mock
    ) -> None:
        """Test prompting for GitHub settings with Git auth."""
        mock_confirm.return_value = True  # Use Git auth
        mock_text.return_value = "https://api.github.com"
        
        result = prompt_github_settings()
        assert result["github_use_git_auth"] is True
        assert result["github_api_url"] == "https://api.github.com"

    @patch("gitco.utils.prompts.prompt_text")
    @patch("gitco.utils.prompts.prompt_choice")
    @patch("gitco.utils.prompts.prompt_confirm")
    def test_prompt_github_settings_with_fallback_token(
        self, mock_confirm: Mock, mock_choice: Mock, mock_text: Mock
    ) -> None:
        """Test prompting for GitHub settings with fallback token."""
        # First: use_github=True, second: use_git_auth=False, third: configure_fallback=True
        mock_confirm.side_effect = [True, False, True]
        mock_choice.return_value = "token"
        mock_text.side_effect = ["GITHUB_TOKEN", "https://api.github.com"]
        
        result = prompt_github_settings()
        assert result["github_use_git_auth"] is False
        assert result["github_token_env"] == "GITHUB_TOKEN"

    @patch("gitco.utils.prompts.prompt_confirm")
    def test_prompt_github_settings_no_github(self, mock_confirm: Mock) -> None:
        """Test prompting for GitHub settings when GitHub not configured."""
        mock_confirm.return_value = False  # Don't configure GitHub
        result = prompt_github_settings()
        assert result == {}


class TestPromptGeneralSettings:
    """Test prompt_general_settings function."""

    @patch("gitco.utils.prompts.IntPrompt.ask")
    @patch("gitco.utils.prompts.prompt_confirm")
    @patch("gitco.utils.prompts.prompt_path")
    def test_prompt_general_settings_success(
        self, mock_path: Mock, mock_confirm: Mock, mock_int: Mock, tmp_path: Path
    ) -> None:
        """Test prompting for general settings successfully."""
        mock_path.return_value = str(tmp_path)
        mock_confirm.return_value = True
        mock_int.return_value = 10
        
        result = prompt_general_settings()
        assert result["default_path"] == str(tmp_path)
        assert result["max_repos_per_batch"] == 10
        assert result["analysis_enabled"] is True


class TestPromptRepositories:
    """Test prompt_repositories function."""

    @patch("gitco.utils.prompts.prompt_repository_info")
    @patch("gitco.utils.prompts.prompt_confirm")
    def test_prompt_repositories_single(
        self, mock_confirm: Mock, mock_repo_info: Mock
    ) -> None:
        """Test prompting for single repository."""
        mock_repo_info.return_value = {
            "name": "test-repo",
            "fork": "user/fork",
            "upstream": "owner/upstream",
        }
        mock_confirm.return_value = False  # Don't add another
        
        result = prompt_repositories()
        assert len(result) == 1
        assert result[0]["name"] == "test-repo"

    @patch("gitco.utils.prompts.prompt_repository_info")
    @patch("gitco.utils.prompts.prompt_confirm")
    def test_prompt_repositories_multiple(
        self, mock_confirm: Mock, mock_repo_info: Mock
    ) -> None:
        """Test prompting for multiple repositories."""
        mock_repo_info.side_effect = [
            {"name": "repo1"},
            {"name": "repo2"},
        ]
        mock_confirm.side_effect = [True, False]  # Add one more, then stop
        
        result = prompt_repositories()
        assert len(result) == 2


class TestShowConfigurationSummary:
    """Test show_configuration_summary function."""

    @patch("gitco.utils.prompts.console.print")
    def test_show_configuration_summary(
        self, mock_print: Mock
    ) -> None:
        """Test showing configuration summary."""
        repositories = [
            {
                "name": "test-repo",
                "fork": "user/fork",
                "upstream": "owner/upstream",
                "local_path": "/path/to/repo",
                "skills": ["python"],
            }
        ]
        settings = {
            "default_path": "~/code",
            "max_repos_per_batch": 10,
            "analysis_enabled": True,
        }
        llm_settings = {"llm_provider": "openai", "api_key_env": "OPENAI_API_KEY"}
        github_settings = {"github_use_git_auth": True}
        
        show_configuration_summary(repositories, settings, llm_settings, github_settings)
        assert mock_print.call_count > 0


class TestPromptSaveConfiguration:
    """Test prompt_save_configuration function."""

    @patch("gitco.utils.prompts.prompt_confirm")
    def test_prompt_save_configuration(self, mock_confirm: Mock) -> None:
        """Test prompting to save configuration."""
        mock_confirm.return_value = True
        result = prompt_save_configuration()
        assert result is True

