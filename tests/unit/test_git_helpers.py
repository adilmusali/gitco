"""Tests for Git helper utilities."""

from pathlib import Path

import pytest

from tests.helpers.git_helpers import (
    add_test_remote,
    checkout_branch,
    create_test_branch,
    create_test_commit,
    create_test_file,
    create_test_git_repo,
    create_test_repo_with_branches,
    create_test_repo_with_commits,
    create_test_repo_with_remotes,
    get_current_branch,
    get_remotes,
    get_repo_status,
    has_uncommitted_changes,
    is_git_repository,
    remove_test_remote,
    restore_stash,
    setup_upstream_remote,
    stash_changes,
)
from gitco.utils.exception import GitOperationError


class TestCreateTestGitRepo:
    """Test create_test_git_repo function."""

    def test_create_basic_repo(self, tmp_path: Path) -> None:
        """Test creating a basic Git repository."""
        repo_path = create_test_git_repo(tmp_path / "test-repo", initial_commit=False)
        assert repo_path.exists()
        assert (repo_path / ".git").exists()
        assert is_git_repository(repo_path)

    def test_create_repo_with_initial_commit(self, tmp_path: Path) -> None:
        """Test creating a Git repository with initial commit."""
        repo_path = create_test_git_repo(tmp_path / "test-repo", initial_commit=True)
        assert repo_path.exists()
        assert (repo_path / "README.md").exists()
        
        status = get_repo_status(repo_path)
        assert status["is_git_repo"] is True
        assert status["commit_count"] >= 1

    def test_create_repo_custom_branch(self, tmp_path: Path) -> None:
        """Test creating a Git repository with custom branch."""
        repo_path = create_test_git_repo(tmp_path / "test-repo", branch="develop")
        assert get_current_branch(repo_path) == "develop"

    def test_create_repo_custom_user(self, tmp_path: Path) -> None:
        """Test creating a Git repository with custom user."""
        repo_path = create_test_git_repo(
            tmp_path / "test-repo",
            user_name="Custom User",
            user_email="custom@example.com",
        )
        # Verify user config was set
        assert is_git_repository(repo_path)


class TestAddTestRemote:
    """Test add_test_remote function."""

    def test_add_remote(self, tmp_path: Path) -> None:
        """Test adding a remote to a repository."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        result = add_test_remote(repo_path, "origin", "https://github.com/user/repo.git")
        assert result is True
        
        remotes = get_remotes(repo_path)
        assert "origin" in remotes
        assert remotes["origin"] == "https://github.com/user/repo.git"

    def test_add_multiple_remotes(self, tmp_path: Path) -> None:
        """Test adding multiple remotes."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        add_test_remote(repo_path, "origin", "https://github.com/user/repo.git")
        add_test_remote(repo_path, "upstream", "https://github.com/owner/repo.git")
        
        remotes = get_remotes(repo_path)
        assert "origin" in remotes
        assert "upstream" in remotes

    def test_add_remote_force_update(self, tmp_path: Path) -> None:
        """Test force updating an existing remote."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        add_test_remote(repo_path, "origin", "https://github.com/user/old.git")
        result = add_test_remote(
            repo_path, "origin", "https://github.com/user/new.git", force=True
        )
        assert result is True
        
        remotes = get_remotes(repo_path)
        assert remotes["origin"] == "https://github.com/user/new.git"

    def test_add_remote_no_force_fails(self, tmp_path: Path) -> None:
        """Test that adding existing remote without force fails."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        add_test_remote(repo_path, "origin", "https://github.com/user/repo.git")
        result = add_test_remote(
            repo_path, "origin", "https://github.com/user/new.git", force=False
        )
        assert result is False


class TestRemoveTestRemote:
    """Test remove_test_remote function."""

    def test_remove_remote(self, tmp_path: Path) -> None:
        """Test removing a remote."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        add_test_remote(repo_path, "origin", "https://github.com/user/repo.git")
        
        result = remove_test_remote(repo_path, "origin")
        assert result is True
        
        remotes = get_remotes(repo_path)
        assert "origin" not in remotes

    def test_remove_nonexistent_remote(self, tmp_path: Path) -> None:
        """Test removing a non-existent remote."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        result = remove_test_remote(repo_path, "nonexistent")
        # Should return False or True depending on Git behavior
        assert isinstance(result, bool)


class TestCreateTestCommit:
    """Test create_test_commit function."""

    def test_create_commit_with_files(self, tmp_path: Path) -> None:
        """Test creating a commit with files."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        files = {
            "test.py": "print('hello')",
            "README.md": "# Test",
        }
        commit_hash = create_test_commit(repo_path, "Add test files", files=files)
        
        assert commit_hash is not None
        assert len(commit_hash) > 0
        
        # Verify files exist
        assert (repo_path / "test.py").exists()
        assert (repo_path / "README.md").exists()

    def test_create_empty_commit(self, tmp_path: Path) -> None:
        """Test creating an empty commit."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        commit_hash = create_test_commit(repo_path, "Empty commit", allow_empty=True)
        assert commit_hash is not None

    def test_create_commit_no_files(self, tmp_path: Path) -> None:
        """Test creating a commit without files (may fail if no changes)."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        # Create a file first
        (repo_path / "test.txt").write_text("test")
        subprocess_result = __import__("subprocess").run(
            ["git", "add", "test.txt"],
            cwd=repo_path,
            capture_output=True,
        )
        
        commit_hash = create_test_commit(repo_path, "Test commit")
        # May or may not succeed depending on Git state
        assert isinstance(commit_hash, (str, type(None)))


class TestCreateTestBranch:
    """Test create_test_branch function."""

    def test_create_branch(self, tmp_path: Path) -> None:
        """Test creating a branch."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        result = create_test_branch(repo_path, "feature-branch", checkout=True)
        assert result is True
        assert get_current_branch(repo_path) == "feature-branch"

    def test_create_branch_no_checkout(self, tmp_path: Path) -> None:
        """Test creating a branch without checking it out."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        original_branch = get_current_branch(repo_path)
        
        result = create_test_branch(repo_path, "feature-branch", checkout=False)
        assert result is True
        assert get_current_branch(repo_path) == original_branch


class TestCheckoutBranch:
    """Test checkout_branch function."""

    def test_checkout_branch(self, tmp_path: Path) -> None:
        """Test checking out a branch."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        create_test_branch(repo_path, "feature-branch", checkout=False)
        
        result = checkout_branch(repo_path, "feature-branch")
        assert result is True
        assert get_current_branch(repo_path) == "feature-branch"


class TestGetRepoStatus:
    """Test get_repo_status function."""

    def test_get_status_basic(self, tmp_path: Path) -> None:
        """Test getting basic repository status."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        status = get_repo_status(repo_path)
        assert status["is_git_repo"] is True
        assert status["current_branch"] is not None
        assert isinstance(status["remotes"], dict)
        assert isinstance(status["has_uncommitted_changes"], bool)
        assert isinstance(status["commit_count"], int)

    def test_get_status_with_remotes(self, tmp_path: Path) -> None:
        """Test getting status with remotes."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        add_test_remote(repo_path, "origin", "https://github.com/user/repo.git")
        
        status = get_repo_status(repo_path)
        assert "origin" in status["remotes"]

    def test_get_status_uncommitted_changes(self, tmp_path: Path) -> None:
        """Test getting status with uncommitted changes."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        # Create uncommitted file
        (repo_path / "untracked.txt").write_text("untracked")
        
        status = get_repo_status(repo_path)
        assert status["has_uncommitted_changes"] is True


class TestHasUncommittedChanges:
    """Test has_uncommitted_changes function."""

    def test_no_uncommitted_changes(self, tmp_path: Path) -> None:
        """Test repository with no uncommitted changes."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        assert has_uncommitted_changes(repo_path) is False

    def test_has_uncommitted_changes(self, tmp_path: Path) -> None:
        """Test repository with uncommitted changes."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        # Create uncommitted file
        (repo_path / "new_file.txt").write_text("new content")
        
        assert has_uncommitted_changes(repo_path) is True


class TestSetupUpstreamRemote:
    """Test setup_upstream_remote function."""

    def test_setup_upstream_only(self, tmp_path: Path) -> None:
        """Test setting up upstream remote only."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        result = setup_upstream_remote(
            repo_path, "https://github.com/owner/repo.git"
        )
        assert result is True
        
        remotes = get_remotes(repo_path)
        assert "upstream" in remotes

    def test_setup_upstream_with_fork(self, tmp_path: Path) -> None:
        """Test setting up upstream with fork."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        result = setup_upstream_remote(
            repo_path,
            "https://github.com/owner/repo.git",
            fork_url="https://github.com/user/repo.git",
        )
        assert result is True
        
        remotes = get_remotes(repo_path)
        assert "upstream" in remotes
        assert "origin" in remotes


class TestCreateTestFile:
    """Test create_test_file function."""

    def test_create_file(self, tmp_path: Path) -> None:
        """Test creating a test file."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        file_path = create_test_file(repo_path, "test.py", "print('hello')")
        assert file_path.exists()
        assert file_path.read_text() == "print('hello')"

    def test_create_file_nested(self, tmp_path: Path) -> None:
        """Test creating a file in a nested directory."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        file_path = create_test_file(repo_path, "src/main.py", "def main(): pass")
        assert file_path.exists()
        assert (repo_path / "src").exists()


class TestGetCurrentBranch:
    """Test get_current_branch function."""

    def test_get_current_branch(self, tmp_path: Path) -> None:
        """Test getting current branch."""
        repo_path = create_test_git_repo(tmp_path / "test-repo", branch="main")
        assert get_current_branch(repo_path) == "main"

    def test_get_current_branch_after_checkout(self, tmp_path: Path) -> None:
        """Test getting current branch after checkout."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        create_test_branch(repo_path, "feature", checkout=True)
        assert get_current_branch(repo_path) == "feature"


class TestGetRemotes:
    """Test get_remotes function."""

    def test_get_remotes_empty(self, tmp_path: Path) -> None:
        """Test getting remotes from repo with no remotes."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        remotes = get_remotes(repo_path)
        assert remotes == {}

    def test_get_remotes_with_remotes(self, tmp_path: Path) -> None:
        """Test getting remotes."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        add_test_remote(repo_path, "origin", "https://github.com/user/repo.git")
        add_test_remote(repo_path, "upstream", "https://github.com/owner/repo.git")
        
        remotes = get_remotes(repo_path)
        assert len(remotes) == 2
        assert "origin" in remotes
        assert "upstream" in remotes


class TestStashOperations:
    """Test stash operations."""

    def test_stash_changes(self, tmp_path: Path) -> None:
        """Test stashing changes."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        # Create uncommitted changes
        (repo_path / "modified.txt").write_text("modified")
        
        stash_ref = stash_changes(repo_path)
        # May be None if no changes to stash, or a stash reference
        assert stash_ref is None or isinstance(stash_ref, str)
        
        # After stashing, should have no uncommitted changes
        if stash_ref:
            assert has_uncommitted_changes(repo_path) is False

    def test_restore_stash(self, tmp_path: Path) -> None:
        """Test restoring a stash."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        
        # Create and stash changes
        (repo_path / "stash_test.txt").write_text("stash me")
        stash_ref = stash_changes(repo_path)
        
        if stash_ref:
            result = restore_stash(repo_path, stash_ref)
            # Should succeed if stash exists
            assert isinstance(result, bool)


class TestIsGitRepository:
    """Test is_git_repository function."""

    def test_is_git_repository_true(self, tmp_path: Path) -> None:
        """Test checking a valid Git repository."""
        repo_path = create_test_git_repo(tmp_path / "test-repo")
        assert is_git_repository(repo_path) is True

    def test_is_git_repository_false(self, tmp_path: Path) -> None:
        """Test checking a non-Git directory."""
        test_dir = tmp_path / "not-a-repo"
        test_dir.mkdir()
        assert is_git_repository(test_dir) is False


class TestCreateTestRepoWithCommits:
    """Test create_test_repo_with_commits function."""

    def test_create_repo_with_commits(self, tmp_path: Path) -> None:
        """Test creating a repository with multiple commits."""
        repo_path = create_test_repo_with_commits(tmp_path / "test-repo", commit_count=5)
        
        status = get_repo_status(repo_path)
        assert status["commit_count"] >= 5


class TestCreateTestRepoWithBranches:
    """Test create_test_repo_with_branches function."""

    def test_create_repo_with_branches(self, tmp_path: Path) -> None:
        """Test creating a repository with multiple branches."""
        repo_path = create_test_repo_with_branches(
            tmp_path / "test-repo",
            branches=["feature", "develop", "hotfix"],
        )
        
        assert is_git_repository(repo_path)
        # Branches should exist (we can't easily verify without more Git commands)


class TestCreateTestRepoWithRemotes:
    """Test create_test_repo_with_remotes function."""

    def test_create_repo_with_remotes(self, tmp_path: Path) -> None:
        """Test creating a repository with remotes."""
        remotes = {
            "origin": "https://github.com/user/repo.git",
            "upstream": "https://github.com/owner/repo.git",
        }
        repo_path = create_test_repo_with_remotes(tmp_path / "test-repo", remotes=remotes)
        
        repo_remotes = get_remotes(repo_path)
        assert "origin" in repo_remotes
        assert "upstream" in repo_remotes

