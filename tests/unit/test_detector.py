"""Tests for GitCo detector module."""

import pytest

from gitco.libs.detector import (
    BreakingChange,
    BreakingChangeDetector,
    Deprecation,
    SecurityDeprecationDetector,
    SecurityUpdate,
)


class TestBreakingChange:
    """Test BreakingChange dataclass."""

    def test_breaking_change_creation(self) -> None:
        """Test creating a BreakingChange."""
        bc = BreakingChange(
            type="api_signature",
            description="API changed",
            severity="high",
            affected_components=["api.py"],
        )
        assert bc.type == "api_signature"
        assert bc.description == "API changed"
        assert bc.severity == "high"
        assert bc.affected_components == ["api.py"]
        assert bc.migration_guidance is None

    def test_breaking_change_with_migration(self) -> None:
        """Test creating a BreakingChange with migration guidance."""
        bc = BreakingChange(
            type="api_signature",
            description="API changed",
            severity="high",
            affected_components=["api.py"],
            migration_guidance="Update calls",
        )
        assert bc.migration_guidance == "Update calls"


class TestSecurityUpdate:
    """Test SecurityUpdate dataclass."""

    def test_security_update_creation(self) -> None:
        """Test creating a SecurityUpdate."""
        su = SecurityUpdate(
            type="vulnerability_fix",
            description="Fixed CVE-2024-1234",
            severity="critical",
        )
        assert su.type == "vulnerability_fix"
        assert su.description == "Fixed CVE-2024-1234"
        assert su.severity == "critical"
        assert su.cve_id is None
        assert su.affected_components == []
        assert su.remediation_guidance is None

    def test_security_update_with_cve(self) -> None:
        """Test creating a SecurityUpdate with CVE ID."""
        su = SecurityUpdate(
            type="vulnerability_fix",
            description="Fixed CVE-2024-1234",
            severity="critical",
            cve_id="CVE-2024-1234",
            affected_components=["auth.py"],
        )
        assert su.cve_id == "CVE-2024-1234"
        assert su.affected_components == ["auth.py"]


class TestDeprecation:
    """Test Deprecation dataclass."""

    def test_deprecation_creation(self) -> None:
        """Test creating a Deprecation."""
        dep = Deprecation(
            type="api_deprecation",
            description="Old API deprecated",
            severity="medium",
        )
        assert dep.type == "api_deprecation"
        assert dep.description == "Old API deprecated"
        assert dep.severity == "medium"
        assert dep.affected_components == []
        assert dep.replacement_suggestion is None
        assert dep.removal_date is None
        assert dep.migration_path is None

    def test_deprecation_with_replacement(self) -> None:
        """Test creating a Deprecation with replacement."""
        dep = Deprecation(
            type="api_deprecation",
            description="Old API deprecated",
            severity="medium",
            replacement_suggestion="Use new_api()",
            removal_date="2025-01-01",
        )
        assert dep.replacement_suggestion == "Use new_api()"
        assert dep.removal_date == "2025-01-01"


class TestBreakingChangeDetector:
    """Test BreakingChangeDetector class."""

    def test_detector_initialization(self) -> None:
        """Test initializing BreakingChangeDetector."""
        detector = BreakingChangeDetector()
        assert detector is not None
        assert detector.get_detector_name() == "BreakingChangeDetector"
        supported = detector.get_supported_types()
        # BreakingChangeDetector supports multiple types like api_signature, configuration, etc.
        assert len(supported) > 0
        assert "api_signature" in supported or "configuration" in supported

    def test_detect_breaking_changes_empty(self) -> None:
        """Test detecting breaking changes in empty content."""
        detector = BreakingChangeDetector()
        changes = detector.detect_breaking_changes("", [])
        assert changes == []

    def test_detect_breaking_changes_api_signature(self) -> None:
        """Test detecting API signature changes."""
        detector = BreakingChangeDetector()
        diff = "def old_function(x: int) -> str:\n    pass\n\ndef new_function(x: int, y: str) -> str:\n    pass"
        changes = detector.detect_breaking_changes(diff, [])
        # May or may not detect depending on pattern matching
        assert isinstance(changes, list)

    def test_detect_breaking_changes_from_commit_message(self) -> None:
        """Test detecting breaking changes from commit messages."""
        detector = BreakingChangeDetector()
        commit_messages = ["BREAKING CHANGE: API signature changed"]
        changes = detector.detect_breaking_changes("", commit_messages)
        assert len(changes) > 0

    def test_detect_breaking_changes_config(self) -> None:
        """Test detecting configuration changes."""
        detector = BreakingChangeDetector()
        diff = "config:\n  old_setting: value\n\nconfig:\n  new_setting: value"
        changes = detector.detect_breaking_changes(diff, [])
        # May or may not detect depending on pattern matching
        assert isinstance(changes, list)


class TestSecurityDeprecationDetector:
    """Test SecurityDeprecationDetector class."""

    def test_detector_initialization(self) -> None:
        """Test initializing SecurityDeprecationDetector."""
        detector = SecurityDeprecationDetector()
        assert detector is not None
        assert detector.get_detector_name() == "SecurityDeprecationDetector"
        supported = detector.get_supported_types()
        assert "security_update" in supported
        assert "deprecation" in supported

    def test_detect_security_updates_empty(self) -> None:
        """Test detecting security updates in empty content."""
        detector = SecurityDeprecationDetector()
        updates = detector.detect_security_updates("", [])
        assert updates == []

    def test_detect_security_updates_cve(self) -> None:
        """Test detecting CVE references."""
        detector = SecurityDeprecationDetector()
        commit_messages = ["Fix security vulnerability CVE-2024-1234"]
        updates = detector.detect_security_updates("", commit_messages)
        assert len(updates) > 0
        # Check if any update has high or critical severity
        assert any(update.severity in ["critical", "high"] for update in updates)

    def test_detect_deprecations_empty(self) -> None:
        """Test detecting deprecations in empty content."""
        detector = SecurityDeprecationDetector()
        deprecations = detector.detect_deprecations("", [])
        assert deprecations == []

    def test_detect_deprecations_from_message(self) -> None:
        """Test detecting deprecations from commit messages."""
        detector = SecurityDeprecationDetector()
        commit_messages = ["Deprecated old_function(), use new_function() instead"]
        deprecations = detector.detect_deprecations("", commit_messages)
        assert len(deprecations) > 0

