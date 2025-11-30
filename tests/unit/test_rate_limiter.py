"""Tests for GitCo rate limiter utilities."""

import time
from unittest.mock import MagicMock, patch

import pytest

from gitco.utils.rate_limiter import RateLimitConfig, RateLimiter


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

