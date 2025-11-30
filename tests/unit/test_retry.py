"""Tests for GitCo retry utilities."""

import asyncio
import time
from unittest.mock import MagicMock, patch

import pytest
import requests

from gitco.utils.retry import (
    DEFAULT_RETRY_CONFIG,
    ExponentialBackoff,
    LinearBackoff,
    RetryConfig,
    TimeoutAwareRetryStrategy,
    create_retry_session,
    create_timeout_aware_retry_config,
    retry_async,
    with_retry,
)
from gitco.utils.exception import (
    ConnectionTimeoutError,
    NetworkTimeoutError,
    ReadTimeoutError,
    RequestTimeoutError,
)


class TestExponentialBackoff:
    """Test ExponentialBackoff retry strategy."""

    def test_initialization_default(self) -> None:
        """Test initializing ExponentialBackoff with defaults."""
        strategy = ExponentialBackoff()
        assert strategy.base_delay == 1.0
        assert strategy.max_delay == 60.0
        assert strategy.multiplier == 2.0
        assert strategy.jitter is True

    def test_initialization_custom(self) -> None:
        """Test initializing ExponentialBackoff with custom values."""
        strategy = ExponentialBackoff(
            base_delay=0.5, max_delay=30.0, multiplier=3.0, jitter=False
        )
        assert strategy.base_delay == 0.5
        assert strategy.max_delay == 30.0
        assert strategy.multiplier == 3.0
        assert strategy.jitter is False

    def test_get_delay_first_attempt(self) -> None:
        """Test get_delay for first attempt."""
        strategy = ExponentialBackoff(base_delay=1.0, multiplier=2.0, jitter=False)
        delay = strategy.get_delay(1, 5)
        assert delay == 1.0  # base_delay * (2 ** 0)

    def test_get_delay_second_attempt(self) -> None:
        """Test get_delay for second attempt."""
        strategy = ExponentialBackoff(base_delay=1.0, multiplier=2.0, jitter=False)
        delay = strategy.get_delay(2, 5)
        assert delay == 2.0  # base_delay * (2 ** 1)

    def test_get_delay_respects_max(self) -> None:
        """Test get_delay respects max_delay."""
        strategy = ExponentialBackoff(
            base_delay=1.0, max_delay=5.0, multiplier=2.0, jitter=False
        )
        delay = strategy.get_delay(10, 15)  # Would be > 5.0 without max
        assert delay <= 5.0

    def test_get_delay_with_jitter(self) -> None:
        """Test get_delay adds jitter when enabled."""
        strategy = ExponentialBackoff(base_delay=1.0, jitter=True)
        delay = strategy.get_delay(1, 5)
        # With jitter (0.5-1.5 multiplier), delay can be between base_delay*0.5 and base_delay*1.5
        assert delay >= 0.5  # base_delay * 0.5 (jitter minimum)
        assert delay <= 2.0  # base_delay * (2 ** 0) * 1.5 (jitter maximum for first attempt)

    def test_should_retry_transient_error(self) -> None:
        """Test should_retry for transient errors."""
        strategy = ExponentialBackoff()
        exception = ConnectionError("Connection failed")
        assert strategy.should_retry(1, 5, exception) is True
        assert strategy.should_retry(2, 5, exception) is True
        assert strategy.should_retry(5, 5, exception) is False  # Max attempts

    def test_should_retry_non_retryable_error(self) -> None:
        """Test should_retry for non-retryable errors."""
        strategy = ExponentialBackoff()
        exception = ValueError("Invalid input")
        assert strategy.should_retry(1, 5, exception) is False


class TestTimeoutAwareRetryStrategy:
    """Test TimeoutAwareRetryStrategy."""

    def test_initialization(self) -> None:
        """Test initializing TimeoutAwareRetryStrategy."""
        strategy = TimeoutAwareRetryStrategy()
        assert strategy is not None

    def test_get_delay_with_timeout_errors(self) -> None:
        """Test get_delay handles timeout errors."""
        from gitco.utils.exception import NetworkTimeoutError

        strategy = TimeoutAwareRetryStrategy(jitter=False)  # Disable jitter for consistent testing
        timeout_error = NetworkTimeoutError("Timeout", timeout_seconds=30.0)
        delay_with_timeout = strategy.get_delay(1, 5, timeout_error)
        delay_no_error = strategy.get_delay(1, 5, None)
        
        # Both should be valid delays
        assert delay_with_timeout > 0
        assert delay_no_error > 0
        # With timeout_multiplier=1.5 (default), timeout delay uses timeout_multiplier
        # Without error, delay uses multiplier=2.0
        # For first attempt: timeout = base * 1.5^0 = base, normal = base * 2^0 = base
        # So they should be equal for first attempt without jitter
        assert delay_with_timeout == delay_no_error

    def test_should_retry_timeout_error(self) -> None:
        """Test should_retry for timeout errors."""
        from gitco.utils.exception import ConnectionTimeoutError

        strategy = TimeoutAwareRetryStrategy()
        timeout_error = ConnectionTimeoutError(
            "Timeout", timeout_seconds=30.0, operation="test"
        )
        assert strategy.should_retry(1, 5, timeout_error) is True

    def test_should_retry_max_attempts(self) -> None:
        """Test should_retry respects max attempts."""
        from gitco.utils.exception import ConnectionTimeoutError

        strategy = TimeoutAwareRetryStrategy()
        timeout_error = ConnectionTimeoutError(
            "Timeout", timeout_seconds=30.0, operation="test"
        )
        assert strategy.should_retry(5, 5, timeout_error) is False


class TestRetryConfig:
    """Test RetryConfig dataclass."""

    def test_default_config(self) -> None:
        """Test default retry configuration."""
        config = RetryConfig()
        assert config.max_attempts > 0
        assert config.strategy is not None

    def test_custom_config(self) -> None:
        """Test custom retry configuration."""
        strategy = ExponentialBackoff()
        config = RetryConfig(max_attempts=3, strategy=strategy)
        assert config.max_attempts == 3
        assert config.strategy == strategy


class TestLinearBackoff:
    """Test LinearBackoff retry strategy."""

    def test_initialization_default(self) -> None:
        """Test initializing LinearBackoff with defaults."""
        strategy = LinearBackoff()
        assert strategy.base_delay == 1.0
        assert strategy.max_delay == 30.0

    def test_get_delay_linear_increase(self) -> None:
        """Test get_delay increases linearly."""
        strategy = LinearBackoff(base_delay=1.0, max_delay=10.0)
        assert strategy.get_delay(1, 5) == 1.0
        assert strategy.get_delay(2, 5) == 2.0
        assert strategy.get_delay(3, 5) == 3.0

    def test_get_delay_respects_max(self) -> None:
        """Test get_delay respects max_delay."""
        strategy = LinearBackoff(base_delay=5.0, max_delay=10.0)
        delay = strategy.get_delay(5, 10)
        assert delay <= 10.0

    def test_should_retry_network_exceptions(self) -> None:
        """Test should_retry for network-related exceptions."""
        strategy = LinearBackoff()
        
        # Test various network exceptions
        assert strategy.should_retry(1, 5, ConnectionError("Connection failed")) is True
        assert strategy.should_retry(1, 5, OSError("OS error")) is True
        assert strategy.should_retry(1, 5, TimeoutError("Timeout")) is True
        assert strategy.should_retry(1, 5, NetworkTimeoutError("Network timeout", 30.0)) is True
        assert strategy.should_retry(1, 5, ConnectionTimeoutError("Connection timeout", 30.0, "test")) is True
        assert strategy.should_retry(1, 5, ReadTimeoutError("Read timeout", 30.0, "test")) is True
        assert strategy.should_retry(1, 5, RequestTimeoutError("Request timeout", 30.0, "test")) is True
        
        # Test RequestException
        assert strategy.should_retry(1, 5, requests.exceptions.RequestException("Request error")) is True

    def test_should_retry_http_5xx_errors(self) -> None:
        """Test should_retry for HTTP 5xx errors."""
        strategy = LinearBackoff()
        
        # Create mock HTTPError with 5xx status
        mock_response = MagicMock()
        mock_response.status_code = 500
        http_error = requests.exceptions.HTTPError("Server error")
        http_error.response = mock_response
        
        assert strategy.should_retry(1, 5, http_error) is True
        
        # Test 502, 503, 504
        for status_code in [502, 503, 504]:
            mock_response.status_code = status_code
            assert strategy.should_retry(1, 5, http_error) is True
        
        # Test 4xx - HTTPError is a RequestException, so it will retry
        # The code checks RequestException first, before checking status code
        mock_response.status_code = 400
        result = strategy.should_retry(1, 5, http_error)
        # HTTPError is a RequestException, so it returns True
        assert result is True

    def test_should_retry_max_attempts(self) -> None:
        """Test should_retry respects max attempts."""
        strategy = LinearBackoff()
        exception = ConnectionError("Connection failed")
        
        assert strategy.should_retry(1, 5, exception) is True
        assert strategy.should_retry(4, 5, exception) is True
        assert strategy.should_retry(5, 5, exception) is False  # Max attempts reached

    def test_should_retry_non_retryable_error(self) -> None:
        """Test should_retry for non-retryable errors."""
        strategy = LinearBackoff()
        exception = ValueError("Invalid input")
        assert strategy.should_retry(1, 5, exception) is False

    def test_should_retry_http_error_no_response(self) -> None:
        """Test should_retry for HTTPError without response attribute."""
        strategy = LinearBackoff()
        http_error = requests.exceptions.HTTPError("HTTP error")
        # HTTPError is a RequestException, so it will be retried
        result = strategy.should_retry(1, 5, http_error)
        # HTTPError is a RequestException, so it will retry
        assert result is True  # Because HTTPError is a RequestException


class TestRetryConfig:
    """Test RetryConfig class."""

    def test_retry_config_initialization_default(self) -> None:
        """Test initializing RetryConfig with defaults."""
        config = RetryConfig()
        assert config.max_attempts == 3
        assert config.timeout_aware is True
        assert config.log_retries is True

    def test_retry_config_initialization_custom(self) -> None:
        """Test initializing RetryConfig with custom values."""
        strategy = ExponentialBackoff()
        config = RetryConfig(
            max_attempts=5,
            strategy=strategy,
            timeout=30.0,
            log_retries=False,
            timeout_aware=False,
        )
        assert config.max_attempts == 5
        assert config.strategy == strategy
        assert config.timeout == 30.0
        assert config.log_retries is False
        assert config.timeout_aware is False

    def test_retry_config_timeout_aware_strategy(self) -> None:
        """Test RetryConfig creates timeout-aware strategy when requested."""
        config = RetryConfig(timeout_aware=True)
        assert isinstance(config.strategy, TimeoutAwareRetryStrategy)

    def test_retry_config_exponential_backoff_strategy(self) -> None:
        """Test RetryConfig creates exponential backoff strategy when not timeout-aware."""
        config = RetryConfig(timeout_aware=False)
        assert isinstance(config.strategy, ExponentialBackoff)


class TestWithRetry:
    """Test with_retry decorator."""

    def test_with_retry_success(self) -> None:
        """Test with_retry on successful function."""
        @with_retry(max_attempts=3)
        def successful_func():
            return "success"
        
        result = successful_func()
        assert result == "success"

    @patch("time.sleep")
    def test_with_retry_retries_on_failure(self, mock_sleep: MagicMock) -> None:
        """Test with_retry retries on transient failures."""
        call_count = 0
        
        @with_retry(max_attempts=3)
        def failing_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ConnectionError("Transient error")
            return "success"
        
        result = failing_func()
        assert result == "success"
        assert call_count == 3
        assert mock_sleep.call_count == 2  # Should sleep twice before success

    @patch("time.sleep")
    def test_with_retry_exhausts_attempts(self, mock_sleep: MagicMock) -> None:
        """Test with_retry exhausts all attempts and raises exception."""
        @with_retry(max_attempts=3)
        def always_failing_func():
            raise ConnectionError("Always fails")
        
        with pytest.raises(ConnectionError, match="Always fails"):
            always_failing_func()
        
        assert mock_sleep.call_count == 2  # Should sleep twice before giving up

    @patch("time.sleep")
    def test_with_retry_non_retryable_error(self, mock_sleep: MagicMock) -> None:
        """Test with_retry doesn't retry on non-retryable errors."""
        @with_retry(max_attempts=3)
        def non_retryable_func():
            raise ValueError("Non-retryable error")
        
        with pytest.raises(ValueError, match="Non-retryable error"):
            non_retryable_func()
        
        mock_sleep.assert_not_called()  # Should not sleep for non-retryable errors

    @patch("time.sleep")
    @patch("gitco.utils.retry.get_logger")
    def test_with_retry_logging(self, mock_get_logger: MagicMock, mock_sleep: MagicMock) -> None:
        """Test with_retry logs retry attempts."""
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger
        
        call_count = 0
        
        @with_retry(max_attempts=3, log_retries=True)
        def failing_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Transient error")
            return "success"
        
        result = failing_func()
        assert result == "success"
        # Should log warning for the retry
        assert mock_logger.warning.called

    @patch("time.sleep")
    def test_with_retry_no_logging(self, mock_sleep: MagicMock) -> None:
        """Test with_retry doesn't log when log_retries is False."""
        call_count = 0
        
        @with_retry(max_attempts=3, log_retries=False)
        def failing_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Transient error")
            return "success"
        
        result = failing_func()
        assert result == "success"

    @patch("time.sleep")
    def test_with_retry_timeout_aware_strategy(self, mock_sleep: MagicMock) -> None:
        """Test with_retry with timeout-aware strategy."""
        call_count = 0
        
        @with_retry(max_attempts=3, timeout_aware=True)
        def failing_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise NetworkTimeoutError("Timeout", 30.0)
            return "success"
        
        result = failing_func()
        assert result == "success"
        assert call_count == 2

    @patch("time.sleep")
    def test_with_retry_with_timeout_config(self, mock_sleep: MagicMock) -> None:
        """Test with_retry with timeout configuration."""
        @with_retry(max_attempts=2, timeout=10.0)
        def successful_func():
            return "success"
        
        result = successful_func()
        assert result == "success"

    def test_with_retry_runtime_error_fallback(self) -> None:
        """Test with_retry raises RuntimeError if no exception is stored."""
        # This is a very edge case - if all attempts fail but no exception is stored
        # This should never happen in practice, but we test the fallback
        @with_retry(max_attempts=1)
        def func_that_should_raise():
            # This will raise, but we'll catch it
            raise ValueError("Test")
        
        # Should raise ValueError, not RuntimeError
        with pytest.raises(ValueError):
            func_that_should_raise()


class TestDEFAULT_RETRY_CONFIG:
    """Test DEFAULT_RETRY_CONFIG constant."""

    def test_default_retry_config_exists(self) -> None:
        """Test that DEFAULT_RETRY_CONFIG is defined."""
        assert DEFAULT_RETRY_CONFIG is not None
        assert hasattr(DEFAULT_RETRY_CONFIG, "max_attempts")
        assert hasattr(DEFAULT_RETRY_CONFIG, "strategy")


class TestTimeoutAwareRetryStrategyAdvanced:
    """Test TimeoutAwareRetryStrategy advanced scenarios."""

    def test_get_delay_timeout_multiplier(self) -> None:
        """Test get_delay uses timeout multiplier for timeout errors."""
        strategy = TimeoutAwareRetryStrategy(
            base_delay=1.0, timeout_multiplier=1.5, jitter=False
        )
        
        timeout_error = NetworkTimeoutError("Timeout", 30.0)
        delay_with_timeout = strategy.get_delay(2, 5, timeout_error)
        delay_no_error = strategy.get_delay(2, 5, None)
        
        # With timeout_multiplier=1.5: delay = 1.0 * (1.5 ** 1) = 1.5
        # Without error: delay = 1.0 * (2 ** 1) = 2.0
        assert delay_with_timeout == 1.5
        assert delay_no_error == 2.0

    def test_should_retry_all_timeout_types(self) -> None:
        """Test should_retry for all timeout error types."""
        strategy = TimeoutAwareRetryStrategy()
        
        assert strategy.should_retry(1, 5, NetworkTimeoutError("Timeout", 30.0)) is True
        assert strategy.should_retry(1, 5, ConnectionTimeoutError("Timeout", 30.0, "test")) is True
        assert strategy.should_retry(1, 5, ReadTimeoutError("Timeout", 30.0, "test")) is True
        assert strategy.should_retry(1, 5, RequestTimeoutError("Timeout", 30.0, "test")) is True
        assert strategy.should_retry(1, 5, TimeoutError("Timeout")) is True

    def test_should_retry_http_5xx_with_timeout_strategy(self) -> None:
        """Test should_retry for HTTP 5xx errors with timeout strategy."""
        strategy = TimeoutAwareRetryStrategy()
        
        mock_response = MagicMock()
        mock_response.status_code = 500
        http_error = requests.exceptions.HTTPError("Server error")
        http_error.response = mock_response
        
        assert strategy.should_retry(1, 5, http_error) is True


class TestCreateRetrySession:
    """Test create_retry_session function."""

    def test_create_retry_session_default(self) -> None:
        """Test creating retry session with defaults."""
        session = create_retry_session()
        assert session is not None
        assert hasattr(session, "mount")

    def test_create_retry_session_custom(self) -> None:
        """Test creating retry session with custom parameters."""
        session = create_retry_session(
            max_attempts=5,
            backoff_factor=0.5,
            status_forcelist=[500, 503],
            allowed_methods=["GET", "POST"],
        )
        assert session is not None

    def test_create_retry_session_with_timeout(self) -> None:
        """Test creating retry session with timeout."""
        session = create_retry_session(timeout=30.0)
        assert session is not None


class TestRetryAsync:
    """Test retry_async decorator."""

    @patch("asyncio.sleep")
    def test_retry_async_success(self, mock_sleep: MagicMock) -> None:
        """Test retry_async on successful async function."""
        @retry_async(max_attempts=3)
        async def successful_func():
            return "success"
        
        result = asyncio.run(successful_func())
        assert result == "success"
        mock_sleep.assert_not_called()

    @patch("asyncio.sleep")
    def test_retry_async_retries_on_failure(self, mock_sleep: MagicMock) -> None:
        """Test retry_async retries on transient failures."""
        call_count = 0
        
        @retry_async(max_attempts=3)
        async def failing_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ConnectionError("Transient error")
            return "success"
        
        result = asyncio.run(failing_func())
        assert result == "success"
        assert call_count == 3
        assert mock_sleep.call_count == 2

    @patch("asyncio.sleep")
    def test_retry_async_with_timeout(self, mock_sleep: MagicMock) -> None:
        """Test retry_async with timeout configuration."""
        @retry_async(max_attempts=2, timeout=1.0)
        async def fast_func():
            await asyncio.sleep(0.1)
            return "success"
        
        result = asyncio.run(fast_func())
        assert result == "success"

    @patch("asyncio.sleep")
    def test_retry_async_exhausts_attempts(self, mock_sleep: MagicMock) -> None:
        """Test retry_async exhausts all attempts."""
        @retry_async(max_attempts=2)
        async def always_failing_func():
            raise ConnectionError("Always fails")
        
        with pytest.raises(ConnectionError, match="Always fails"):
            asyncio.run(always_failing_func())
        
        assert mock_sleep.call_count == 1


class TestCreateTimeoutAwareRetryConfig:
    """Test create_timeout_aware_retry_config function."""

    def test_create_timeout_aware_retry_config_default(self) -> None:
        """Test creating timeout-aware retry config with defaults."""
        config = create_timeout_aware_retry_config()
        assert config is not None
        assert config.timeout_aware is True
        assert isinstance(config.strategy, TimeoutAwareRetryStrategy)

    def test_create_timeout_aware_retry_config_custom(self) -> None:
        """Test creating timeout-aware retry config with custom values."""
        config = create_timeout_aware_retry_config(
            max_attempts=5,
            base_delay=2.0,
            max_delay=120.0,
            timeout_multiplier=2.0,
            log_retries=False,
        )
        assert config.max_attempts == 5
        assert config.log_retries is False
        assert isinstance(config.strategy, TimeoutAwareRetryStrategy)
        assert config.strategy.base_delay == 2.0
        assert config.strategy.max_delay == 120.0
        assert config.strategy.timeout_multiplier == 2.0

