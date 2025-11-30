"""Tests for GitCo GitHub client module."""

from unittest.mock import MagicMock, patch

import pytest

from gitco.libs.github_client import (
    GitHubClient,
    GitHubIssue,
    GitHubRepository,
    create_github_client,
)


class TestGitHubIssue:
    """Test GitHubIssue dataclass."""

    def test_issue_creation_minimal(self) -> None:
        """Test creating a GitHubIssue with minimal data."""
        issue = GitHubIssue(
            number=1,
            title="Test issue",
            state="open",
            labels=[],
            assignees=[],
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/repo/issues/1",
        )
        assert issue.number == 1
        assert issue.title == "Test issue"
        assert issue.state == "open"
        assert issue.body is None

    def test_issue_creation_full(self) -> None:
        """Test creating a GitHubIssue with all fields."""
        issue = GitHubIssue(
            number=2,
            title="Full issue",
            state="closed",
            labels=["bug", "priority-high"],
            assignees=["user1"],
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-02T00:00:00Z",
            html_url="https://github.com/user/repo/issues/2",
            body="Issue description",
            user="reporter",
            milestone="v1.0",
            comments_count=5,
            reactions_count=3,
        )
        assert issue.comments_count == 5
        assert issue.reactions_count == 3
        assert issue.milestone == "v1.0"


class TestGitHubRepository:
    """Test GitHubRepository dataclass."""

    def test_repository_creation_minimal(self) -> None:
        """Test creating a GitHubRepository with minimal data."""
        repo = GitHubRepository(
            name="test-repo",
            full_name="user/test-repo",
            description=None,
            language=None,
            stargazers_count=0,
            forks_count=0,
            open_issues_count=0,
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/test-repo",
            clone_url="https://github.com/user/test-repo.git",
            default_branch="main",
        )
        assert repo.name == "test-repo"
        assert repo.full_name == "user/test-repo"
        assert repo.archived is False
        assert repo.disabled is False

    def test_repository_creation_full(self) -> None:
        """Test creating a GitHubRepository with all fields."""
        repo = GitHubRepository(
            name="full-repo",
            full_name="user/full-repo",
            description="A test repository",
            language="Python",
            stargazers_count=100,
            forks_count=50,
            open_issues_count=10,
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/full-repo",
            clone_url="https://github.com/user/full-repo.git",
            default_branch="main",
            topics=["python", "testing"],
            archived=False,
            disabled=False,
        )
        assert repo.language == "Python"
        assert repo.topics == ["python", "testing"]
        assert repo.stargazers_count == 100


class TestGitHubClient:
    """Test GitHubClient class."""

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    def test_initialization_default(self, mock_session: MagicMock, mock_limiter: MagicMock) -> None:
        """Test initializing GitHubClient with defaults."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        
        client = GitHubClient()
        assert client.base_url == "https://api.github.com"
        assert client.timeout == 30
        assert client.use_git_auth is True

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    def test_initialization_custom(self, mock_session: MagicMock, mock_limiter: MagicMock) -> None:
        """Test initializing GitHubClient with custom values."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        
        client = GitHubClient(
            token="test-token",
            base_url="https://api.github.com",
            timeout=60,
            use_git_auth=False,
        )
        assert client.token == "test-token"
        assert client.timeout == 60
        assert client.use_git_auth is False

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    def test_initialization_timeouts(self, mock_session: MagicMock, mock_limiter: MagicMock) -> None:
        """Test initializing GitHubClient with custom timeouts."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        
        client = GitHubClient(
            timeout=30,
            connect_timeout=10,
            read_timeout=20,
        )
        assert client.connect_timeout == 10
        assert client.read_timeout == 20
        assert client.timeout == 30


class TestCreateGitHubClient:
    """Test create_github_client function."""

    @patch("gitco.libs.github_client.GitHubClient")
    def test_create_github_client_default(self, mock_client: MagicMock) -> None:
        """Test create_github_client with defaults."""
        create_github_client()
        mock_client.assert_called_once()
        call_kwargs = mock_client.call_args[1]
        assert call_kwargs["base_url"] == "https://api.github.com"
        assert call_kwargs["timeout"] == 30

    @patch("gitco.libs.github_client.GitHubClient")
    def test_create_github_client_custom(self, mock_client: MagicMock) -> None:
        """Test create_github_client with custom values."""
        create_github_client(
            token="test-token",
            base_url="https://custom.github.com",
            timeout=60,
        )
        mock_client.assert_called_once()
        call_kwargs = mock_client.call_args[1]
        assert call_kwargs["token"] == "test-token"
        assert call_kwargs["base_url"] == "https://custom.github.com"
        assert call_kwargs["timeout"] == 60


class TestGitHubClientMethods:
    """Test GitHubClient methods."""

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.Github")
    def test_setup_authentication_with_token(
        self,
        mock_github: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test authentication setup with token."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True
        mock_user = MagicMock()
        mock_user.login = "testuser"
        mock_github_instance = MagicMock()
        mock_github_instance.get_user.return_value = mock_user
        mock_github.return_value = mock_github_instance

        client = GitHubClient(token="test-token", use_git_auth=False)
        assert hasattr(client, "auth_method")

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("os.getenv")
    @patch("gitco.libs.github_client.Github")
    def test_setup_authentication_anonymous(
        self,
        mock_github: MagicMock,
        mock_getenv: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test authentication setup with anonymous access."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True
        mock_getenv.return_value = None
        mock_github_instance = MagicMock()
        mock_github_instance.get_rate_limit.return_value = {}
        mock_github.return_value = mock_github_instance

        client = GitHubClient(use_git_auth=False)
        assert hasattr(client, "auth_method")

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.Github")
    def test_get_repository_not_found(
        self,
        mock_github: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test getting a repository that doesn't exist."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True
        mock_github_instance = MagicMock()
        mock_exception = Exception()
        mock_exception.status = 404
        mock_github_instance.get_repo.side_effect = mock_exception
        mock_github.return_value = mock_github_instance

        client = GitHubClient(use_git_auth=False)
        result = client.get_repository("nonexistent/repo")
        assert result is None

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.Github")
    def test_get_repository_success(
        self,
        mock_github: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test getting a repository successfully."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True
        mock_repo = MagicMock()
        mock_repo.name = "test-repo"
        mock_repo.full_name = "owner/test-repo"
        mock_repo.description = "Test repo"
        mock_repo.language = "Python"
        mock_repo.stargazers_count = 100
        mock_repo.forks_count = 50
        mock_repo.open_issues_count = 10
        mock_repo.updated_at.isoformat.return_value = "2024-01-01T00:00:00"
        mock_repo.html_url = "https://github.com/owner/test-repo"
        mock_repo.clone_url = "https://github.com/owner/test-repo.git"
        mock_repo.default_branch = "main"
        mock_repo.get_topics.return_value = ["python", "testing"]
        mock_repo.archived = False
        mock_repo.disabled = False
        mock_github_instance = MagicMock()
        mock_github_instance.get_repo.return_value = mock_repo
        mock_github.return_value = mock_github_instance

        client = GitHubClient(use_git_auth=False)
        result = client.get_repository("owner/test-repo")
        assert result is not None
        assert result.name == "test-repo"
        assert result.full_name == "owner/test-repo"

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.Github")
    def test_get_repository_empty_name(
        self,
        mock_github: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test getting a repository with empty name."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True
        mock_github.return_value = MagicMock()

        client = GitHubClient(use_git_auth=False)
        result = client.get_repository("")
        assert result is None

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.Github")
    def test_get_issues_empty_repo(
        self,
        mock_github: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test getting issues with empty repository name."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True
        mock_github.return_value = MagicMock()

        client = GitHubClient(use_git_auth=False)
        result = client.get_issues("")
        assert result == []

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.Github")
    def test_get_rate_limit_info(
        self,
        mock_github: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test getting rate limit info."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True
        mock_github_instance = MagicMock()
        mock_rate_limit = MagicMock()
        mock_rate_limit.core.limit = 5000
        mock_rate_limit.core.remaining = 4500
        mock_rate_limit.core.reset = 1234567890
        mock_github_instance.get_rate_limit.return_value = mock_rate_limit
        mock_github.return_value = mock_github_instance

        client = GitHubClient(use_git_auth=False)
        result = client.get_rate_limit_info()
        assert "core" in result
        assert result["core"]["limit"] == 5000

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    def test_rate_limit_request(
        self,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test rate limit request."""
        mock_rate_limiter = MagicMock()
        mock_limiter.return_value = mock_rate_limiter
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True

        with patch("gitco.libs.github_client.Github") as mock_github:
            mock_github_instance = MagicMock()
            mock_github_instance.get_rate_limit.return_value = {}
            mock_github.return_value = mock_github_instance

            client = GitHubClient(use_git_auth=False)
            client._rate_limit_request()
            mock_rate_limiter.wait_if_needed.assert_called_once()

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    def test_base_url_stripping(
        self,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test that base URL trailing slashes are stripped."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True

        with patch("gitco.libs.github_client.Github") as mock_github:
            mock_github_instance = MagicMock()
            mock_github_instance.get_rate_limit.return_value = {}
            mock_github.return_value = mock_github_instance

            client = GitHubClient(
                base_url="https://api.github.com/", use_git_auth=False
            )
            assert client.base_url == "https://api.github.com"

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.Github")
    def test_test_authentication_success(
        self,
        mock_github: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test authentication test with success."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True
        mock_user = MagicMock()
        mock_user.login = "testuser"
        mock_github_instance = MagicMock()
        mock_github_instance.get_user.return_value = mock_user
        mock_github.return_value = mock_github_instance

        client = GitHubClient(token="test-token", use_git_auth=False)
        result = client._test_authentication()
        assert result is True

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.Github")
    def test_test_authentication_anonymous(
        self,
        mock_github: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test authentication test with anonymous access."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True
        mock_github_instance = MagicMock()
        mock_github_instance.get_rate_limit.return_value = {}
        mock_github.return_value = mock_github_instance

        client = GitHubClient(use_git_auth=False)
        client.auth_method = "anonymous"
        result = client._test_authentication()
        assert result is True

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    def test_test_authentication_failure(
        self,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test authentication test with failure."""
        mock_limiter.return_value = MagicMock()
        mock_session.return_value = MagicMock()
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True

        with patch("gitco.libs.github_client.Github") as mock_github:
            mock_github_instance = MagicMock()
            mock_github_instance.get_user.side_effect = Exception("Auth failed")
            mock_github.return_value = mock_github_instance

            client = GitHubClient(token="test-token", use_git_auth=False)
            result = client._test_authentication()
            assert result is False

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.log_api_call")
    def test_make_request_success(
        self,
        mock_log: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test making a successful request."""
        mock_rate_limiter = MagicMock()
        mock_limiter.return_value = mock_rate_limiter
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": "test"}
        mock_response.headers = {"X-RateLimit-Remaining": "100"}
        mock_session_instance = MagicMock()
        mock_session_instance.request.return_value = mock_response
        mock_session.return_value = mock_session_instance
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True

        with patch("gitco.libs.github_client.Github") as mock_github:
            mock_github_instance = MagicMock()
            mock_github_instance.get_rate_limit.return_value = {}
            mock_github.return_value = mock_github_instance

            client = GitHubClient(use_git_auth=False)
            result = client._make_request("GET", "/test")
            assert result == {"data": "test"}

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.log_api_call")
    def test_make_request_rate_limit_exceeded(
        self,
        mock_log: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test making a request when rate limit is exceeded."""
        mock_rate_limiter = MagicMock()
        mock_limiter.return_value = mock_rate_limiter
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": "test"}
        mock_response.headers = {"X-RateLimit-Remaining": "0"}
        mock_session_instance = MagicMock()
        mock_session_instance.request.return_value = mock_response
        mock_session.return_value = mock_session_instance
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True

        with patch("gitco.libs.github_client.Github") as mock_github:
            from gitco.utils.exception import APIError
            mock_github_instance = MagicMock()
            mock_github_instance.get_rate_limit.return_value = {}
            mock_github.return_value = mock_github_instance

            client = GitHubClient(use_git_auth=False)
            with pytest.raises(APIError, match="Rate limit exceeded"):
                client._make_request("GET", "/test")

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.log_api_call")
    def test_make_request_404(
        self,
        mock_log: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test making a request that returns 404."""
        mock_rate_limiter = MagicMock()
        mock_limiter.return_value = mock_rate_limiter
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.text = "Not Found"
        mock_response.headers = {"X-RateLimit-Remaining": "100"}
        mock_session_instance = MagicMock()
        mock_session_instance.request.return_value = mock_response
        mock_session.return_value = mock_session_instance
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True

        with patch("gitco.libs.github_client.Github") as mock_github:
            from gitco.utils.exception import APIError
            mock_github_instance = MagicMock()
            mock_github_instance.get_rate_limit.return_value = {}
            mock_github.return_value = mock_github_instance

            client = GitHubClient(use_git_auth=False)
            with pytest.raises(APIError, match="not found"):
                client._make_request("GET", "/test")

    @patch("gitco.libs.github_client.get_rate_limiter")
    @patch("gitco.libs.github_client.create_retry_session")
    @patch("gitco.libs.github_client.detect_github_auth")
    @patch("gitco.libs.github_client.test_github_auth")
    @patch("gitco.libs.github_client.log_api_call")
    def test_make_request_401(
        self,
        mock_log: MagicMock,
        mock_test_auth: MagicMock,
        mock_detect_auth: MagicMock,
        mock_session: MagicMock,
        mock_limiter: MagicMock,
    ) -> None:
        """Test making a request that returns 401."""
        mock_rate_limiter = MagicMock()
        mock_limiter.return_value = mock_rate_limiter
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.headers = {"X-RateLimit-Remaining": "100"}
        mock_session_instance = MagicMock()
        mock_session_instance.request.return_value = mock_response
        mock_session.return_value = mock_session_instance
        mock_detect_auth.return_value = MagicMock(method="none")
        mock_test_auth.return_value = True

        with patch("gitco.libs.github_client.Github") as mock_github:
            from gitco.utils.exception import GitHubAuthenticationError
            mock_github_instance = MagicMock()
            mock_github_instance.get_rate_limit.return_value = {}
            mock_github.return_value = mock_github_instance

            client = GitHubClient(use_git_auth=False)
            with pytest.raises(GitHubAuthenticationError):
                client._make_request("GET", "/test")

