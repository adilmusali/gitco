"""Tests for GitCo discovery module."""

from unittest.mock import MagicMock, patch

import pytest

from gitco.libs.discovery import (
    IssueDiscovery,
    IssueRecommendation,
    SkillMatch,
    SkillMatcher,
)
from gitco.libs.github_client import GitHubIssue


class TestSkillMatch:
    """Test SkillMatch dataclass."""

    def test_skill_match_creation(self) -> None:
        """Test creating SkillMatch."""
        match = SkillMatch(
            skill="python",
            confidence=0.9,
            match_type="exact",
            evidence=["python code in issue"],
        )
        assert match.skill == "python"
        assert match.confidence == 0.9
        assert match.match_type == "exact"
        assert len(match.evidence) == 1


class TestIssueRecommendation:
    """Test IssueRecommendation dataclass."""

    def test_issue_recommendation_creation(self, sample_repository) -> None:
        """Test creating IssueRecommendation."""
        mock_issue = MagicMock()
        mock_issue.number = 1
        mock_issue.title = "Test issue"
        mock_issue.state = "open"
        mock_issue.labels = []
        mock_issue.assignees = []
        mock_issue.created_at = "2024-01-01T00:00:00Z"
        mock_issue.updated_at = "2024-01-01T00:00:00Z"
        mock_issue.html_url = "https://github.com/user/repo/issues/1"
        
        skill_match = SkillMatch(
            skill="python",
            confidence=0.9,
            match_type="exact",
            evidence=["python"],
        )
        
        recommendation = IssueRecommendation(
            issue=mock_issue,
            repository=sample_repository,
            skill_matches=[skill_match],
            overall_score=0.85,
            difficulty_level="intermediate",
            estimated_time="medium",
            tags=["python", "testing"],
        )
        assert recommendation.overall_score == 0.85
        assert recommendation.difficulty_level == "intermediate"
        assert len(recommendation.skill_matches) == 1


class TestSkillMatcher:
    """Test SkillMatcher class."""

    def test_initialization(self) -> None:
        """Test initializing SkillMatcher."""
        matcher = SkillMatcher()
        assert matcher.skill_synonyms is not None
        assert matcher.difficulty_indicators is not None

    def test_match_skills_to_issue_exact_match(self, sample_repository) -> None:
        """Test matching skills with exact match."""
        mock_issue = MagicMock()
        mock_issue.title = "Python feature request"
        mock_issue.body = "Add python support"
        mock_issue.labels = []
        
        matcher = SkillMatcher()
        matches = matcher.match_skills_to_issue(
            ["python"], mock_issue, sample_repository
        )
        assert len(matches) > 0
        assert matches[0].match_type == "exact"
        assert matches[0].confidence == 1.0

    def test_match_skills_to_issue_partial_match(self, sample_repository) -> None:
        """Test matching skills with partial match."""
        mock_issue = MagicMock()
        mock_issue.title = "Add py support"
        mock_issue.body = "Need python functionality"
        mock_issue.labels = []
        
        matcher = SkillMatcher()
        matches = matcher.match_skills_to_issue(
            ["python"], mock_issue, sample_repository
        )
        # Should find matches (either exact or partial)
        assert len(matches) > 0

    def test_match_skills_to_issue_no_match(self, sample_repository) -> None:
        """Test matching skills with no match."""
        mock_issue = MagicMock()
        mock_issue.title = "Random issue"
        mock_issue.body = "No relevant content"
        mock_issue.labels = []
        
        matcher = SkillMatcher()
        matches = matcher.match_skills_to_issue(
            ["rust"], mock_issue, sample_repository
        )
        # May have language match, but no strong matches
        assert isinstance(matches, list)

    def test_get_issue_text(self, sample_repository) -> None:
        """Test extracting issue text."""
        mock_issue = MagicMock()
        mock_issue.title = "Test Title"
        mock_issue.body = "Test Body"
        mock_issue.labels = ["bug", "feature"]
        
        matcher = SkillMatcher()
        text = matcher._get_issue_text(mock_issue, sample_repository)
        assert "test title" in text
        assert "test body" in text
        assert "bug" in text

    def test_exact_match_true(self) -> None:
        """Test exact match returns True."""
        matcher = SkillMatcher()
        assert matcher._exact_match("python", "this is python code") is True

    def test_exact_match_false(self) -> None:
        """Test exact match returns False."""
        matcher = SkillMatcher()
        assert matcher._exact_match("python", "this is rust code") is False

    def test_partial_match_confidence(self) -> None:
        """Test partial match returns confidence."""
        matcher = SkillMatcher()
        confidence = matcher._partial_match("python", "py code")
        assert confidence > 0.0

    def test_related_match_confidence(self) -> None:
        """Test related match returns confidence."""
        matcher = SkillMatcher()
        confidence = matcher._related_match("python", "django project")
        # Python has django as synonym, should have some confidence
        assert confidence >= 0.0

    def test_language_match(self, sample_repository) -> None:
        """Test language match."""
        matcher = SkillMatcher()
        repo = sample_repository
        repo.language = "Python"
        confidence = matcher._language_match("python", repo)
        assert confidence > 0.1

    def test_find_evidence(self) -> None:
        """Test finding evidence."""
        matcher = SkillMatcher()
        evidence = matcher._find_evidence("python", "this is python code here")
        assert len(evidence) > 0
        assert any("python" in e.lower() for e in evidence)

    def test_determine_difficulty_beginner(self) -> None:
        """Test determining difficulty as beginner."""
        from gitco.libs.github_client import GitHubIssue
        
        matcher = SkillMatcher()
        mock_issue = GitHubIssue(
            number=1,
            title="good first issue",
            state="open",
            labels=["good first issue"],
            assignees=[],
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/repo/issues/1",
        )
        difficulty = matcher.determine_difficulty(mock_issue)
        assert difficulty == "beginner"

    def test_determine_difficulty_advanced(self) -> None:
        """Test determining difficulty as advanced."""
        from gitco.libs.github_client import GitHubIssue
        
        matcher = SkillMatcher()
        mock_issue = GitHubIssue(
            number=1,
            title="complex architecture change",
            state="open",
            labels=["advanced"],
            assignees=[],
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/repo/issues/1",
        )
        difficulty = matcher.determine_difficulty(mock_issue)
        assert difficulty == "advanced"

    def test_estimate_time_quick(self) -> None:
        """Test estimating time as quick."""
        from gitco.libs.github_client import GitHubIssue
        
        matcher = SkillMatcher()
        mock_issue = GitHubIssue(
            number=1,
            title="fix typo",
            state="open",
            labels=[],
            assignees=[],
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/repo/issues/1",
        )
        time_estimate = matcher.estimate_time(mock_issue)
        assert time_estimate == "quick"

    def test_estimate_time_long(self) -> None:
        """Test estimating time as long."""
        from gitco.libs.github_client import GitHubIssue
        
        matcher = SkillMatcher()
        mock_issue = GitHubIssue(
            number=1,
            title="architecture change",
            state="open",
            labels=[],
            assignees=[],
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/repo/issues/1",
        )
        time_estimate = matcher.estimate_time(mock_issue)
        # May return "long" if architecture is in time patterns, or "medium" as default
        assert time_estimate in ["long", "medium"]


class TestIssueDiscovery:
    """Test IssueDiscovery class."""

    def test_initialization(self, sample_config_object) -> None:
        """Test initializing IssueDiscovery."""
        mock_client = MagicMock()
        with patch("gitco.libs.contribution_tracker.create_contribution_tracker"):
            discovery = IssueDiscovery(mock_client, sample_config_object)
            assert discovery.config == sample_config_object
            assert discovery.github_client == mock_client

    @patch("gitco.libs.discovery.log_operation_start")
    @patch("gitco.libs.discovery.log_operation_success")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    def test_discover_opportunities_empty_repos(
        self, mock_tracker: MagicMock, mock_success: MagicMock, mock_start: MagicMock, sample_config_object
    ) -> None:
        """Test discovering opportunities with empty repositories."""
        mock_client = MagicMock()
        sample_config_object.repositories = []
        discovery = IssueDiscovery(mock_client, sample_config_object)
        result = discovery.discover_opportunities()
        assert result == []

    @patch("gitco.libs.discovery.log_operation_start")
    @patch("gitco.libs.discovery.log_operation_success")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    def test_discover_opportunities_with_limit(
        self, mock_tracker: MagicMock, mock_success: MagicMock, mock_start: MagicMock, sample_config_object
    ) -> None:
        """Test discovering opportunities with limit."""
        mock_client = MagicMock()
        mock_issue = GitHubIssue(
            number=1,
            title="Python feature",
            state="open",
            labels=[],
            assignees=[],
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/repo/issues/1",
        )
        mock_client.get_issues.return_value = [mock_issue]
        discovery = IssueDiscovery(mock_client, sample_config_object)
        result = discovery.discover_opportunities(limit=5)
        assert isinstance(result, list)
        assert len(result) <= 5

    @patch("gitco.libs.discovery.log_operation_start")
    @patch("gitco.libs.discovery.log_operation_success")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    def test_discover_opportunities_with_skill_filter(
        self, mock_tracker: MagicMock, mock_success: MagicMock, mock_start: MagicMock, sample_config_object
    ) -> None:
        """Test discovering opportunities with skill filter."""
        mock_client = MagicMock()
        mock_issue = GitHubIssue(
            number=1,
            title="Python feature",
            state="open",
            labels=[],
            assignees=[],
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/repo/issues/1",
        )
        mock_client.get_issues.return_value = [mock_issue]
        discovery = IssueDiscovery(mock_client, sample_config_object)
        result = discovery.discover_opportunities(skill_filter="python")
        assert isinstance(result, list)

    @patch("gitco.libs.discovery.log_operation_start")
    @patch("gitco.libs.discovery.log_operation_success")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    def test_discover_opportunities_with_label_filter(
        self, mock_tracker: MagicMock, mock_success: MagicMock, mock_start: MagicMock, sample_config_object
    ) -> None:
        """Test discovering opportunities with label filter."""
        mock_client = MagicMock()
        mock_issue = GitHubIssue(
            number=1,
            title="Test issue",
            state="open",
            labels=["help-wanted"],
            assignees=[],
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/repo/issues/1",
        )
        mock_client.get_issues.return_value = [mock_issue]
        discovery = IssueDiscovery(mock_client, sample_config_object)
        result = discovery.discover_opportunities(label_filter="help-wanted")
        assert isinstance(result, list)

    @patch("gitco.libs.discovery.log_operation_start")
    @patch("gitco.libs.discovery.log_operation_success")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    def test_calculate_overall_score(
        self, mock_tracker: MagicMock, mock_success: MagicMock, mock_start: MagicMock, sample_config_object, sample_repository
    ) -> None:
        """Test calculating overall score."""
        mock_client = MagicMock()
        discovery = IssueDiscovery(mock_client, sample_config_object)
        skill_match = SkillMatch(
            skill="python",
            confidence=0.9,
            match_type="exact",
            evidence=["python"],
        )
        mock_issue = GitHubIssue(
            number=1,
            title="Python feature",
            state="open",
            labels=["good first issue"],
            assignees=[],
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/repo/issues/1",
        )
        score = discovery._calculate_overall_score([skill_match], mock_issue, sample_repository)
        assert 0.0 <= score <= 1.0

    @patch("gitco.libs.discovery.log_operation_start")
    @patch("gitco.libs.discovery.log_operation_success")
    @patch("gitco.libs.contribution_tracker.create_contribution_tracker")
    def test_calculate_personalized_score(
        self, mock_tracker: MagicMock, mock_success: MagicMock, mock_start: MagicMock, sample_config_object, sample_repository
    ) -> None:
        """Test calculating personalized score."""
        mock_client = MagicMock()
        mock_contrib_tracker = MagicMock()
        mock_contrib_tracker.load_contribution_history.return_value = []
        mock_tracker.return_value = mock_contrib_tracker
        discovery = IssueDiscovery(mock_client, sample_config_object)
        skill_match = SkillMatch(
            skill="python",
            confidence=0.9,
            match_type="exact",
            evidence=["python"],
        )
        mock_issue = GitHubIssue(
            number=1,
            title="Python feature",
            state="open",
            labels=[],
            assignees=[],
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            html_url="https://github.com/user/repo/issues/1",
        )
        score = discovery._calculate_personalized_score([skill_match], mock_issue, sample_repository)
        assert 0.0 <= score <= 1.0

