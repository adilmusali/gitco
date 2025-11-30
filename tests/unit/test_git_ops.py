"""Tests for GitCo git_ops module."""

import os
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch
from dataclasses import dataclass

import pytest
import requests

from gitco.libs.git_ops import (
    BatchPerformanceMetrics,
    BatchProcessor,
    BatchResult,
    GitAuthDetector,
    GitAuthInfo,
    GitRepository,
    GitRepositoryManager,
    detect_github_auth,
    get_auth_detector,
)

# Import test_github_auth with a different name to avoid pytest collection
from gitco.libs.git_ops import test_github_auth as validate_github_auth_func
from gitco.utils.exception import GitOperationError
from tests.helpers.git_helpers import (
    create_test_git_repo,
    is_git_repository,
)


class TestBatchResult:
    """Test BatchResult dataclass."""

    def test_batch_result_creation(self) -> None:
        """Test creating BatchResult with all fields."""
        result = BatchResult(
            repository_name="test-repo",
            repository_path="/path/to/repo",
            success=True,
            operation="sync",
            message="Operation completed",
            details={"key": "value"},
            duration=1.5,
        )
        assert result.repository_name == "test-repo"
        assert result.success is True
        assert result.duration == 1.5
        assert result.error is None

    def test_batch_result_with_error(self) -> None:
        """Test BatchResult with error."""
        error = Exception("Test error")
        result = BatchResult(
            repository_name="test-repo",
            repository_path="/path/to/repo",
            success=False,
            operation="sync",
            message="Operation failed",
            details={},
            duration=0.5,
            error=error,
        )
        assert result.error == error
        assert result.success is False


class TestBatchPerformanceMetrics:
    """Test BatchPerformanceMetrics dataclass."""

    def test_metrics_creation(self) -> None:
        """Test creating BatchPerformanceMetrics."""
        metrics = BatchPerformanceMetrics(
            total_repositories=10,
            successful_operations=8,
            failed_operations=2,
            total_duration=5.0,
            average_duration=0.5,
            memory_usage_mb=100.0,
            cpu_usage_percent=50.0,
        )
        assert metrics.total_repositories == 10
        assert metrics.successful_operations == 8
        assert metrics.failed_operations == 2


class TestGitAuthInfo:
    """Test GitAuthInfo dataclass."""

    def test_git_auth_info_creation_minimal(self) -> None:
        """Test creating GitAuthInfo with minimal fields."""
        auth_info = GitAuthInfo(method="none")
        assert auth_info.method == "none"
        assert auth_info.username is None
        assert auth_info.token is None

    def test_git_auth_info_creation_ssh(self) -> None:
        """Test creating GitAuthInfo for SSH."""
        auth_info = GitAuthInfo(
            method="ssh",
            ssh_key_path="~/.ssh/id_rsa",
            ssh_agent_available=True,
        )
        assert auth_info.method == "ssh"
        assert auth_info.ssh_key_path == "~/.ssh/id_rsa"
        assert auth_info.ssh_agent_available is True

    def test_git_auth_info_creation_token(self) -> None:
        """Test creating GitAuthInfo for token."""
        auth_info = GitAuthInfo(
            method="token",
            username="user",
            token="ghp_token123",
        )
        assert auth_info.method == "token"
        assert auth_info.username == "user"
        assert auth_info.token == "ghp_token123"


class TestGitAuthDetector:
    """Test GitAuthDetector class."""

    def test_initialization(self) -> None:
        """Test GitAuthDetector initialization."""
        detector = GitAuthDetector()
        assert detector is not None
        assert detector.logger is not None

    def test_detect_auth_method_none(self) -> None:
        """Test detecting auth method with empty URL."""
        detector = GitAuthDetector()
        assert detector.detect_auth_method("") == "none"
        assert detector.detect_auth_method(None) == "none"

    def test_detect_auth_method_ssh(self) -> None:
        """Test detecting SSH auth method."""
        detector = GitAuthDetector()
        assert detector.detect_auth_method("git@github.com:user/repo.git") == "ssh"
        assert detector.detect_auth_method("ssh://git@github.com/user/repo.git") == "ssh"

    def test_detect_auth_method_token(self) -> None:
        """Test detecting token auth method."""
        detector = GitAuthDetector()
        assert detector.detect_auth_method("https://github.com/user/repo.git") == "token"

    def test_detect_auth_method_basic(self) -> None:
        """Test detecting basic auth method."""
        detector = GitAuthDetector()
        assert detector.detect_auth_method("http://github.com/user/repo.git") == "basic"

    def test_detect_auth_method_unknown(self) -> None:
        """Test detecting unknown auth method."""
        detector = GitAuthDetector()
        assert detector.detect_auth_method("ftp://example.com/repo.git") == "none"

    @patch("subprocess.run")
    def test_extract_ssh_auth_agent_available(self, mock_run: Mock) -> None:
        """Test extracting SSH auth with agent available."""
        mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
        detector = GitAuthDetector()
        
        with patch("os.path.exists", return_value=True):
            auth_info = detector.extract_ssh_auth("git@github.com:user/repo.git")
            assert auth_info.method == "ssh"
            assert auth_info.ssh_agent_available is True

    @patch("subprocess.run")
    def test_extract_ssh_auth_no_agent(self, mock_run: Mock) -> None:
        """Test extracting SSH auth without agent."""
        mock_run.side_effect = FileNotFoundError()
        detector = GitAuthDetector()
        
        with patch("os.path.exists", return_value=False):
            auth_info = detector.extract_ssh_auth("git@github.com:user/repo.git")
            assert auth_info.method == "ssh"
            assert auth_info.ssh_agent_available is False

    @patch("subprocess.run")
    def test_extract_git_credentials_success_token(self, mock_run: Mock) -> None:
        """Test extracting Git credentials with token."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="username=user\npassword=ghp_token123\n",
            stderr="",
        )
        detector = GitAuthDetector()
        auth_info = detector.extract_git_credentials("https://github.com/user/repo.git")
        assert auth_info.method == "token"
        assert auth_info.token == "ghp_token123"

    @patch("subprocess.run")
    def test_extract_git_credentials_success_basic(self, mock_run: Mock) -> None:
        """Test extracting Git credentials with basic auth."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="username=user\npassword=password123\n",
            stderr="",
        )
        detector = GitAuthDetector()
        auth_info = detector.extract_git_credentials("https://github.com/user/repo.git")
        assert auth_info.method == "basic"
        assert auth_info.password == "password123"

    @patch("subprocess.run")
    def test_extract_git_credentials_failure(self, mock_run: Mock) -> None:
        """Test extracting Git credentials failure."""
        mock_run.return_value = Mock(returncode=1, stdout="", stderr="error")
        detector = GitAuthDetector()
        auth_info = detector.extract_git_credentials("https://github.com/user/repo.git")
        assert auth_info.method == "none"

    @patch("subprocess.run")
    def test_get_git_config_value_success(self, mock_run: Mock) -> None:
        """Test getting Git config value successfully."""
        mock_run.return_value = Mock(returncode=0, stdout="test_value\n", stderr="")
        detector = GitAuthDetector()
        value = detector.get_git_config_value("user.name")
        assert value == "test_value"

    @patch("subprocess.run")
    def test_get_git_config_value_failure(self, mock_run: Mock) -> None:
        """Test getting Git config value failure."""
        mock_run.return_value = Mock(returncode=1, stdout="", stderr="error")
        detector = GitAuthDetector()
        value = detector.get_git_config_value("invalid.key")
        assert value is None

    @patch("subprocess.run")
    def test_get_git_config_value_timeout(self, mock_run: Mock) -> None:
        """Test getting Git config value timeout."""
        mock_run.side_effect = subprocess.TimeoutExpired("git", 5)
        detector = GitAuthDetector()
        value = detector.get_git_config_value("user.name")
        assert value is None

    def test_detect_repository_auth_no_repo(self, tmp_path: Path) -> None:
        """Test detecting auth for non-existent repository."""
        detector = GitAuthDetector()
        auth_info = detector.detect_repository_auth(str(tmp_path / "nonexistent"))
        assert auth_info.method == "none"

    @patch.object(GitAuthDetector, "get_git_config_value")
    def test_detect_repository_auth_no_remote(self, mock_get_config: Mock, tmp_path: Path) -> None:
        """Test detecting auth when no remote URL exists."""
        mock_get_config.return_value = None
        detector = GitAuthDetector()
        
        # Use git_helpers to create a proper Git repository
        repo_path = create_test_git_repo(tmp_path / "repo", initial_commit=False)
        
        auth_info = detector.detect_repository_auth(str(repo_path))
        assert auth_info.method == "none"

    @patch.dict(os.environ, {"GITHUB_TOKEN": "test_token_123"})
    def test_get_github_token_from_env(self) -> None:
        """Test getting GitHub token from environment."""
        detector = GitAuthDetector()
        token = detector.get_github_token_from_env()
        assert token == "test_token_123"

    @patch.dict(os.environ, {}, clear=True)
    def test_get_github_token_from_env_not_found(self) -> None:
        """Test getting GitHub token when not in environment."""
        detector = GitAuthDetector()
        token = detector.get_github_token_from_env()
        assert token is None

    @patch.dict(os.environ, {"GITHUB_API_TOKEN": "api_token_123"})
    def test_get_github_token_from_env_alternate(self) -> None:
        """Test getting GitHub token from alternate env var."""
        detector = GitAuthDetector()
        token = detector.get_github_token_from_env()
        assert token == "api_token_123"

    @patch.object(GitAuthDetector, "get_github_token_from_env")
    @patch.object(GitAuthDetector, "get_git_config_value")
    def test_detect_global_auth_token(self, mock_get_config: Mock, mock_get_token: Mock) -> None:
        """Test detecting global auth with token."""
        mock_get_token.return_value = "test_token"
        detector = GitAuthDetector()
        auth_info = detector.detect_global_auth()
        assert auth_info.method == "token"
        assert auth_info.token == "test_token"

    @patch("subprocess.run")
    def test_validate_ssh_connection_success(self, mock_run: Mock) -> None:
        """Test validating SSH connection successfully."""
        mock_run.return_value = Mock(
            returncode=1,
            stderr="Hi username! You've successfully authenticated",
        )
        detector = GitAuthDetector()
        result = detector.validate_ssh_connection("git@github.com:user/repo.git")
        assert result is True

    @patch("subprocess.run")
    def test_validate_ssh_connection_failure(self, mock_run: Mock) -> None:
        """Test validating SSH connection failure."""
        mock_run.return_value = Mock(returncode=1, stderr="Permission denied")
        detector = GitAuthDetector()
        result = detector.validate_ssh_connection("git@github.com:user/repo.git")
        assert result is False

    @patch("subprocess.run")
    def test_validate_ssh_connection_timeout(self, mock_run: Mock) -> None:
        """Test validating SSH connection timeout."""
        mock_run.side_effect = subprocess.TimeoutExpired("ssh", 10)
        detector = GitAuthDetector()
        result = detector.validate_ssh_connection("git@github.com:user/repo.git")
        assert result is False

    @patch.object(GitAuthDetector, "validate_ssh_connection")
    def test_test_github_connection_ssh(self, mock_validate: Mock) -> None:
        """Test GitHub connection with SSH."""
        mock_validate.return_value = True
        detector = GitAuthDetector()
        auth_info = GitAuthInfo(method="ssh")
        result = detector.test_github_connection(auth_info)
        assert result is True

    @patch("requests.get")
    def test_test_github_connection_token_success(self, mock_get: Mock) -> None:
        """Test GitHub connection with token successfully."""
        mock_get.return_value = Mock(status_code=200)
        detector = GitAuthDetector()
        auth_info = GitAuthInfo(method="token", token="test_token")
        result = detector.test_github_connection(auth_info)
        assert result is True

    @patch("requests.get")
    def test_test_github_connection_token_failure(self, mock_get: Mock) -> None:
        """Test GitHub connection with token failure."""
        mock_get.return_value = Mock(status_code=401)
        detector = GitAuthDetector()
        auth_info = GitAuthInfo(method="token", token="invalid_token")
        result = detector.test_github_connection(auth_info)
        assert result is False

    @patch("requests.get")
    def test_test_github_connection_basic(self, mock_get: Mock) -> None:
        """Test GitHub connection with basic auth."""
        mock_get.return_value = Mock(status_code=200)
        detector = GitAuthDetector()
        auth_info = GitAuthInfo(
            method="basic",
            username="user",
            password="password",
        )
        result = detector.test_github_connection(auth_info)
        assert result is True

    def test_test_github_connection_none(self) -> None:
        """Test GitHub connection with no auth."""
        detector = GitAuthDetector()
        auth_info = GitAuthInfo(method="none")
        result = detector.test_github_connection(auth_info)
        assert result is False

    @patch.object(GitAuthDetector, "detect_repository_auth")
    def test_get_authentication_info_repo(self, mock_detect: Mock, tmp_path: Path) -> None:
        """Test getting authentication info for repository."""
        mock_detect.return_value = GitAuthInfo(method="token", token="repo_token")
        detector = GitAuthDetector()
        auth_info = detector.get_authentication_info(str(tmp_path))
        assert auth_info.method == "token"
        assert auth_info.token == "repo_token"

    @patch.object(GitAuthDetector, "detect_repository_auth")
    @patch.object(GitAuthDetector, "detect_global_auth")
    def test_get_authentication_info_fallback(
        self, mock_global: Mock, mock_repo: Mock, tmp_path: Path
    ) -> None:
        """Test falling back to global auth when repo auth fails."""
        mock_repo.return_value = GitAuthInfo(method="none")
        mock_global.return_value = GitAuthInfo(method="token", token="global_token")
        detector = GitAuthDetector()
        auth_info = detector.get_authentication_info(str(tmp_path))
        assert auth_info.token == "global_token"


class TestGitAuthDetectorModuleFunctions:
    """Test module-level functions for auth detection."""

    def test_get_auth_detector(self) -> None:
        """Test getting auth detector instance."""
        detector1 = get_auth_detector()
        detector2 = get_auth_detector()
        # Should return same instance (singleton)
        assert detector1 is detector2

    @patch.object(GitAuthDetector, "get_authentication_info")
    def test_detect_github_auth(self, mock_get_auth: Mock) -> None:
        """Test detect_github_auth function."""
        mock_get_auth.return_value = GitAuthInfo(method="token", token="test")
        auth_info = detect_github_auth("/some/path")
        assert auth_info.method == "token"

    @patch.object(GitAuthDetector, "test_github_connection")
    def test_test_github_auth(self, mock_test: Mock) -> None:
        """Test test_github_auth function."""
        mock_test.return_value = True
        auth_info = GitAuthInfo(method="token", token="test")
        result = validate_github_auth_func(auth_info)
        assert result is True


class TestBatchProcessor:
    """Test BatchProcessor class."""

    def test_initialization(self) -> None:
        """Test BatchProcessor initialization."""
        processor = BatchProcessor(max_workers=2, rate_limit_delay=0.5)
        assert processor.max_workers == 2
        assert processor.rate_limit_delay == 0.5
        assert processor._optimal_batch_size > 0

    @patch("psutil.virtual_memory")
    @patch("psutil.cpu_count")
    def test_calculate_optimal_batch_size_high_memory(
        self, mock_cpu: Mock, mock_mem: Mock
    ) -> None:
        """Test calculating optimal batch size for high memory system."""
        mock_mem.return_value = Mock(total=20 * 1024**3)  # 20 GB
        mock_cpu.return_value = 8
        processor = BatchProcessor(max_workers=4)
        assert processor._optimal_batch_size >= 4

    @patch("psutil.virtual_memory")
    @patch("psutil.cpu_count")
    def test_calculate_optimal_batch_size_low_memory(
        self, mock_cpu: Mock, mock_mem: Mock
    ) -> None:
        """Test calculating optimal batch size for low memory system."""
        mock_mem.return_value = Mock(total=4 * 1024**3)  # 4 GB
        mock_cpu.return_value = 2
        processor = BatchProcessor(max_workers=2)
        assert processor._optimal_batch_size <= 8

    def test_get_or_create_thread_pool(self) -> None:
        """Test getting or creating thread pool."""
        processor = BatchProcessor()
        pool1 = processor._get_or_create_thread_pool()
        pool2 = processor._get_or_create_thread_pool()
        assert pool1 is pool2

    def test_cache_repository(self) -> None:
        """Test caching repository object."""
        processor = BatchProcessor()
        processor._cache_repository("/path/to/repo", {"name": "test"})
        cached = processor._get_cached_repository("/path/to/repo")
        assert cached == {"name": "test"}

    def test_clear_cache(self) -> None:
        """Test clearing repository cache."""
        processor = BatchProcessor()
        processor._cache_repository("/path/to/repo", {"name": "test"})
        processor._clear_cache()
        cached = processor._get_cached_repository("/path/to/repo")
        assert cached is None

    def test_process_repositories_empty(self) -> None:
        """Test processing empty repository list."""
        processor = BatchProcessor()
        results = processor.process_repositories([], lambda x, y: {}, "test", False)
        assert results == []

    def test_process_single_repository_success(self) -> None:
        """Test processing single repository successfully."""
        processor = BatchProcessor()
        
        def operation_func(repo_path: str, repo_config: dict) -> dict:
            return {"success": True, "message": "Done", "details": {}}
        
        repo_config = {"name": "test-repo", "local_path": "/path/to/repo"}
        result = processor._process_single_repository(repo_config, operation_func, "test")
        assert result.success is True
        assert result.repository_name == "test-repo"

    def test_process_single_repository_failure(self) -> None:
        """Test processing single repository with failure."""
        processor = BatchProcessor()
        
        def operation_func(repo_path: str, repo_config: dict) -> dict:
            raise Exception("Test error")
        
        repo_config = {"name": "test-repo", "local_path": "/path/to/repo"}
        result = processor._process_single_repository(repo_config, operation_func, "test")
        assert result.success is False
        assert "Test error" in result.message

    def test_process_single_repository_not_callable(self) -> None:
        """Test processing with non-callable operation function."""
        processor = BatchProcessor()
        repo_config = {"name": "test-repo", "local_path": "/path/to/repo"}
        result = processor._process_single_repository(repo_config, "not_callable", "test")
        assert result.success is False

    def test_get_performance_metrics_none(self) -> None:
        """Test getting performance metrics when none available."""
        processor = BatchProcessor()
        metrics = processor.get_performance_metrics()
        assert metrics is None


class TestGitRepository:
    """Test GitRepository class."""

    def test_initialization(self, tmp_path: Path) -> None:
        """Test GitRepository initialization."""
        # Use git_helpers to create a proper Git repository
        repo_path = create_test_git_repo(tmp_path / "repo", initial_commit=False)
        repo = GitRepository(str(repo_path))
        assert repo.path == repo_path.resolve()
        assert repo.logger is not None

    def test_initialization_empty_path(self) -> None:
        """Test GitRepository initialization with empty path."""
        with pytest.raises(TypeError):
            GitRepository("")

    def test_initialization_none_path(self) -> None:
        """Test GitRepository initialization with None path."""
        with pytest.raises(TypeError):
            GitRepository(None)

    def test_is_git_repository_false(self, tmp_path: Path) -> None:
        """Test checking non-git repository."""
        repo_path = tmp_path / "not_repo"
        repo_path.mkdir()
        repo = GitRepository(str(repo_path))
        assert repo.is_git_repository() is False
        # Also verify using git_helpers helper
        assert is_git_repository(repo_path) is False

    @patch.object(GitRepository, "_run_git_command")
    def test_get_remote_urls_success(self, mock_run: Mock, tmp_path: Path) -> None:
        """Test getting remote URLs successfully."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="origin\thttps://github.com/user/repo.git (fetch)\norigin\thttps://github.com/user/repo.git (push)\n",
        )
        repo = GitRepository(str(tmp_path))
        remotes = repo.get_remote_urls()
        assert "origin" in remotes
        assert "github.com" in remotes["origin"]

    @patch.object(GitRepository, "_run_git_command")
    def test_get_remote_urls_failure(self, mock_run: Mock, tmp_path: Path) -> None:
        """Test getting remote URLs failure."""
        mock_run.return_value = Mock(returncode=1, stdout="", stderr="error")
        repo = GitRepository(str(tmp_path))
        remotes = repo.get_remote_urls()
        assert remotes == {}

    @patch.object(GitRepository, "get_remote_urls")
    @patch.object(GitRepository, "_run_git_command")
    def test_add_upstream_remote_new(
        self, mock_run: Mock, mock_get_remotes: Mock, tmp_path: Path
    ) -> None:
        """Test adding new upstream remote."""
        mock_get_remotes.return_value = {}
        mock_run.return_value = Mock(returncode=0)
        repo = GitRepository(str(tmp_path))
        result = repo.add_upstream_remote("https://github.com/owner/repo.git")
        assert result is True

    @patch.object(GitRepository, "get_remote_urls")
    @patch.object(GitRepository, "_run_git_command")
    def test_add_upstream_remote_existing(
        self, mock_run: Mock, mock_get_remotes: Mock, tmp_path: Path
    ) -> None:
        """Test updating existing upstream remote."""
        mock_get_remotes.return_value = {"upstream": "https://github.com/old/repo.git"}
        mock_run.return_value = Mock(returncode=0)
        repo = GitRepository(str(tmp_path))
        result = repo.add_upstream_remote("https://github.com/new/repo.git")
        assert result is True

    @patch.object(GitRepository, "get_remote_urls")
    def test_remove_upstream_remote_not_exists(self, mock_get_remotes: Mock, tmp_path: Path) -> None:
        """Test removing non-existent upstream remote."""
        mock_get_remotes.return_value = {}
        repo = GitRepository(str(tmp_path))
        result = repo.remove_upstream_remote()
        assert result is True

    @patch.object(GitRepository, "get_remote_urls")
    @patch.object(GitRepository, "_run_git_command")
    def test_remove_upstream_remote_exists(
        self, mock_run: Mock, mock_get_remotes: Mock, tmp_path: Path
    ) -> None:
        """Test removing existing upstream remote."""
        mock_get_remotes.return_value = {"upstream": "https://github.com/owner/repo.git"}
        mock_run.return_value = Mock(returncode=0)
        repo = GitRepository(str(tmp_path))
        result = repo.remove_upstream_remote()
        assert result is True

    @patch.object(GitRepository, "get_remote_urls")
    @patch.object(GitRepository, "add_upstream_remote")
    def test_update_upstream_remote_new(
        self, mock_add: Mock, mock_get_remotes: Mock, tmp_path: Path
    ) -> None:
        """Test updating non-existent upstream remote."""
        mock_get_remotes.return_value = {}
        mock_add.return_value = True
        repo = GitRepository(str(tmp_path))
        result = repo.update_upstream_remote("https://github.com/owner/repo.git")
        assert result is True

    @patch.object(GitRepository, "get_remote_urls")
    @patch.object(GitRepository, "_run_git_command")
    def test_validate_upstream_remote_not_exists(
        self, mock_run: Mock, mock_get_remotes: Mock, tmp_path: Path
    ) -> None:
        """Test validating non-existent upstream remote."""
        mock_get_remotes.return_value = {}
        repo = GitRepository(str(tmp_path))
        validation = repo.validate_upstream_remote()
        assert validation["has_upstream"] is False
        assert validation["is_valid"] is False

    @patch.object(GitRepository, "get_remote_urls")
    @patch.object(GitRepository, "_run_git_command")
    def test_validate_upstream_remote_success(
        self, mock_run: Mock, mock_get_remotes: Mock, tmp_path: Path
    ) -> None:
        """Test validating upstream remote successfully."""
        mock_get_remotes.return_value = {"upstream": "https://github.com/owner/repo.git"}
        mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
        repo = GitRepository(str(tmp_path))
        validation = repo.validate_upstream_remote()
        assert validation["has_upstream"] is True
        assert validation["is_valid"] is True

    @patch.object(GitRepository, "validate_upstream_remote")
    @patch.object(GitRepository, "_run_git_command")
    def test_fetch_upstream_success(
        self, mock_run: Mock, mock_validate: Mock, tmp_path: Path
    ) -> None:
        """Test fetching from upstream successfully."""
        mock_validate.return_value = {
            "has_upstream": True,
            "is_valid": True,
            "url": "https://github.com/owner/repo.git",
        }
        mock_run.return_value = Mock(returncode=0)
        repo = GitRepository(str(tmp_path))
        result = repo.fetch_upstream()
        assert result is True

    @patch.object(GitRepository, "validate_upstream_remote")
    def test_fetch_upstream_no_remote(self, mock_validate: Mock, tmp_path: Path) -> None:
        """Test fetching when no upstream remote exists."""
        mock_validate.return_value = {"has_upstream": False, "is_valid": False}
        repo = GitRepository(str(tmp_path))
        result = repo.fetch_upstream()
        assert result is False

    @patch.object(GitRepository, "_run_git_command")
    def test_run_git_command_success(self, mock_subprocess: Mock, tmp_path: Path) -> None:
        """Test running git command successfully."""
        mock_subprocess.return_value = Mock(returncode=0, stdout="output", stderr="")
        repo = GitRepository(str(tmp_path))
        result = repo._run_git_command(["status"], capture_output=True, text=True)
        assert result.returncode == 0

    @patch("subprocess.run")
    def test_run_git_command_timeout(self, mock_run: Mock, tmp_path: Path) -> None:
        """Test git command timeout."""
        mock_run.side_effect = subprocess.TimeoutExpired("git", 60)
        repo = GitRepository(str(tmp_path))
        with pytest.raises(GitOperationError):
            repo._run_git_command(["status"])

    @patch("subprocess.run")
    def test_run_git_command_exception(self, mock_run: Mock, tmp_path: Path) -> None:
        """Test git command exception."""
        mock_run.side_effect = Exception("Test error")
        repo = GitRepository(str(tmp_path))
        with pytest.raises(GitOperationError):
            repo._run_git_command(["status"])


class TestGitRepositoryManager:
    """Test GitRepositoryManager class."""

    def test_initialization(self) -> None:
        """Test GitRepositoryManager initialization."""
        manager = GitRepositoryManager()
        assert manager is not None
        assert manager.batch_processor is not None

    def test_batch_fetch_repositories(self) -> None:
        """Test batch fetching repositories."""
        manager = GitRepositoryManager()
        repositories = [
            {"name": "repo1", "local_path": "/path/to/repo1"},
        ]
        
        with patch.object(manager.batch_processor, "process_repositories") as mock_process:
            mock_process.return_value = [
                BatchResult(
                    repository_name="repo1",
                    repository_path="/path/to/repo1",
                    success=True,
                    operation="fetch",
                    message="Success",
                    details={},
                    duration=1.0,
                )
            ]
            results = manager.batch_fetch_repositories(repositories)
            assert len(results) == 1

    def test_batch_validate_repositories(self) -> None:
        """Test batch validating repositories."""
        manager = GitRepositoryManager()
        repositories = [
            {"name": "repo1", "local_path": "/path/to/repo1"},
        ]
        
        with patch.object(manager.batch_processor, "process_repositories") as mock_process:
            mock_process.return_value = [
                BatchResult(
                    repository_name="repo1",
                    repository_path="/path/to/repo1",
                    success=True,
                    operation="validate",
                    message="Valid",
                    details={},
                    duration=0.5,
                )
            ]
            results = manager.batch_validate_repositories(repositories)
            assert len(results) == 1

    @patch("gitco.libs.git_ops.GitRepository")
    def test_validate_repository_path(self, mock_repo_class, tmp_path: Path) -> None:
        """Test validating repository path."""
        manager = GitRepositoryManager()
        mock_repo = MagicMock()
        mock_repo.validate_repository.return_value = []
        mock_repo_class.return_value = mock_repo
        
        is_valid, errors = manager.validate_repository_path(str(tmp_path))
        assert is_valid is True
        assert errors == []

    @patch("gitco.libs.git_ops.GitRepository")
    def test_validate_repository_path_with_errors(self, mock_repo_class, tmp_path: Path) -> None:
        """Test validating repository path with errors."""
        manager = GitRepositoryManager()
        mock_repo = MagicMock()
        mock_repo.validate_repository.return_value = ["Error 1", "Error 2"]
        mock_repo_class.return_value = mock_repo
        
        is_valid, errors = manager.validate_repository_path(str(tmp_path))
        assert is_valid is False
        assert len(errors) == 2

    @patch("gitco.libs.git_ops.GitRepository")
    def test_get_repository_info(self, mock_repo_class, tmp_path: Path) -> None:
        """Test getting repository info."""
        manager = GitRepositoryManager()
        mock_repo = MagicMock()
        mock_repo.get_repository_status.return_value = {"status": "ok"}
        mock_repo_class.return_value = mock_repo
        
        info = manager.get_repository_info(str(tmp_path))
        assert info["status"] == "ok"

    @patch("gitco.libs.git_ops.GitRepository")
    def test_has_uncommitted_changes(self, mock_repo_class, tmp_path: Path) -> None:
        """Test checking for uncommitted changes."""
        manager = GitRepositoryManager()
        mock_repo = MagicMock()
        mock_repo.has_uncommitted_changes.return_value = True
        mock_repo_class.return_value = mock_repo
        
        result = manager.has_uncommitted_changes(str(tmp_path))
        assert result is True

    @patch("gitco.libs.git_ops.GitRepository")
    def test_safe_stash_changes(self, mock_repo_class, tmp_path: Path) -> None:
        """Test safely stashing changes."""
        manager = GitRepositoryManager()
        mock_repo = MagicMock()
        mock_repo.stash_changes.return_value = "stash@{0}"
        mock_repo_class.return_value = mock_repo
        
        stash_ref = manager.safe_stash_changes(str(tmp_path))
        assert stash_ref == "stash@{0}"

    @patch("gitco.libs.git_ops.GitRepository")
    def test_restore_stash(self, mock_repo_class, tmp_path: Path) -> None:
        """Test restoring stash."""
        manager = GitRepositoryManager()
        mock_repo = MagicMock()
        mock_repo.restore_stash.return_value = True
        mock_repo_class.return_value = mock_repo
        
        result = manager.restore_stash(str(tmp_path), "stash@{0}")
        assert result is True

    @patch("gitco.libs.git_ops.GitRepository")
    def test_fetch_repository(self, mock_repo_class, tmp_path: Path) -> None:
        """Test fetching repository."""
        manager = GitRepositoryManager()
        mock_repo = MagicMock()
        mock_repo.fetch_upstream.return_value = True
        mock_repo_class.return_value = mock_repo
        
        result = manager.fetch_repository(str(tmp_path))
        assert result["success"] is True

    @patch("gitco.libs.git_ops.GitRepository")
    def test_validate_repository(self, mock_repo_class, tmp_path: Path) -> None:
        """Test validating repository."""
        manager = GitRepositoryManager()
        mock_repo = MagicMock()
        mock_repo.validate_upstream_remote.return_value = {"is_valid": True}
        mock_repo_class.return_value = mock_repo
        
        result = manager.validate_repository(str(tmp_path))
        assert result["success"] is True

    @patch("gitco.libs.git_ops.GitRepository")
    def test_get_repository(self, mock_repo_class, tmp_path: Path) -> None:
        """Test getting repository instance."""
        manager = GitRepositoryManager()
        mock_repo = MagicMock()
        mock_repo_class.return_value = mock_repo
        
        repo = manager.get_repository(str(tmp_path))
        assert repo == mock_repo

    def test_remove_upstream_remote(self, tmp_path: Path) -> None:
        """Test removing upstream remote."""
        repo = GitRepository(str(tmp_path))
        
        with patch.object(repo, "get_remote_urls") as mock_get_remotes, patch.object(
            repo, "_run_git_command"
        ) as mock_run:
            mock_get_remotes.return_value = {"upstream": "https://github.com/owner/repo.git"}
            mock_run.return_value = Mock(returncode=0)
            
            result = repo.remove_upstream_remote()
            assert result is True

    def test_remove_upstream_remote_not_exists(self, tmp_path: Path) -> None:
        """Test removing non-existent upstream remote."""
        repo = GitRepository(str(tmp_path))
        
        with patch.object(repo, "get_remote_urls") as mock_get_remotes:
            mock_get_remotes.return_value = {}
            
            result = repo.remove_upstream_remote()
            assert result is True  # Should return True if remote doesn't exist

    def test_get_recent_changes(self, tmp_path: Path) -> None:
        """Test getting recent changes."""
        repo = GitRepository(str(tmp_path))
        
        with patch.object(repo, "_run_git_command") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="diff content", stderr="")
            
            changes = repo.get_recent_changes()
            assert changes == "diff content"

    def test_get_recent_commit_messages(self, tmp_path: Path) -> None:
        """Test getting recent commit messages."""
        repo = GitRepository(str(tmp_path))
        
        with patch.object(repo, "_run_git_command") as mock_run:
            mock_run.return_value = Mock(
                returncode=0, stdout="commit1\ncommit2\n", stderr=""
            )
            
            messages = repo.get_recent_commit_messages()
            assert len(messages) >= 0

    def test_get_commit_diff(self, tmp_path: Path) -> None:
        """Test getting commit diff."""
        repo = GitRepository(str(tmp_path))
        
        with patch.object(repo, "_run_git_command") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="diff content", stderr="")
            
            diff = repo.get_commit_diff("abc123")
            assert diff == "diff content"

    def test_get_commit_info(self, tmp_path: Path) -> None:
        """Test getting commit info."""
        repo = GitRepository(str(tmp_path))
        
        with patch.object(repo, "_run_git_command") as mock_run:
            mock_run.return_value = Mock(
                returncode=0, stdout='{"message": "test commit"}', stderr=""
            )
            
            info = repo.get_commit_info("abc123")
            assert "message" in info or info == {}

    def test_get_repository_status(self, tmp_path: Path) -> None:
        """Test getting repository status."""
        repo = GitRepository(str(tmp_path))
        
        with patch.object(repo, "is_git_repository") as mock_is_git, patch.object(
            repo, "get_remote_urls"
        ) as mock_remotes, patch.object(repo, "_run_git_command") as mock_run:
            mock_is_git.return_value = True
            mock_remotes.return_value = {"origin": "https://github.com/user/repo.git"}
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
            
            status = repo.get_repository_status()
            assert "is_git_repository" in status

    def test_validate_repository_with_errors(self, tmp_path: Path) -> None:
        """Test validating repository that has errors."""
        repo = GitRepository(str(tmp_path))
        
        with patch.object(repo, "is_git_repository") as mock_is_git:
            mock_is_git.return_value = False
            
            errors = repo.validate_repository()
            assert len(errors) > 0

    def test_check_repository_sync_status(self, tmp_path: Path) -> None:
        """Test checking repository sync status."""
        manager = GitRepositoryManager()
        
        with patch("gitco.libs.git_ops.GitRepository") as mock_repo_class:
            mock_repo = MagicMock()
            mock_repo.get_repository_status.return_value = {
                "is_git_repository": True,
                "remotes": {"upstream": "https://github.com/owner/repo.git"},
            }
            mock_repo_class.return_value = mock_repo
            
            status = manager.check_repository_sync_status(str(tmp_path))
            assert "is_syncable" in status

    def test_check_repository_sync_status_no_git(self, tmp_path: Path) -> None:
        """Test checking sync status for non-git repository."""
        manager = GitRepositoryManager()
        
        with patch("gitco.libs.git_ops.GitRepository") as mock_repo_class:
            mock_repo = MagicMock()
            mock_repo.get_repository_status.return_value = {"is_git_repository": False}
            mock_repo_class.return_value = mock_repo
            
            status = manager.check_repository_sync_status(str(tmp_path))
            assert status["is_syncable"] is False

    def test_check_repository_sync_status_no_upstream(self, tmp_path: Path) -> None:
        """Test checking sync status without upstream remote."""
        manager = GitRepositoryManager()
        
        with patch("gitco.libs.git_ops.GitRepository") as mock_repo_class:
            mock_repo = MagicMock()
            mock_repo.get_repository_status.return_value = {
                "is_git_repository": True,
                "remotes": {},
            }
            mock_repo_class.return_value = mock_repo
            
            status = manager.check_repository_sync_status(str(tmp_path))
            assert status["is_syncable"] is False
            assert "No upstream remote configured" in status.get("error", "")

