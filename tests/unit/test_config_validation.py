"""Unit tests for configuration validation logic."""

import pytest

from gitco.libs.config import Config, ConfigValidator, Repository, Settings


class TestConfigValidationLogic:
    """Test configuration validation logic in detail."""

    def test_validate_settings_llm_provider(self):
        """Test LLM provider validation."""
        validator = ConfigValidator()

        # Valid provider
        settings = Settings(llm_provider="openai")
        validator._validate_settings(settings)
        assert len(validator.errors) == 0

        # Invalid provider
        validator.errors = []
        settings = Settings(llm_provider="invalid")
        validator._validate_settings(settings)
        assert len(validator.errors) > 0

    def test_validate_settings_numeric_ranges(self):
        """Test numeric settings validation ranges."""
        validator = ConfigValidator()

        # Valid max_repos_per_batch
        settings = Settings(max_repos_per_batch=10)
        validator._validate_settings(settings)
        assert len(validator.errors) == 0

        # Too low
        validator.errors = []
        settings = Settings(max_repos_per_batch=0)
        validator._validate_settings(settings)
        assert len(validator.errors) > 0

        # Very high (should generate warning)
        validator.errors = []
        validator.warnings = []
        settings = Settings(max_repos_per_batch=200)
        validator._validate_settings(settings)
        assert len(validator.warnings) > 0

    def test_validate_repository_url_formats(self):
        """Test repository URL format validation."""
        validator = ConfigValidator()

        # Valid HTTPS URL
        validator.errors = []
        validator._validate_repository_url(
            "https://github.com/owner/repo", "test.field", "upstream"
        )
        assert len(validator.errors) == 0

        # Invalid URL (no scheme)
        validator.errors = []
        validator._validate_repository_url("github.com/owner/repo", "test.field", "upstream")
        assert len(validator.errors) > 0

        # Invalid GitHub format
        validator.errors = []
        validator._validate_repository_url(
            "https://github.com/owner", "test.field", "upstream"
        )
        assert len(validator.errors) > 0

    def test_validate_local_path(self, tmp_path):
        """Test local path validation."""
        validator = ConfigValidator()

        # Valid absolute path
        validator.warnings = []
        validator.errors = []
        validator._validate_local_path(str(tmp_path), "test.field")
        # Should not generate errors for valid path

        # Relative path (should generate warning)
        validator.warnings = []
        validator._validate_local_path("relative/path", "test.field")
        assert len(validator.warnings) > 0

        # Path with ~ (should be OK)
        validator.warnings = []
        validator._validate_local_path("~/code/repo", "test.field")
        # Should not generate warnings for ~ paths

    def test_validate_skills(self):
        """Test skills validation."""
        validator = ConfigValidator()

        # Valid skills
        validator.errors = []
        validator._validate_skills(["python", "testing", "web"], "test.field")
        assert len(validator.errors) == 0

        # Empty skill
        validator.errors = []
        validator._validate_skills(["python", "", "testing"], "test.field")
        assert len(validator.errors) > 0

        # Invalid format (spaces)
        validator.errors = []
        validator._validate_skills(["python", "invalid skill"], "test.field")
        assert len(validator.errors) > 0

        # Invalid format (special chars)
        validator.errors = []
        validator._validate_skills(["python", "skill@name"], "test.field")
        assert len(validator.errors) > 0

    def test_validate_sync_frequency(self):
        """Test sync frequency validation."""
        validator = ConfigValidator()

        # Valid cron format
        validator.errors = []
        validator._validate_sync_frequency("0 2 * * *", "test.field")
        assert len(validator.errors) == 0

        # Invalid format
        validator.errors = []
        validator._validate_sync_frequency("invalid", "test.field")
        assert len(validator.errors) > 0

        # Invalid format (too few fields)
        validator.errors = []
        validator._validate_sync_frequency("0 2 *", "test.field")
        assert len(validator.errors) > 0

    def test_validate_language(self):
        """Test language validation."""
        validator = ConfigValidator()

        # Valid language
        validator.warnings = []
        validator._validate_language("python", "test.field")
        assert len(validator.warnings) == 0

        # Unrecognized language (should generate warning)
        validator.warnings = []
        validator._validate_language("unknown-lang", "test.field")
        assert len(validator.warnings) > 0

    def test_validate_github_settings(self):
        """Test GitHub settings validation."""
        validator = ConfigValidator()

        # Valid GitHub API URL
        validator.errors = []
        settings = Settings(github_api_url="https://api.github.com")
        validator._validate_github_settings(settings)
        assert len(validator.errors) == 0

        # Invalid URL
        validator.errors = []
        settings = Settings(github_api_url="not-a-url")
        validator._validate_github_settings(settings)
        assert len(validator.errors) > 0

        # Invalid timeout
        validator.errors = []
        settings = Settings(github_timeout=2)  # Too low
        validator._validate_github_settings(settings)
        assert len(validator.errors) > 0

        # Invalid retries
        validator.errors = []
        settings = Settings(github_max_retries=0)  # Too low
        validator._validate_github_settings(settings)
        assert len(validator.errors) > 0

    def test_validate_cross_references(self, tmp_path):
        """Test cross-reference validation."""
        validator = ConfigValidator()

        # Valid default path
        validator.warnings = []
        config = Config(settings=Settings(default_path=str(tmp_path)))
        validator._validate_cross_references(config)
        assert len(validator.warnings) == 0

        # Non-existent default path
        validator.warnings = []
        config = Config(settings=Settings(default_path=str(tmp_path / "nonexistent")))
        validator._validate_cross_references(config)
        assert len(validator.warnings) > 0

    def test_validate_repository_complete(self):
        """Test complete repository validation."""
        validator = ConfigValidator()

        # Valid repository
        validator.errors = []
        validator.warnings = []
        repo = Repository(
            name="test-repo",
            fork="https://github.com/user/repo",
            upstream="https://github.com/owner/repo",
            local_path="~/code/repo",
            skills=["python"],
        )
        validator._validate_repository(repo, 0)
        assert len(validator.errors) == 0

        # Repository with multiple issues
        validator.errors = []
        validator.warnings = []
        repo = Repository(
            name="",  # Invalid name
            fork="invalid-url",  # Invalid URL
            upstream="",  # Invalid upstream
            local_path="relative/path",  # Warning: relative path
            skills=["", "invalid skill"],  # Invalid skills
        )
        validator._validate_repository(repo, 0)
        assert len(validator.errors) > 0

    def test_validate_repositories_list(self):
        """Test repositories list validation."""
        validator = ConfigValidator()

        # Empty list (should generate warning)
        validator.warnings = []
        validator._validate_repositories([])
        assert len(validator.warnings) > 0

        # Valid repositories
        validator.errors = []
        validator.warnings = []
        repos = [
            Repository(
                name="repo1",
                fork="https://github.com/user/repo1",
                upstream="https://github.com/owner/repo1",
                local_path="~/code/repo1",
            ),
            Repository(
                name="repo2",
                fork="https://github.com/user/repo2",
                upstream="https://github.com/owner/repo2",
                local_path="~/code/repo2",
            ),
        ]
        validator._validate_repositories(repos)
        assert len(validator.errors) == 0

        # Duplicate names
        validator.errors = []
        repos = [
            Repository(
                name="repo",
                fork="https://github.com/user/repo1",
                upstream="https://github.com/owner/repo1",
                local_path="~/code/repo1",
            ),
            Repository(
                name="repo",  # Duplicate
                fork="https://github.com/user/repo2",
                upstream="https://github.com/owner/repo2",
                local_path="~/code/repo2",
            ),
        ]
        validator._validate_repositories(repos)
        assert len(validator.errors) > 0

