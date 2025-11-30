"""Shared pytest fixtures and configuration for GitCo tests."""

import os
from pathlib import Path
from typing import Any, Generator

import pytest
from click.testing import CliRunner

from gitco.libs.config import Config, ConfigManager, Repository, Settings
from tests.helpers.git_helpers import create_test_git_repo


@pytest.fixture
def temp_config_dir(tmp_path: Path) -> Path:
    """Temporary directory for test configurations."""
    config_dir = tmp_path / ".gitco"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


@pytest.fixture
def sample_config() -> dict[str, Any]:
    """Sample valid configuration."""
    return {
        "repositories": [
            {
                "name": "test-repo",
                "fork": "https://github.com/user/test-repo",
                "upstream": "https://github.com/owner/test-repo",
                "local_path": "~/code/test-repo",
                "skills": ["python", "testing"],
                "analysis_enabled": True,
            }
        ],
        "settings": {
            "llm_provider": "openai",
            "default_path": "~/code",
            "analysis_enabled": True,
            "max_repos_per_batch": 10,
            "git_timeout": 300,
            "rate_limit_delay": 1.0,
            "log_level": "INFO",
            "github_api_url": "https://api.github.com",
            "github_timeout": 30,
            "github_max_retries": 3,
            "github_use_git_auth": True,
            "max_tokens_per_request": 4000,
        },
    }


@pytest.fixture
def minimal_config() -> dict[str, Any]:
    """Minimal valid configuration."""
    return {
        "repositories": [],
        "settings": {
            "llm_provider": "openai",
            "default_path": "~/code",
        },
    }


@pytest.fixture
def invalid_config() -> dict[str, Any]:
    """Invalid configuration for testing error handling."""
    return {
        "repositories": [
            {
                "name": "",  # Invalid: empty name
                "fork": "not-a-url",  # Invalid: not a valid URL
                "upstream": "",  # Invalid: empty
                "local_path": "/nonexistent/path",  # Invalid: path doesn't exist
            }
        ],
        "settings": {
            "llm_provider": "invalid-provider",  # Invalid: not supported
            "max_repos_per_batch": -1,  # Invalid: negative value
            "git_timeout": 10,  # Invalid: too low
        },
    }


@pytest.fixture
def config_file(tmp_path: Path, sample_config: dict[str, Any]) -> Path:
    """Create a temporary config file with sample data."""
    import yaml

    config_path = tmp_path / "config.yaml"
    with open(config_path, "w") as f:
        yaml.dump(sample_config, f)
    return config_path


@pytest.fixture
def config_manager(temp_config_dir: Path) -> ConfigManager:
    """Create a ConfigManager instance with temporary config directory."""
    config_path = temp_config_dir / "config.yaml"
    return ConfigManager(str(config_path))


@pytest.fixture
def cli_runner() -> CliRunner:
    """Click CLI runner for testing commands."""
    return CliRunner()


@pytest.fixture
def mock_env_vars(mocker: Any) -> Generator[None, None, None]:
    """Mock environment variables."""
    env_vars = {
        "OPENAI_API_KEY": "test-key-12345",
        "GITHUB_TOKEN": "ghp_test_token",
        "HOME": str(Path.home()),
    }
    mocker.patch.dict(os.environ, env_vars, clear=False)
    yield
    # Cleanup handled by mocker


@pytest.fixture(autouse=True)
def reset_logging(mocker: Any) -> None:
    """Reset logging state between tests."""
    # Mock logging to avoid output during tests
    mocker.patch("gitco.utils.common.get_logger")


@pytest.fixture
def sample_repository() -> Repository:
    """Create a sample Repository object."""
    return Repository(
        name="test-repo",
        fork="https://github.com/user/test-repo",
        upstream="https://github.com/owner/test-repo",
        local_path="~/code/test-repo",
        skills=["python", "testing"],
        analysis_enabled=True,
    )


@pytest.fixture
def sample_settings() -> Settings:
    """Create a sample Settings object."""
    return Settings(
        llm_provider="openai",
        default_path="~/code",
        analysis_enabled=True,
        max_repos_per_batch=10,
        git_timeout=300,
        rate_limit_delay=1.0,
        log_level="INFO",
    )


@pytest.fixture
def sample_config_object(sample_repository: Repository, sample_settings: Settings) -> Config:
    """Create a sample Config object."""
    return Config(repositories=[sample_repository], settings=sample_settings)


@pytest.fixture
def test_git_repo(tmp_path: Path) -> Path:
    """Create a test Git repository for testing."""
    repo_path = tmp_path / "test-repo"
    return create_test_git_repo(repo_path, initial_commit=True)


@pytest.fixture
def test_git_repo_with_remotes(tmp_path: Path) -> Path:
    """Create a test Git repository with upstream and origin remotes."""
    from tests.helpers.git_helpers import setup_upstream_remote
    
    repo_path = tmp_path / "test-repo"
    repo_path = create_test_git_repo(repo_path, initial_commit=True)
    setup_upstream_remote(
        repo_path,
        "https://github.com/owner/repo.git",
        fork_url="https://github.com/user/repo.git",
    )
    return repo_path

