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

    def test_get_analysis_prompt_breaking_change_with_migration_guidance(self) -> None:
        """Test getting analysis prompt with breaking change that has migration guidance."""
        manager = PromptManager()
        breaking_change = BreakingChange(
            type="api_signature",
            description="API changed",
            severity="high",
            affected_components=["api.py"],
        )
        # Add migration_guidance attribute
        breaking_change.migration_guidance = "Use new_api() instead"
        
        prompt = manager.get_analysis_prompt(
            repository_name="test-repo",
            repository_fork="https://github.com/user/test-repo",
            repository_upstream="https://github.com/owner/test-repo",
            repository_skills=["python"],
            commit_messages=["BREAKING CHANGE"],
            diff_content="diff --git a/file.py",
            diff_analysis="Changed file",
            breaking_changes=[breaking_change],
            security_updates=[],
            deprecations=[],
        )
        assert prompt is not None
        assert "Use new_api() instead" in prompt

    def test_get_analysis_prompt_security_update_with_affected_components(self) -> None:
        """Test getting analysis prompt with security update that has affected components."""
        manager = PromptManager()
        security_update = SecurityUpdate(
            type="vulnerability_fix",
            description="Fixed CVE-2024-1234",
            severity="critical",
            cve_id="CVE-2024-1234",
            affected_components=["auth.py", "session.py"],
        )
        # Add remediation_guidance attribute
        security_update.remediation_guidance = "Update immediately"
        
        prompt = manager.get_analysis_prompt(
            repository_name="test-repo",
            repository_fork="https://github.com/user/test-repo",
            repository_upstream="https://github.com/owner/test-repo",
            repository_skills=["python"],
            commit_messages=["Security fix"],
            diff_content="diff --git a/file.py",
            diff_analysis="Fixed vulnerability",
            breaking_changes=[],
            security_updates=[security_update],
            deprecations=[],
        )
        assert prompt is not None
        assert "auth.py" in prompt
        assert "session.py" in prompt
        assert "Update immediately" in prompt

    def test_get_analysis_prompt_deprecation_with_all_attributes(self) -> None:
        """Test getting analysis prompt with deprecation that has all optional attributes."""
        manager = PromptManager()
        deprecation = Deprecation(
            type="api_deprecation",
            description="Old API deprecated",
            severity="medium",
            replacement_suggestion="Use new_api()",
            affected_components=["old_api.py"],
        )
        # Add optional attributes
        deprecation.removal_date = "2024-12-31"
        deprecation.migration_path = "Migrate to new_api()"
        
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
            deprecations=[deprecation],
        )
        assert prompt is not None
        assert "2024-12-31" in prompt
        assert "Migrate to new_api()" in prompt
        assert "old_api.py" in prompt

    def test_get_analysis_prompt_no_skills(self) -> None:
        """Test getting analysis prompt with no repository skills."""
        manager = PromptManager()
        prompt = manager.get_analysis_prompt(
            repository_name="test-repo",
            repository_fork="https://github.com/user/test-repo",
            repository_upstream="https://github.com/owner/test-repo",
            repository_skills=[],  # Empty skills
            commit_messages=["Test commit"],
            diff_content="diff --git a/file.py",
            diff_analysis="Changed file",
            breaking_changes=[],
            security_updates=[],
            deprecations=[],
        )
        assert prompt is not None
        assert "Not specified" in prompt or "Skills" in prompt

    def test_get_analysis_prompt_breaking_change_no_migration_guidance(self) -> None:
        """Test getting analysis prompt with breaking change without migration guidance."""
        manager = PromptManager()
        breaking_change = BreakingChange(
            type="api_signature",
            description="API changed",
            severity="high",
            affected_components=["api.py"],
        )
        # No migration_guidance attribute
        
        prompt = manager.get_analysis_prompt(
            repository_name="test-repo",
            repository_fork="https://github.com/user/test-repo",
            repository_upstream="https://github.com/owner/test-repo",
            repository_skills=["python"],
            commit_messages=["BREAKING CHANGE"],
            diff_content="diff --git a/file.py",
            diff_analysis="Changed file",
            breaking_changes=[breaking_change],
            security_updates=[],
            deprecations=[],
        )
        assert prompt is not None
        assert "API changed" in prompt

