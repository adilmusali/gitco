"""Unit tests for configuration management."""

import os
from pathlib import Path

import pytest
import yaml

from gitco.libs.config import (
    Config,
    ConfigManager,
    ConfigValidator,
    Repository,
    Settings,
    ValidationError,
)
from gitco.utils.exception import ConfigurationError


class TestConfigManager:
    """Test ConfigManager class."""

    def test_config_manager_initialization_default_path(self, tmp_path: Path):
        """Test ConfigManager initialization with default path."""
        manager = ConfigManager()
        assert manager is not None
        assert manager.config_path is not None
        assert "config.yml" in manager.config_path or "config.yaml" in manager.config_path

    def test_config_manager_initialization_custom_path(self, tmp_path: Path):
        """Test ConfigManager initialization with custom path."""
        config_path = tmp_path / "custom-config.yaml"
        manager = ConfigManager(str(config_path))
        assert manager.config_path == str(config_path)

    def test_create_default_config(self, config_manager: ConfigManager):
        """Test creating default configuration."""
        config = config_manager.create_default_config(force=True)
        assert config is not None
        assert isinstance(config, Config)
        assert config.settings is not None
        assert config.settings.llm_provider == "openai"

    def test_create_default_config_file_exists_no_force(self, config_manager: ConfigManager):
        """Test creating default config when file exists without force."""
        # Create config file first
        config_manager.create_default_config(force=True)

        # Try to create again without force
        with pytest.raises(FileExistsError):
            config_manager.create_default_config(force=False)

    def test_create_default_config_file_exists_with_force(self, config_manager: ConfigManager):
        """Test creating default config when file exists with force."""
        # Create config file first
        config_manager.create_default_config(force=True)

        # Create again with force should succeed
        config = config_manager.create_default_config(force=True)
        assert config is not None

    def test_load_config_valid_file(self, config_file: Path, tmp_path: Path):
        """Test loading valid configuration file."""
        manager = ConfigManager(str(config_file))
        config = manager.load_config()

        assert config is not None
        assert isinstance(config, Config)
        assert config.repositories is not None
        assert len(config.repositories) == 1
        assert config.repositories[0].name == "test-repo"

    def test_load_config_file_not_found(self, tmp_path: Path):
        """Test loading config when file doesn't exist."""
        config_path = tmp_path / "nonexistent-config.yaml"
        manager = ConfigManager(str(config_path))

        with pytest.raises(FileNotFoundError):
            manager.load_config()

    def test_load_config_invalid_yaml(self, tmp_path: Path):
        """Test loading config with invalid YAML."""
        config_path = tmp_path / "invalid-config.yaml"
        config_path.write_text("invalid: yaml: content: [unclosed")

        manager = ConfigManager(str(config_path))

        with pytest.raises(yaml.YAMLError):
            manager.load_config()

    def test_save_config(self, config_manager: ConfigManager, sample_config: dict):
        """Test saving configuration."""
        config = config_manager._parse_config(sample_config)
        config_manager.save_config(config)

        # Verify file was created
        assert Path(config_manager.config_path).exists()

        # Verify content
        loaded_config = config_manager.load_config()
        assert loaded_config.repositories is not None
        assert len(loaded_config.repositories) == 1

    def test_add_repository(self, config_manager: ConfigManager, sample_repository: Repository):
        """Test adding repository to configuration."""
        config = config_manager.create_default_config(force=True)
        config.repositories = []

        config_manager.config = config
        config_manager.add_repository(sample_repository)

        assert config.repositories is not None
        assert len(config.repositories) == 1
        assert config.repositories[0].name == sample_repository.name

    def test_add_repository_replaces_existing(self, config_manager: ConfigManager):
        """Test adding repository replaces existing one with same name."""
        repo1 = Repository(
            name="test-repo",
            fork="https://github.com/user/repo1",
            upstream="https://github.com/owner/repo1",
            local_path="~/code/repo1",
        )
        repo2 = Repository(
            name="test-repo",
            fork="https://github.com/user/repo2",
            upstream="https://github.com/owner/repo2",
            local_path="~/code/repo2",
        )

        config = config_manager.create_default_config(force=True)
        config.repositories = []

        config_manager.config = config
        config_manager.add_repository(repo1)
        config_manager.add_repository(repo2)

        assert len(config.repositories) == 1
        assert config.repositories[0].fork == repo2.fork

    def test_remove_repository_exists(self, config_manager: ConfigManager, sample_repository: Repository):
        """Test removing existing repository."""
        config = config_manager.create_default_config(force=True)
        config.repositories = [sample_repository]

        config_manager.config = config
        result = config_manager.remove_repository(sample_repository.name)

        assert result is True
        assert config.repositories == []

    def test_remove_repository_not_exists(self, config_manager: ConfigManager):
        """Test removing non-existent repository."""
        config = config_manager.create_default_config(force=True)
        config.repositories = []

        config_manager.config = config
        result = config_manager.remove_repository("nonexistent")

        assert result is False

    def test_get_repository_exists(self, config_manager: ConfigManager, sample_repository: Repository):
        """Test getting existing repository."""
        config = config_manager.create_default_config(force=True)
        config.repositories = [sample_repository]

        config_manager.config = config
        repo = config_manager.get_repository(sample_repository.name)

        assert repo is not None
        assert repo.name == sample_repository.name

    def test_get_repository_not_exists(self, config_manager: ConfigManager):
        """Test getting non-existent repository."""
        config = config_manager.create_default_config(force=True)
        config.repositories = []

        config_manager.config = config
        repo = config_manager.get_repository("nonexistent")

        assert repo is None

    def test_get_github_credentials(self, config_manager: ConfigManager, mock_env_vars):
        """Test getting GitHub credentials from environment."""
        config = config_manager.create_default_config(force=True)
        config.settings.github_token_env = "GITHUB_TOKEN"
        config_manager.config = config

        credentials = config_manager.get_github_credentials()

        assert "token" in credentials
        assert "base_url" in credentials
        assert credentials["use_git_auth"] is True

    def test_parse_config_valid(self, config_manager: ConfigManager, sample_config: dict):
        """Test parsing valid configuration."""
        config = config_manager._parse_config(sample_config)

        assert isinstance(config, Config)
        assert config.repositories is not None
        assert len(config.repositories) == 1
        assert config.settings.llm_provider == "openai"

    def test_parse_config_minimal(self, config_manager: ConfigManager, minimal_config: dict):
        """Test parsing minimal configuration."""
        config = config_manager._parse_config(minimal_config)

        assert isinstance(config, Config)
        assert config.repositories == []
        assert config.settings.llm_provider == "openai"

    def test_serialize_config(self, config_manager: ConfigManager, sample_config_object: Config):
        """Test serializing configuration to dictionary."""
        data = config_manager._serialize_config(sample_config_object)

        assert "repositories" in data
        assert "settings" in data
        assert len(data["repositories"]) == 1
        assert data["repositories"][0]["name"] == "test-repo"
        assert data["settings"]["llm_provider"] == "openai"

    def test_validate_config_valid(self, config_manager: ConfigManager, sample_config_object: Config):
        """Test validating valid configuration."""
        errors = config_manager.validate_config(sample_config_object)

        assert isinstance(errors, list)
        # Valid config should have no errors
        assert len(errors) == 0

    def test_get_validation_report(self, config_manager: ConfigManager, sample_config_object: Config):
        """Test getting detailed validation report."""
        report = config_manager.get_validation_report(sample_config_object)

        assert "errors" in report
        assert "warnings" in report
        assert isinstance(report["errors"], list)
        assert isinstance(report["warnings"], list)


class TestConfigValidator:
    """Test ConfigValidator class."""

    def test_validator_initialization(self):
        """Test ConfigValidator initialization."""
        validator = ConfigValidator()
        assert validator is not None
        assert validator.errors == []
        assert validator.warnings == []

    def test_validate_config_valid(self, sample_config_object: Config):
        """Test validating valid configuration."""
        validator = ConfigValidator()
        result = validator.validate_config(sample_config_object)

        assert "errors" in result
        assert "warnings" in result
        assert len(result["errors"]) == 0

    def test_validate_config_invalid_repository_name(self):
        """Test validation with invalid repository name."""
        config = Config(
            repositories=[
                Repository(
                    name="",  # Invalid: empty name
                    fork="https://github.com/user/repo",
                    upstream="https://github.com/owner/repo",
                    local_path="~/code/repo",
                )
            ]
        )

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0
        assert any("name" in str(error).lower() for error in result["errors"])

    def test_validate_config_invalid_fork_url(self):
        """Test validation with invalid fork URL."""
        config = Config(
            repositories=[
                Repository(
                    name="test-repo",
                    fork="not-a-valid-url",  # Invalid URL
                    upstream="https://github.com/owner/repo",
                    local_path="~/code/repo",
                )
            ]
        )

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0
        assert any("fork" in str(error).lower() for error in result["errors"])

    def test_validate_config_invalid_upstream_url(self):
        """Test validation with invalid upstream URL."""
        config = Config(
            repositories=[
                Repository(
                    name="test-repo",
                    fork="https://github.com/user/repo",
                    upstream="",  # Invalid: empty
                    local_path="~/code/repo",
                )
            ]
        )

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0
        assert any("upstream" in str(error).lower() for error in result["errors"])

    def test_validate_config_duplicate_repository_names(self):
        """Test validation with duplicate repository names."""
        config = Config(
            repositories=[
                Repository(
                    name="test-repo",
                    fork="https://github.com/user/repo1",
                    upstream="https://github.com/owner/repo1",
                    local_path="~/code/repo1",
                ),
                Repository(
                    name="test-repo",  # Duplicate name
                    fork="https://github.com/user/repo2",
                    upstream="https://github.com/owner/repo2",
                    local_path="~/code/repo2",
                ),
            ]
        )

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0
        assert any("duplicate" in str(error).lower() for error in result["errors"])

    def test_validate_config_invalid_llm_provider(self):
        """Test validation with invalid LLM provider."""
        settings = Settings(llm_provider="invalid-provider")
        config = Config(settings=settings)

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0
        assert any("llm_provider" in str(error).lower() for error in result["errors"])

    def test_validate_config_invalid_max_repos_per_batch(self):
        """Test validation with invalid max_repos_per_batch."""
        settings = Settings(max_repos_per_batch=0)  # Invalid: too low
        config = Config(settings=settings)

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0
        assert any("max_repos_per_batch" in str(error).lower() for error in result["errors"])

    def test_validate_config_high_max_repos_per_batch_warning(self):
        """Test validation with very high max_repos_per_batch generates warning."""
        settings = Settings(max_repos_per_batch=200)  # Very high
        config = Config(settings=settings)

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["warnings"]) > 0
        assert any("max_repos_per_batch" in str(warning).lower() for warning in result["warnings"])

    def test_validate_config_invalid_git_timeout(self):
        """Test validation with invalid git_timeout."""
        settings = Settings(git_timeout=10)  # Invalid: too low
        config = Config(settings=settings)

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0
        assert any("git_timeout" in str(error).lower() for error in result["errors"])

    def test_validate_config_invalid_log_level(self):
        """Test validation with invalid log level."""
        settings = Settings(log_level="INVALID")
        config = Config(settings=settings)

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0
        assert any("log_level" in str(error).lower() for error in result["errors"])

    def test_validate_config_invalid_github_api_url(self):
        """Test validation with invalid GitHub API URL."""
        settings = Settings(github_api_url="not-a-url")
        config = Config(settings=settings)

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0
        assert any("github_api_url" in str(error).lower() for error in result["errors"])

    def test_validate_config_invalid_skills(self):
        """Test validation with invalid skills."""
        config = Config(
            repositories=[
                Repository(
                    name="test-repo",
                    fork="https://github.com/user/repo",
                    upstream="https://github.com/owner/repo",
                    local_path="~/code/repo",
                    skills=["", "valid-skill", "invalid skill"],  # Empty and invalid format
                )
            ]
        )

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0
        assert any("skill" in str(error).lower() for error in result["errors"])

    def test_validate_config_no_repositories_warning(self):
        """Test validation with no repositories generates warning."""
        config = Config(repositories=[])

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["warnings"]) > 0
        assert any("repositories" in str(warning).lower() for warning in result["warnings"])

    def test_validate_config_relative_path_warning(self, tmp_path: Path):
        """Test validation with relative path generates warning."""
        config = Config(
            repositories=[
                Repository(
                    name="test-repo",
                    fork="https://github.com/user/repo",
                    upstream="https://github.com/owner/repo",
                    local_path="relative/path",  # Relative path
                )
            ]
        )

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["warnings"]) > 0
        assert any("local_path" in str(warning).lower() for warning in result["warnings"])

    def test_validate_repository_url_github_format(self):
        """Test validation of GitHub URL format."""
        config = Config(
            repositories=[
                Repository(
                    name="test-repo",
                    fork="https://github.com/user/repo",
                    upstream="https://github.com/owner/repo",
                    local_path="~/code/repo",
                )
            ]
        )

        validator = ConfigValidator()
        result = validator.validate_config(config)

        # Valid GitHub URLs should pass
        assert len(result["errors"]) == 0

    def test_validate_repository_url_invalid_github_format(self):
        """Test validation of invalid GitHub URL format."""
        config = Config(
            repositories=[
                Repository(
                    name="test-repo",
                    fork="https://github.com/user",  # Missing repo name
                    upstream="https://github.com/owner/repo",
                    local_path="~/code/repo",
                )
            ]
        )

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0

    def test_validate_sync_frequency_format(self):
        """Test validation of sync frequency format."""
        config = Config(
            repositories=[
                Repository(
                    name="test-repo",
                    fork="https://github.com/user/repo",
                    upstream="https://github.com/owner/repo",
                    local_path="~/code/repo",
                    sync_frequency="invalid-format",  # Invalid cron format
                )
            ]
        )

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["errors"]) > 0
        assert any("sync_frequency" in str(error).lower() for error in result["errors"])

    def test_validate_language_warning(self):
        """Test validation with unrecognized language generates warning."""
        config = Config(
            repositories=[
                Repository(
                    name="test-repo",
                    fork="https://github.com/user/repo",
                    upstream="https://github.com/owner/repo",
                    local_path="~/code/repo",
                    language="unknown-language",
                )
            ]
        )

        validator = ConfigValidator()
        result = validator.validate_config(config)

        assert len(result["warnings"]) > 0
        assert any("language" in str(warning).lower() for warning in result["warnings"])

    def test_validate_cross_references_default_path(self, tmp_path: Path):
        """Test validation of cross-references like default path."""
        settings = Settings(default_path=str(tmp_path / "nonexistent"))
        config = Config(settings=settings)

        validator = ConfigValidator()
        result = validator.validate_config(config)

        # Should generate warning about non-existent path
        assert len(result["warnings"]) > 0
        assert any("default_path" in str(warning).lower() for warning in result["warnings"])


class TestRepository:
    """Test Repository dataclass."""

    def test_repository_creation(self):
        """Test Repository creation."""
        repo = Repository(
            name="test-repo",
            fork="https://github.com/user/repo",
            upstream="https://github.com/owner/repo",
            local_path="~/code/repo",
        )

        assert repo.name == "test-repo"
        assert repo.fork == "https://github.com/user/repo"
        assert repo.upstream == "https://github.com/owner/repo"
        assert repo.local_path == "~/code/repo"
        assert repo.analysis_enabled is True  # Default value

    def test_repository_with_skills(self):
        """Test Repository with skills."""
        repo = Repository(
            name="test-repo",
            fork="https://github.com/user/repo",
            upstream="https://github.com/owner/repo",
            local_path="~/code/repo",
            skills=["python", "testing"],
        )

        assert repo.skills == ["python", "testing"]


class TestSettings:
    """Test Settings dataclass."""

    def test_settings_defaults(self):
        """Test Settings default values."""
        settings = Settings()

        assert settings.llm_provider == "openai"
        assert settings.default_path == "~/code"
        assert settings.analysis_enabled is True
        assert settings.max_repos_per_batch == 10
        assert settings.git_timeout == 300

    def test_settings_custom_values(self):
        """Test Settings with custom values."""
        settings = Settings(
            llm_provider="openai",
            default_path="~/custom",
            max_repos_per_batch=20,
            git_timeout=600,
        )

        assert settings.llm_provider == "openai"
        assert settings.default_path == "~/custom"
        assert settings.max_repos_per_batch == 20
        assert settings.git_timeout == 600


class TestValidationError:
    """Test ValidationError dataclass."""

    def test_validation_error_creation(self):
        """Test ValidationError creation."""
        error = ValidationError(
            field="test.field",
            message="Test error message",
            severity="error",
            suggestion="Fix this",
        )

        assert error.field == "test.field"
        assert error.message == "Test error message"
        assert error.severity == "error"
        assert error.suggestion == "Fix this"

    def test_validation_error_string_representation(self):
        """Test ValidationError string representation."""
        error = ValidationError(
            field="test.field",
            message="Test error message",
            suggestion="Fix this",
        )

        error_str = str(error)
        assert "test.field" in error_str
        assert "Test error message" in error_str
        assert "Fix this" in error_str

    def test_validation_error_without_suggestion(self):
        """Test ValidationError without suggestion."""
        error = ValidationError(field="test.field", message="Test error message")

        error_str = str(error)
        assert "test.field" in error_str
        assert "Test error message" in error_str

