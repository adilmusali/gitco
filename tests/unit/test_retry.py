"""Tests for GitCo retry utilities."""

import pytest

from gitco.utils.retry import (
    DEFAULT_RETRY_CONFIG,
    ExponentialBackoff,
    LinearBackoff,
    RetryConfig,
    TimeoutAwareRetryStrategy,
    with_retry,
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

    def test_with_retry_retries_on_failure(self) -> None:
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


class TestDEFAULT_RETRY_CONFIG:
    """Test DEFAULT_RETRY_CONFIG constant."""

    def test_default_retry_config_exists(self) -> None:
        """Test that DEFAULT_RETRY_CONFIG is defined."""
        assert DEFAULT_RETRY_CONFIG is not None
        assert hasattr(DEFAULT_RETRY_CONFIG, "max_attempts")
        assert hasattr(DEFAULT_RETRY_CONFIG, "strategy")

