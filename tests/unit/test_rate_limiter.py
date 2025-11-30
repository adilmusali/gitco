"""Tests for GitCo rate limiter utilities."""

import time
from unittest.mock import MagicMock, patch

import pytest

from gitco.utils.rate_limiter import (
    RateLimitConfig,
    RateLimiter,
    get_rate_limiter,
    get_rate_limiter_status,
    reset_rate_limiters,
)


class TestRateLimitConfig:
    """Test RateLimitConfig dataclass."""

    def test_default_config(self) -> None:
        """Test default rate limit configuration."""
        config = RateLimitConfig()
        assert config.requests_per_minute == 60
        assert config.requests_per_hour == 1000
        assert config.burst_limit == 10
        assert config.min_interval == 0.1
        assert config.retry_after_header is None

    def test_custom_config(self) -> None:
        """Test custom rate limit configuration."""
        config = RateLimitConfig(
            requests_per_minute=30,
            requests_per_hour=500,
            burst_limit=5,
            min_interval=0.5,
            retry_after_header="Retry-After",
        )
        assert config.requests_per_minute == 30
        assert config.requests_per_hour == 500
        assert config.burst_limit == 5
        assert config.min_interval == 0.5
        assert config.retry_after_header == "Retry-After"


class TestRateLimiter:
    """Test RateLimiter class."""

    def test_initialization_default(self) -> None:
        """Test initializing rate limiter with default config."""
        limiter = RateLimiter(None)
        assert limiter.config.requests_per_minute == 60
        assert limiter.config.requests_per_hour == 1000

    def test_initialization_custom_config(self) -> None:
        """Test initializing rate limiter with custom config."""
        config = RateLimitConfig(requests_per_minute=30)
        limiter = RateLimiter(config)
        assert limiter.config.requests_per_minute == 30

    def test_wait_if_needed_no_wait(self) -> None:
        """Test wait_if_needed when no wait is needed."""
        config = RateLimitConfig(min_interval=0.01, requests_per_minute=1000)
        limiter = RateLimiter(config)
        start_time = time.time()
        limiter.wait_if_needed()
        elapsed = time.time() - start_time
        # Should be very fast (< 0.1s)
        assert elapsed < 0.1

    @patch("time.sleep")
    def test_wait_if_needed_min_interval(self, mock_sleep: MagicMock) -> None:
        """Test wait_if_needed respects minimum interval."""
        config = RateLimitConfig(min_interval=0.5)
        limiter = RateLimiter(config)
        
        # First call - no wait
        limiter.wait_if_needed()
        mock_sleep.assert_not_called()
        
        # Second call immediately - should wait
        with patch("time.time", return_value=time.time() + 0.1):
            limiter.wait_if_needed()
            mock_sleep.assert_called_once()

    def test_cleanup_old_requests(self) -> None:
        """Test cleanup of old request timestamps."""
        config = RateLimitConfig()
        limiter = RateLimiter(config)
        
        # Add old requests
        old_time = time.time() - 120  # 2 minutes ago
        limiter._request_times.append(old_time)
        limiter._request_times.append(old_time + 10)
        limiter._request_times.append(time.time())  # Current time
        
        limiter._cleanup_old_requests(time.time(), 60)
        
        # Only current request should remain
        assert len(limiter._request_times) == 1

    def test_update_from_response_headers_none(self) -> None:
        """Test update_from_response_headers with None headers."""
        limiter = RateLimiter(None)
        limiter.update_from_response_headers(None)
        # Should not crash

    def test_update_from_response_headers_github_style(self) -> None:
        """Test update_from_response_headers with GitHub-style headers."""
        limiter = RateLimiter(None)
        headers = {
            "X-RateLimit-Remaining": "100",
            "X-RateLimit-Reset": "1234567890",
            "X-RateLimit-Limit": "5000",
        }
        limiter.update_from_response_headers(headers)
        assert limiter._rate_limit_remaining == 100
        assert limiter._rate_limit_reset == 1234567890
        assert limiter._rate_limit_limit == 5000

    def test_update_from_response_headers_openai_style(self) -> None:
        """Test update_from_response_headers with OpenAI-style headers."""
        limiter = RateLimiter(None)
        headers = {
            "x-ratelimit-remaining-requests": "50",
            "x-ratelimit-reset-requests": "9876543210",
        }
        limiter.update_from_response_headers(headers)
        assert limiter._rate_limit_remaining == 50
        assert limiter._rate_limit_reset == 9876543210

    def test_update_from_response_headers_no_rate_limit(self) -> None:
        """Test update_from_response_headers with headers that don't contain rate limit info."""
        limiter = RateLimiter(None)
        headers = {"Content-Type": "application/json"}
        limiter.update_from_response_headers(headers)
        # Should not crash

    @patch("time.sleep")
    def test_handle_rate_limit_exceeded_github_style(self, mock_sleep: MagicMock) -> None:
        """Test handle_rate_limit_exceeded with GitHub-style headers."""
        import time
        limiter = RateLimiter(None)
        headers = {
            "X-RateLimit-Reset": str(int(time.time()) + 10),
        }
        limiter.handle_rate_limit_exceeded(headers)
        mock_sleep.assert_called_once()

    @patch("time.sleep")
    def test_handle_rate_limit_exceeded_retry_after(self, mock_sleep: MagicMock) -> None:
        """Test handle_rate_limit_exceeded with Retry-After header."""
        limiter = RateLimiter(None)
        headers = {
            "Retry-After": "30",
        }
        limiter.handle_rate_limit_exceeded(headers)
        mock_sleep.assert_called_once()

    @patch("time.sleep")
    def test_handle_rate_limit_exceeded_fallback(self, mock_sleep: MagicMock) -> None:
        """Test handle_rate_limit_exceeded falls back to 60s wait."""
        limiter = RateLimiter(None)
        headers = {}
        limiter.handle_rate_limit_exceeded(headers)
        mock_sleep.assert_called_once_with(60)

    def test_get_status(self) -> None:
        """Test getting rate limiter status."""
        limiter = RateLimiter(None)
        status = limiter.get_status()
        assert "requests_last_minute" in status
        assert "requests_last_hour" in status
        assert isinstance(status["requests_last_minute"], int)

    @patch("time.sleep")
    @patch("time.time")
    def test_wait_if_needed_per_minute_limit(self, mock_time: MagicMock, mock_sleep: MagicMock) -> None:
        """Test wait_if_needed enforces per-minute limit."""
        config = RateLimitConfig(requests_per_minute=2)
        limiter = RateLimiter(config)
        
        # Set up time to simulate multiple requests
        base_time = 1000.0
        mock_time.return_value = base_time
        
        # Make first request
        limiter.wait_if_needed()
        
        # Make second request (at limit)
        limiter.wait_if_needed()
        
        # Make third request - should wait
        mock_time.return_value = base_time + 1.0  # 1 second later
        limiter.wait_if_needed()
        
        # Should have slept to wait for minute limit
        assert mock_sleep.called

    @patch("time.sleep")
    @patch("time.time")
    def test_wait_if_needed_per_hour_limit(self, mock_time: MagicMock, mock_sleep: MagicMock) -> None:
        """Test wait_if_needed enforces per-hour limit."""
        config = RateLimitConfig(requests_per_hour=2)
        limiter = RateLimiter(config)
        
        base_time = 1000.0
        mock_time.return_value = base_time
        
        # Make requests up to limit
        limiter.wait_if_needed()
        limiter.wait_if_needed()
        
        # Make request that exceeds hour limit
        mock_time.return_value = base_time + 10.0
        limiter.wait_if_needed()
        
        # Should have slept
        assert mock_sleep.called

    @patch("time.sleep")
    @patch("time.time")
    def test_wait_if_needed_burst_limit(self, mock_time: MagicMock, mock_sleep: MagicMock) -> None:
        """Test wait_if_needed enforces burst limit."""
        config = RateLimitConfig(burst_limit=2)
        limiter = RateLimiter(config)
        
        base_time = 1000.0
        mock_time.return_value = base_time
        
        # Make requests within burst limit
        limiter.wait_if_needed()
        limiter.wait_if_needed()
        
        # Make request that exceeds burst limit (within 1 second)
        mock_time.return_value = base_time + 0.5
        limiter.wait_if_needed()
        
        # Should have slept for burst limit
        assert mock_sleep.called

    def test_update_from_response_headers_invalid_headers(self) -> None:
        """Test update_from_response_headers with invalid headers object."""
        limiter = RateLimiter(None)
        
        # Test with object that doesn't have 'get' method
        class InvalidHeaders:
            pass
        
        invalid_headers = InvalidHeaders()
        limiter.update_from_response_headers(invalid_headers)
        # Should not crash

    def test_update_from_response_headers_missing_values(self) -> None:
        """Test update_from_response_headers with missing header values."""
        limiter = RateLimiter(None)
        # Test with valid headers first
        headers = {
            "X-RateLimit-Remaining": "100",
            "X-RateLimit-Reset": "1234567890",
        }
        limiter.update_from_response_headers(headers)
        # Should handle gracefully
        
        # Test with missing keys (should not crash)
        headers2 = {}
        limiter.update_from_response_headers(headers2)
        # Should not crash

    @patch("time.sleep")
    def test_handle_rate_limit_exceeded_reset_time_passed(self, mock_sleep: MagicMock) -> None:
        """Test handle_rate_limit_exceeded when reset time has passed."""
        import time
        limiter = RateLimiter(None)
        headers = {
            "X-RateLimit-Reset": str(int(time.time()) - 10),  # 10 seconds ago
        }
        limiter.handle_rate_limit_exceeded(headers)
        # Should not sleep if reset time has passed
        mock_sleep.assert_not_called()

    def test_get_status_with_requests(self) -> None:
        """Test get_status with actual requests tracked."""
        limiter = RateLimiter(None)
        
        # Make some requests
        limiter.wait_if_needed()
        limiter.wait_if_needed()
        
        status = limiter.get_status()
        assert status["requests_last_minute"] >= 0
        assert status["requests_last_hour"] >= 0
        assert status["total_requests_tracked"] == 2
        assert "time_since_last_request" in status

    def test_get_status_no_requests(self) -> None:
        """Test get_status when no requests have been made."""
        limiter = RateLimiter(None)
        status = limiter.get_status()
        assert status["requests_last_minute"] == 0
        assert status["requests_last_hour"] == 0
        assert status["total_requests_tracked"] == 0
        assert status["time_since_last_request"] is None


class TestGetRateLimiter:
    """Test get_rate_limiter function."""

    def test_get_rate_limiter_github(self) -> None:
        """Test getting rate limiter for GitHub provider."""
        reset_rate_limiters()  # Clear any existing limiters
        limiter = get_rate_limiter("github")
        assert limiter is not None
        assert limiter.config.requests_per_minute == 30
        assert limiter.config.requests_per_hour == 5000

    def test_get_rate_limiter_openai(self) -> None:
        """Test getting rate limiter for OpenAI provider."""
        reset_rate_limiters()
        limiter = get_rate_limiter("openai")
        assert limiter is not None
        assert limiter.config.requests_per_minute == 60
        assert limiter.config.min_interval == 0.2

    def test_get_rate_limiter_default(self) -> None:
        """Test getting rate limiter for default provider."""
        reset_rate_limiters()
        limiter = get_rate_limiter("unknown_provider")
        assert limiter is not None
        assert limiter.config.requests_per_minute == 60
        assert limiter.config.requests_per_hour == 1000

    def test_get_rate_limiter_singleton(self) -> None:
        """Test that get_rate_limiter returns same instance for same provider."""
        reset_rate_limiters()
        limiter1 = get_rate_limiter("test_provider")
        limiter2 = get_rate_limiter("test_provider")
        assert limiter1 is limiter2


class TestGetRateLimiterStatus:
    """Test get_rate_limiter_status function."""

    def test_get_rate_limiter_status_specific_provider(self) -> None:
        """Test getting status for specific provider."""
        reset_rate_limiters()
        get_rate_limiter("test_provider")
        status = get_rate_limiter_status("test_provider")
        assert "test_provider" in status
        assert isinstance(status["test_provider"], dict)

    def test_get_rate_limiter_status_unknown_provider(self) -> None:
        """Test getting status for unknown provider."""
        reset_rate_limiters()
        status = get_rate_limiter_status("unknown_provider")
        assert status == {}

    def test_get_rate_limiter_status_all_providers(self) -> None:
        """Test getting status for all providers."""
        reset_rate_limiters()
        get_rate_limiter("github")
        get_rate_limiter("openai")
        status = get_rate_limiter_status()
        assert "github" in status
        assert "openai" in status
        assert isinstance(status["github"], dict)
        assert isinstance(status["openai"], dict)


class TestResetRateLimiters:
    """Test reset_rate_limiters function."""

    def test_reset_rate_limiters(self) -> None:
        """Test resetting all rate limiters."""
        # Create some limiters
        get_rate_limiter("github")
        get_rate_limiter("openai")
        
        # Reset
        reset_rate_limiters()
        
        # Verify they're gone
        status = get_rate_limiter_status()
        assert status == {}
        
        # Verify new instances are created
        limiter1 = get_rate_limiter("github")
        limiter2 = get_rate_limiter("github")
        assert limiter1 is limiter2  # Should be same instance

