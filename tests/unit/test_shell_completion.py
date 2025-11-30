"""Tests for GitCo shell completion templates module."""

from unittest.mock import Mock

import pytest

from gitco.templates.shell_completion import (
    BASH_COMPLETION_TEMPLATE,
    CompletionConfig,
    CompletionTemplate,
    ShellCompletionGenerator,
    ZSH_COMPLETION_TEMPLATE,
    generate_completion_script,
    get_completion_generator,
    reset_completion_generator,
)


class TestCompletionTemplates:
    """Test completion template constants."""

    def test_bash_completion_template_exists(self) -> None:
        """Test that BASH_COMPLETION_TEMPLATE exists and has content."""
        assert BASH_COMPLETION_TEMPLATE is not None
        assert isinstance(BASH_COMPLETION_TEMPLATE, str)
        assert len(BASH_COMPLETION_TEMPLATE) > 0

    def test_zsh_completion_template_exists(self) -> None:
        """Test that ZSH_COMPLETION_TEMPLATE exists and has content."""
        assert ZSH_COMPLETION_TEMPLATE is not None
        assert isinstance(ZSH_COMPLETION_TEMPLATE, str)
        assert len(ZSH_COMPLETION_TEMPLATE) > 0

    def test_bash_template_contains_keywords(self) -> None:
        """Test that bash template contains expected keywords."""
        assert "bash" in BASH_COMPLETION_TEMPLATE.lower() or "_gitco_completion" in BASH_COMPLETION_TEMPLATE
        assert "gitco" in BASH_COMPLETION_TEMPLATE.lower()

    def test_zsh_template_contains_keywords(self) -> None:
        """Test that zsh template contains expected keywords."""
        assert "zsh" in ZSH_COMPLETION_TEMPLATE.lower() or "_gitco" in ZSH_COMPLETION_TEMPLATE
        assert "gitco" in ZSH_COMPLETION_TEMPLATE.lower()


class TestCompletionConfig:
    """Test CompletionConfig dataclass."""

    def test_completion_config_defaults(self) -> None:
        """Test CompletionConfig with default values."""
        config = CompletionConfig()
        assert config.shell_type == "bash"
        assert config.command_name == "gitco"
        assert config.enable_descriptions is True
        assert config.enable_subcommands is True

    def test_completion_config_custom(self) -> None:
        """Test CompletionConfig with custom values."""
        config = CompletionConfig(
            shell_type="zsh",
            command_name="custom",
            enable_descriptions=False,
            enable_subcommands=False,
        )
        assert config.shell_type == "zsh"
        assert config.command_name == "custom"
        assert config.enable_descriptions is False
        assert config.enable_subcommands is False


class TestCompletionTemplate:
    """Test CompletionTemplate dataclass."""

    def test_completion_template_creation(self) -> None:
        """Test creating CompletionTemplate."""
        template = CompletionTemplate(
            name="test",
            content="test content",
            shell_type="bash",
        )
        assert template.name == "test"
        assert template.content == "test content"
        assert template.shell_type == "bash"

    def test_completion_template_defaults(self) -> None:
        """Test CompletionTemplate with default values."""
        template = CompletionTemplate()
        assert template.name is None
        assert template.content is None
        assert template.shell_type is None


class TestShellCompletionGenerator:
    """Test ShellCompletionGenerator class."""

    def test_initialization_default(self) -> None:
        """Test ShellCompletionGenerator initialization with default config."""
        generator = ShellCompletionGenerator()
        assert generator.config is None
        assert generator.logger is not None
        assert "bash" in generator.templates
        assert "zsh" in generator.templates

    def test_initialization_with_config(self) -> None:
        """Test ShellCompletionGenerator initialization with config."""
        config = CompletionConfig(shell_type="bash")
        generator = ShellCompletionGenerator(config)
        assert generator.config == config

    def test_generate_completion_script_bash(self) -> None:
        """Test generating bash completion script."""
        config = CompletionConfig(shell_type="bash")
        generator = ShellCompletionGenerator(config)
        script = generator.generate_completion_script()
        assert isinstance(script, str)
        assert len(script) > 0
        assert script == BASH_COMPLETION_TEMPLATE

    def test_generate_completion_script_zsh(self) -> None:
        """Test generating zsh completion script."""
        config = CompletionConfig(shell_type="zsh")
        generator = ShellCompletionGenerator(config)
        script = generator.generate_completion_script()
        assert isinstance(script, str)
        assert len(script) > 0
        assert script == ZSH_COMPLETION_TEMPLATE

    def test_generate_completion_script_no_config(self) -> None:
        """Test generating completion script without config."""
        generator = ShellCompletionGenerator()
        script = generator.generate_completion_script()
        assert script == ""

    def test_generate_completion_script_invalid_shell(self) -> None:
        """Test generating completion script for invalid shell."""
        config = CompletionConfig(shell_type="invalid")
        generator = ShellCompletionGenerator(config)
        script = generator.generate_completion_script()
        assert script == ""

    def test_get_completion_template_existing(self) -> None:
        """Test getting existing completion template."""
        generator = ShellCompletionGenerator()
        template = generator.get_completion_template("bash")
        assert template is not None
        assert template.name == "bash"
        assert template.content == BASH_COMPLETION_TEMPLATE

    def test_get_completion_template_nonexistent(self) -> None:
        """Test getting non-existent completion template."""
        generator = ShellCompletionGenerator()
        template = generator.get_completion_template("nonexistent")
        assert template is None

    def test_format_completion_script_with_template(self) -> None:
        """Test formatting completion script with template object."""
        generator = ShellCompletionGenerator()
        template = CompletionTemplate(
            name="test",
            content="Hello {name}!",
            shell_type="bash",
        )
        variables = {"name": "World"}
        result = generator.format_completion_script(template, variables)
        assert result == "Hello World!"

    def test_format_completion_script_with_template_name(self) -> None:
        """Test formatting completion script with template name."""
        generator = ShellCompletionGenerator()
        variables = {"test": "value"}
        result = generator.format_completion_script("bash", variables)
        assert isinstance(result, str)
        # Should contain the bash template content
        assert len(result) > 0

    def test_format_completion_script_no_template(self) -> None:
        """Test formatting completion script with no template."""
        generator = ShellCompletionGenerator()
        result = generator.format_completion_script(None, {})
        assert result == ""

    def test_format_completion_script_nonexistent_template(self) -> None:
        """Test formatting completion script with nonexistent template name."""
        generator = ShellCompletionGenerator()
        result = generator.format_completion_script("nonexistent", {})
        assert result == ""

    def test_format_completion_script_no_variables(self) -> None:
        """Test formatting completion script without variables."""
        generator = ShellCompletionGenerator()
        template = CompletionTemplate(
            name="test",
            content="Hello World!",
            shell_type="bash",
        )
        result = generator.format_completion_script(template, None)
        assert result == "Hello World!"

    def test_format_completion_script_multiple_variables(self) -> None:
        """Test formatting completion script with multiple variables."""
        generator = ShellCompletionGenerator()
        template = CompletionTemplate(
            name="test",
            content="{greeting} {name}! Welcome to {place}.",
            shell_type="bash",
        )
        variables = {"greeting": "Hello", "name": "World", "place": "GitCo"}
        result = generator.format_completion_script(template, variables)
        assert result == "Hello World! Welcome to GitCo."


class TestShellCompletionGeneratorSingleton:
    """Test ShellCompletionGenerator singleton functions."""

    def test_get_completion_generator(self) -> None:
        """Test getting completion generator instance."""
        generator1 = get_completion_generator()
        generator2 = get_completion_generator()
        # Should return same instance (singleton)
        assert generator1 is generator2

    def test_reset_completion_generator(self) -> None:
        """Test resetting completion generator."""
        generator1 = get_completion_generator()
        reset_completion_generator()
        generator2 = get_completion_generator()
        # Should be different instances after reset
        assert generator1 is not generator2


class TestGenerateCompletionScript:
    """Test generate_completion_script function."""

    def test_generate_completion_script_bash(self) -> None:
        """Test generating completion script for bash."""
        script = generate_completion_script("bash")
        assert isinstance(script, str)
        assert len(script) > 0
        assert script == BASH_COMPLETION_TEMPLATE

    def test_generate_completion_script_zsh(self) -> None:
        """Test generating completion script for zsh."""
        script = generate_completion_script("zsh")
        assert isinstance(script, str)
        assert len(script) > 0
        assert script == ZSH_COMPLETION_TEMPLATE

    def test_generate_completion_script_default(self) -> None:
        """Test generating completion script with default shell (bash)."""
        script = generate_completion_script()
        assert isinstance(script, str)
        assert len(script) > 0
        assert script == BASH_COMPLETION_TEMPLATE

