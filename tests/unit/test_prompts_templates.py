"""Tests for GitCo prompt templates module."""

import pytest

from gitco.libs.detector import BreakingChange, Deprecation, SecurityUpdate
from gitco.prompts import PromptManager


class TestPromptManager:
    """Test PromptManager class."""

    def test_prompt_manager_initialization(self) -> None:
        """Test initializing PromptManager."""
        manager = PromptManager()
        assert manager is not None

    def test_get_system_prompt(self) -> None:
        """Test getting system prompt."""
        manager = PromptManager()
        prompt = manager.get_system_prompt()
        assert prompt is not None
        assert len(prompt) > 0
        assert "breaking change" in prompt.lower() or "breaking" in prompt.lower()

    def test_get_analysis_prompt_minimal(self) -> None:
        """Test getting analysis prompt with minimal data."""
        manager = PromptManager()
        prompt = manager.get_analysis_prompt(
            repository_name="test-repo",
            repository_fork="https://github.com/user/test-repo",
            repository_upstream="https://github.com/owner/test-repo",
            repository_skills=["python"],
            commit_messages=["Test commit"],
            diff_content="diff --git a/file.py",
            diff_analysis="Changed file",
            breaking_changes=[],
            security_updates=[],
            deprecations=[],
        )
        assert prompt is not None
        assert len(prompt) > 0
        assert "test-repo" in prompt

    def test_get_analysis_prompt_with_breaking_changes(self) -> None:
        """Test getting analysis prompt with breaking changes."""
        manager = PromptManager()
        breaking_changes = [
            BreakingChange(
                type="api_signature",
                description="API changed",
                severity="high",
                affected_components=["api.py"],
            )
        ]
        prompt = manager.get_analysis_prompt(
            repository_name="test-repo",
            repository_fork="https://github.com/user/test-repo",
            repository_upstream="https://github.com/owner/test-repo",
            repository_skills=["python"],
            commit_messages=["BREAKING CHANGE"],
            diff_content="diff --git a/file.py",
            diff_analysis="Changed file",
            breaking_changes=breaking_changes,
            security_updates=[],
            deprecations=[],
        )
        assert prompt is not None
        assert "API changed" in prompt

    def test_get_analysis_prompt_with_security_updates(self) -> None:
        """Test getting analysis prompt with security updates."""
        manager = PromptManager()
        security_updates = [
            SecurityUpdate(
                type="vulnerability_fix",
                description="Fixed CVE-2024-1234",
                severity="critical",
                cve_id="CVE-2024-1234",
            )
        ]
        prompt = manager.get_analysis_prompt(
            repository_name="test-repo",
            repository_fork="https://github.com/user/test-repo",
            repository_upstream="https://github.com/owner/test-repo",
            repository_skills=["python"],
            commit_messages=["Security fix"],
            diff_content="diff --git a/file.py",
            diff_analysis="Fixed vulnerability",
            breaking_changes=[],
            security_updates=security_updates,
            deprecations=[],
        )
        assert prompt is not None
        assert "CVE-2024-1234" in prompt

    def test_get_analysis_prompt_with_deprecations(self) -> None:
        """Test getting analysis prompt with deprecations."""
        manager = PromptManager()
        deprecations = [
            Deprecation(
                type="api_deprecation",
                description="Old API deprecated",
                severity="medium",
                replacement_suggestion="Use new_api()",
            )
        ]
        prompt = manager.get_analysis_prompt(
            repository_name="test-repo",
            repository_fork="https://github.com/user/test-repo",
            repository_upstream="https://github.com/owner/test-repo",
            repository_skills=["python"],
            commit_messages=["Deprecated API"],
            diff_content="diff --git a/file.py",
            diff_analysis="Deprecated function",
            breaking_changes=[],
            security_updates=[],
            deprecations=deprecations,
        )
        assert prompt is not None
        assert "Old API deprecated" in prompt

    def test_get_analysis_prompt_with_custom_prompt(self) -> None:
        """Test getting analysis prompt with custom prompt."""
        manager = PromptManager()
        prompt = manager.get_analysis_prompt(
            repository_name="test-repo",
            repository_fork="https://github.com/user/test-repo",
            repository_upstream="https://github.com/owner/test-repo",
            repository_skills=["python"],
            commit_messages=["Test commit"],
            diff_content="diff --git a/file.py",
            diff_analysis="Changed file",
            breaking_changes=[],
            security_updates=[],
            deprecations=[],
            custom_prompt="Focus on security implications",
        )
        assert prompt is not None
        assert "Focus on security implications" in prompt

