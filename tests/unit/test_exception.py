"""Tests for GitCo exception classes."""

import pytest

from gitco.utils.exception import (
    APIError,
    ConfigurationError,
    ConnectionTimeoutError,
    ContributionTrackerError,
    DiscoveryError,
    GitCoError,
    GitOperationError,
    HealthMetricsError,
    NetworkTimeoutError,
    ReadTimeoutError,
    RequestTimeoutError,
    ValidationError,
)


class TestGitCoError:
    """Test the base GitCoError class."""

    def test_error_creation(self) -> None:
        """Test creating a GitCoError."""
        error = GitCoError("Test error")
        assert str(error) == "Test error"
        assert error.message == "Test error"


class TestAPIError:
    """Test the APIError class."""

    def test_api_error_creation(self) -> None:
        """Test creating an APIError."""
        error = APIError("API error")
        assert str(error) == "API error"
        assert isinstance(error, GitCoError)

    def test_api_error_with_status_code(self) -> None:
        """Test creating an APIError with status code."""
        error = APIError("API error", status_code=404)
        assert str(error) == "API error"
        assert error.status_code == 404


class TestConfigurationError:
    """Test the ConfigurationError class."""

    def test_configuration_error_creation(self) -> None:
        """Test creating a ConfigurationError."""
        error = ConfigurationError("Config error")
        assert str(error) == "Config error"
        assert isinstance(error, GitCoError)


class TestValidationError:
    """Test the ValidationError class."""

    def test_validation_error_creation(self) -> None:
        """Test creating a ValidationError."""
        error = ValidationError("Validation error", field="name")
        assert str(error) == "Validation error"
        assert error.field == "name"
        assert isinstance(error, GitCoError)

    def test_validation_error_with_details(self) -> None:
        """Test creating a ValidationError."""
        error = ValidationError("Validation error", field="name")
        assert str(error) == "Validation error"
        assert error.field == "name"


class TestGitOperationError:
    """Test the GitOperationError class."""

    def test_git_operation_error_creation(self) -> None:
        """Test creating a GitOperationError."""
        error = GitOperationError("Git error")
        assert str(error) == "Git error"
        assert isinstance(error, GitCoError)


class TestTimeoutErrors:
    """Test timeout error classes."""

    def test_connection_timeout_error(self) -> None:
        """Test ConnectionTimeoutError."""
        error = ConnectionTimeoutError("Connection timeout", timeout_seconds=30.0)
        assert "Connection timeout" in str(error)
        assert error.timeout_seconds == 30.0
        assert isinstance(error, APIError)

    def test_read_timeout_error(self) -> None:
        """Test ReadTimeoutError."""
        error = ReadTimeoutError("Read timeout", timeout_seconds=30.0)
        assert "Read timeout" in str(error)
        assert error.timeout_seconds == 30.0
        assert isinstance(error, APIError)

    def test_request_timeout_error(self) -> None:
        """Test RequestTimeoutError."""
        error = RequestTimeoutError("Request timeout", timeout_seconds=30.0)
        assert "Request timeout" in str(error)
        assert error.timeout_seconds == 30.0
        assert isinstance(error, APIError)

    def test_network_timeout_error(self) -> None:
        """Test NetworkTimeoutError."""
        error = NetworkTimeoutError("Network timeout", timeout_seconds=30.0)
        assert "Network timeout" in str(error)
        assert error.timeout_seconds == 30.0
        assert isinstance(error, APIError)


class TestDomainErrors:
    """Test domain-specific error classes."""

    def test_contribution_tracker_error(self) -> None:
        """Test ContributionTrackerError."""
        error = ContributionTrackerError("Tracker error")
        assert str(error) == "Tracker error"
        assert isinstance(error, APIError)

    def test_discovery_error(self) -> None:
        """Test DiscoveryError."""
        error = DiscoveryError("Discovery error")
        assert str(error) == "Discovery error"
        assert isinstance(error, APIError)

    def test_health_metrics_error(self) -> None:
        """Test HealthMetricsError."""
        error = HealthMetricsError("Health metrics error")
        assert str(error) == "Health metrics error"
        assert isinstance(error, APIError)

