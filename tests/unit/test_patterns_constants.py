"""Tests for GitCo pattern constants."""

import pytest

from gitco.patterns.constants import (
    API_PATTERNS,
    BREAKING_CHANGE_PATTERNS,
    DEPRECATION_PATTERNS,
    DIFFICULTY_INDICATORS,
    SECURITY_PATTERNS,
    SKILL_SYNONYMS,
    TIME_PATTERNS,
    get_all_patterns,
    get_patterns_for_type,
)


class TestSkillSynonyms:
    """Test SKILL_SYNONYMS constant."""

    def test_skill_synonyms_is_dict(self) -> None:
        """Test that SKILL_SYNONYMS is a dictionary."""
        assert isinstance(SKILL_SYNONYMS, dict)
        assert len(SKILL_SYNONYMS) > 0

    def test_python_synonyms(self) -> None:
        """Test Python skill synonyms."""
        assert "python" in SKILL_SYNONYMS
        assert "py" in SKILL_SYNONYMS["python"]
        assert "django" in SKILL_SYNONYMS["python"]

    def test_javascript_synonyms(self) -> None:
        """Test JavaScript skill synonyms."""
        assert "javascript" in SKILL_SYNONYMS
        assert "js" in SKILL_SYNONYMS["javascript"]
        assert "react" in SKILL_SYNONYMS["javascript"]


class TestDifficultyIndicators:
    """Test DIFFICULTY_INDICATORS constant."""

    def test_difficulty_indicators_is_dict(self) -> None:
        """Test that DIFFICULTY_INDICATORS is a dictionary."""
        assert isinstance(DIFFICULTY_INDICATORS, dict)
        assert "beginner" in DIFFICULTY_INDICATORS
        assert "intermediate" in DIFFICULTY_INDICATORS
        assert "advanced" in DIFFICULTY_INDICATORS

    def test_beginner_indicators(self) -> None:
        """Test beginner difficulty indicators."""
        assert "good first issue" in DIFFICULTY_INDICATORS["beginner"]
        assert "beginner-friendly" in DIFFICULTY_INDICATORS["beginner"]

    def test_advanced_indicators(self) -> None:
        """Test advanced difficulty indicators."""
        assert "expert" in DIFFICULTY_INDICATORS["advanced"]
        assert "complex" in DIFFICULTY_INDICATORS["advanced"]


class TestTimePatterns:
    """Test TIME_PATTERNS constant."""

    def test_time_patterns_is_dict(self) -> None:
        """Test that TIME_PATTERNS is a dictionary."""
        assert isinstance(TIME_PATTERNS, dict)
        assert "quick" in TIME_PATTERNS
        assert "medium" in TIME_PATTERNS
        assert "long" in TIME_PATTERNS

    def test_quick_patterns(self) -> None:
        """Test quick time patterns."""
        assert "typo" in TIME_PATTERNS["quick"]
        assert "documentation" in TIME_PATTERNS["quick"]


class TestBreakingChangePatterns:
    """Test BREAKING_CHANGE_PATTERNS constant."""

    def test_breaking_change_patterns_is_dict(self) -> None:
        """Test that BREAKING_CHANGE_PATTERNS is a dictionary."""
        assert isinstance(BREAKING_CHANGE_PATTERNS, dict)
        assert "api_signature" in BREAKING_CHANGE_PATTERNS
        assert "configuration" in BREAKING_CHANGE_PATTERNS

    def test_api_signature_patterns(self) -> None:
        """Test API signature patterns."""
        patterns = BREAKING_CHANGE_PATTERNS["api_signature"]
        assert len(patterns) > 0
        assert any("def" in p for p in patterns)


class TestDeprecationPatterns:
    """Test DEPRECATION_PATTERNS constant."""

    def test_deprecation_patterns_is_dict(self) -> None:
        """Test that DEPRECATION_PATTERNS is a dictionary."""
        assert isinstance(DEPRECATION_PATTERNS, dict)
        assert len(DEPRECATION_PATTERNS) > 0


class TestSecurityPatterns:
    """Test SECURITY_PATTERNS constant."""

    def test_security_patterns_is_dict(self) -> None:
        """Test that SECURITY_PATTERNS is a dictionary."""
        assert isinstance(SECURITY_PATTERNS, dict)
        assert len(SECURITY_PATTERNS) > 0


class TestAPIPatterns:
    """Test API_PATTERNS constant."""

    def test_api_patterns_is_list(self) -> None:
        """Test that API_PATTERNS is a list."""
        assert isinstance(API_PATTERNS, list)
        assert len(API_PATTERNS) > 0


class TestPatternFunctions:
    """Test pattern utility functions."""

    def test_get_patterns_for_type_breaking_change(self) -> None:
        """Test get_patterns_for_type with breaking_change."""
        patterns = get_patterns_for_type("breaking_change")
        assert isinstance(patterns, list)
        assert len(patterns) > 0

    def test_get_patterns_for_type_deprecation(self) -> None:
        """Test get_patterns_for_type with deprecation."""
        patterns = get_patterns_for_type("deprecation")
        assert isinstance(patterns, list)
        assert len(patterns) > 0

    def test_get_patterns_for_type_security(self) -> None:
        """Test get_patterns_for_type with security."""
        patterns = get_patterns_for_type("security")
        assert isinstance(patterns, list)
        assert len(patterns) > 0

    def test_get_patterns_for_type_api(self) -> None:
        """Test get_patterns_for_type with api."""
        patterns = get_patterns_for_type("api")
        assert isinstance(patterns, list)

    def test_get_patterns_for_type_invalid(self) -> None:
        """Test get_patterns_for_type with invalid type."""
        patterns = get_patterns_for_type("invalid_type")
        assert patterns == []

    def test_get_all_patterns(self) -> None:
        """Test get_all_patterns function."""
        all_patterns = get_all_patterns()
        assert isinstance(all_patterns, dict)
        assert len(all_patterns) > 0
        assert "breaking_change" in all_patterns
        assert "deprecation" in all_patterns
        assert "security" in all_patterns

    def test_get_patterns_for_type_configuration(self) -> None:
        """Test get_patterns_for_type with configuration."""
        from gitco.patterns.constants import CONFIGURATION_PATTERNS, get_patterns_for_type
        patterns = get_patterns_for_type("configuration")
        assert patterns == CONFIGURATION_PATTERNS

    def test_get_patterns_for_type_database(self) -> None:
        """Test get_patterns_for_type with database."""
        from gitco.patterns.constants import DATABASE_PATTERNS, get_patterns_for_type
        patterns = get_patterns_for_type("database")
        assert patterns == DATABASE_PATTERNS

    def test_get_patterns_for_type_dependency(self) -> None:
        """Test get_patterns_for_type with dependency."""
        from gitco.patterns.constants import DEPENDENCY_PATTERNS, get_patterns_for_type
        patterns = get_patterns_for_type("dependency")
        assert patterns == DEPENDENCY_PATTERNS

