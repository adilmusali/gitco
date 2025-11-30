"""Tests for GitCo contribution tracker module."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from gitco.libs.contribution_tracker import (
    Contribution,
    ContributionStats,
    ContributionTracker,
    create_contribution_tracker,
)


class TestContribution:
    """Test Contribution dataclass."""

    def test_contribution_creation_minimal(self) -> None:
        """Test creating a Contribution with minimal data."""
        contribution = Contribution(
            repository="user/repo",
            issue_number=1,
            issue_title="Test issue",
            issue_url="https://github.com/user/repo/issues/1",
            contribution_type="pr",
            status="open",
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
        )
        assert contribution.repository == "user/repo"
        assert contribution.issue_number == 1
        assert contribution.skills_used == []
        assert contribution.impact_score == 0.0

    def test_contribution_creation_full(self) -> None:
        """Test creating a Contribution with all fields."""
        contribution = Contribution(
            repository="user/repo",
            issue_number=2,
            issue_title="Full contribution",
            issue_url="https://github.com/user/repo/issues/2",
            contribution_type="pr",
            status="merged",
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-02T00:00:00Z",
            skills_used=["python", "testing"],
            impact_score=0.85,
            labels=["feature", "enhancement"],
            milestone="v1.0",
            assignees=["user1"],
            comments_count=5,
            reactions_count=3,
        )
        assert contribution.skills_used == ["python", "testing"]
        assert contribution.impact_score == 0.85
        assert contribution.comments_count == 5

    def test_contribution_to_dict(self) -> None:
        """Test converting Contribution to dictionary."""
        contribution = Contribution(
            repository="user/repo",
            issue_number=1,
            issue_title="Test",
            issue_url="https://github.com/user/repo/issues/1",
            contribution_type="pr",
            status="open",
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            skills_used=["python"],
            impact_score=0.8,
        )
        data = contribution.to_dict()
        assert data["repository"] == "user/repo"
        assert data["skills_used"] == ["python"]
        assert data["impact_score"] == 0.8

    def test_contribution_from_dict(self) -> None:
        """Test creating Contribution from dictionary."""
        data = {
            "repository": "user/repo",
            "issue_number": 1,
            "issue_title": "Test",
            "issue_url": "https://github.com/user/repo/issues/1",
            "contribution_type": "pr",
            "status": "open",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
            "skills_used": ["python"],
            "impact_score": 0.8,
        }
        contribution = Contribution.from_dict(data)
        assert contribution.repository == "user/repo"
        assert contribution.skills_used == ["python"]
        assert contribution.impact_score == 0.8


class TestContributionStats:
    """Test ContributionStats dataclass."""

    def test_contribution_stats_creation(self) -> None:
        """Test creating ContributionStats with defaults."""
        stats = ContributionStats()
        assert stats.total_contributions == 0
        assert stats.open_contributions == 0
        assert stats.skills_developed == set()
        assert stats.total_impact_score == 0.0

    def test_contribution_stats_with_data(self) -> None:
        """Test creating ContributionStats with data."""
        stats = ContributionStats(
            total_contributions=10,
            open_contributions=3,
            closed_contributions=5,
            merged_contributions=2,
            skills_developed={"python", "testing"},
            total_impact_score=5.0,
            average_impact_score=0.5,
        )
        assert stats.total_contributions == 10
        assert stats.skills_developed == {"python", "testing"}
        assert stats.average_impact_score == 0.5


class TestContributionTracker:
    """Test ContributionTracker class."""

    def test_initialization(self, sample_config_object) -> None:
        """Test initializing ContributionTracker."""
        tracker = ContributionTracker(sample_config_object, None)
        assert tracker.config == sample_config_object
        assert tracker.github_client is None

    def test_initialization_with_github_client(self, sample_config_object) -> None:
        """Test initializing ContributionTracker with GitHub client."""
        mock_client = MagicMock()
        tracker = ContributionTracker(sample_config_object, mock_client)
        assert tracker.github_client == mock_client

    def test_load_contribution_history_file_not_exists(self, sample_config_object, tmp_path: Path) -> None:
        """Test loading contribution history when file doesn't exist."""
        tracker = ContributionTracker(sample_config_object, None)
        tracker.history_file = tmp_path / "history.json"
        
        history = tracker.load_contribution_history()
        assert history == []

    def test_load_contribution_history_empty_file(self, sample_config_object, tmp_path: Path) -> None:
        """Test loading contribution history from empty file."""
        tracker = ContributionTracker(sample_config_object, None)
        tracker.history_file = tmp_path / "history.json"
        tracker.history_file.write_text('{"contributions": []}')
        
        history = tracker.load_contribution_history()
        assert history == []

    def test_load_contribution_history_with_data(self, sample_config_object, tmp_path: Path) -> None:
        """Test loading contribution history with data."""
        tracker = ContributionTracker(sample_config_object, None)
        tracker.history_file = tmp_path / "history.json"
        
        data = {
            "contributions": [
                {
                    "repository": "user/repo",
                    "issue_number": 1,
                    "issue_title": "Test",
                    "issue_url": "https://github.com/user/repo/issues/1",
                    "contribution_type": "pr",
                    "status": "open",
                    "created_at": "2024-01-01T00:00:00Z",
                    "updated_at": "2024-01-01T00:00:00Z",
                }
            ]
        }
        tracker.history_file.write_text(json.dumps(data))
        
        history = tracker.load_contribution_history()
        assert len(history) == 1
        assert history[0].repository == "user/repo"

    def test_save_contribution_history(self, sample_config_object, tmp_path: Path) -> None:
        """Test saving contribution history."""
        tracker = ContributionTracker(sample_config_object, None)
        tracker.history_file = tmp_path / "history.json"
        
        contribution = Contribution(
            repository="user/repo",
            issue_number=1,
            issue_title="Test",
            issue_url="https://github.com/user/repo/issues/1",
            contribution_type="pr",
            status="open",
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
        )
        
        tracker.save_contribution_history([contribution])
        
        assert tracker.history_file.exists()
        with open(tracker.history_file) as f:
            data = json.load(f)
            assert "contributions" in data
            assert len(data["contributions"]) == 1
            assert data["contributions"][0]["repository"] == "user/repo"

    def test_get_contribution_stats_empty(self, sample_config_object, tmp_path: Path) -> None:
        """Test getting contribution stats with no contributions."""
        tracker = ContributionTracker(sample_config_object, None)
        tracker.history_file = tmp_path / "history.json"
        tracker.history_file.write_text('{"contributions": []}')
        
        stats = tracker.get_contribution_stats()
        assert stats.total_contributions == 0
        assert stats.average_impact_score == 0.0

    def test_get_contribution_stats_with_data(self, sample_config_object, tmp_path: Path) -> None:
        """Test getting contribution stats with contributions."""
        tracker = ContributionTracker(sample_config_object, None)
        tracker.history_file = tmp_path / "history.json"
        
        # Save contributions to history file first
        contributions = [
            Contribution(
                repository="user/repo",
                issue_number=1,
                issue_title="Test 1",
                issue_url="https://github.com/user/repo/issues/1",
                contribution_type="pr",
                status="open",
                created_at="2024-01-01T00:00:00Z",
                updated_at="2024-12-01T00:00:00Z",  # Recent date
                skills_used=["python"],
                impact_score=0.8,
            ),
            Contribution(
                repository="user/repo",
                issue_number=2,
                issue_title="Test 2",
                issue_url="https://github.com/user/repo/issues/2",
                contribution_type="pr",
                status="merged",
                created_at="2024-01-02T00:00:00Z",
                updated_at="2024-12-02T00:00:00Z",  # Recent date
                skills_used=["testing"],
                impact_score=0.6,
            ),
        ]
        tracker.save_contribution_history(contributions)
        
        stats = tracker.get_contribution_stats()
        assert stats.total_contributions == 2
        assert stats.merged_contributions == 1
        assert stats.open_contributions == 1
        assert stats.total_impact_score == 1.4
        assert stats.average_impact_score == 0.7
        assert "python" in stats.skills_developed
        assert "testing" in stats.skills_developed


class TestCreateContributionTracker:
    """Test create_contribution_tracker function."""

    def test_create_contribution_tracker(self, sample_config_object) -> None:
        """Test creating a contribution tracker."""
        tracker = create_contribution_tracker(sample_config_object, None)
        assert isinstance(tracker, ContributionTracker)
        assert tracker.config == sample_config_object

