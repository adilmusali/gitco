"""Helper functions for creating and managing test Git repositories.

This module provides utilities for creating test Git repositories, setting up
remotes, creating commits, branches, and other common Git operations needed
for testing.
"""

import subprocess
from pathlib import Path
from typing import Any, Optional

from gitco.utils.exception import GitOperationError


def create_test_git_repo(
    path: Path,
    initial_commit: bool = True,
    branch: str = "main",
    user_name: str = "Test User",
    user_email: str = "test@example.com",
) -> Path:
    """Create a test Git repository.

    Args:
        path: Path where the repository should be created
        initial_commit: Whether to create an initial commit
        branch: Branch name to create (default: "main")
        user_name: Git user name for commits
        user_email: Git user email for commits

    Returns:
        Path to the created repository

    Raises:
        GitOperationError: If repository creation fails
    """
    try:
        # Create directory if it doesn't exist
        path = Path(path).resolve()
        path.mkdir(parents=True, exist_ok=True)

        # Initialize Git repository
        result = subprocess.run(
            ["git", "init", "-b", branch],
            cwd=path,
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode != 0:
            raise GitOperationError(f"Failed to initialize Git repo: {result.stderr}")

        # Configure Git user (required for commits)
        subprocess.run(
            ["git", "config", "user.name", user_name],
            cwd=path,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        subprocess.run(
            ["git", "config", "user.email", user_email],
            cwd=path,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

        # Create initial commit if requested
        if initial_commit:
            # Create a README file
            readme_path = path / "README.md"
            readme_path.write_text("# Test Repository\n\nThis is a test repository.", encoding="utf-8")

            subprocess.run(
                ["git", "add", "README.md"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            subprocess.run(
                ["git", "commit", "-m", "Initial commit"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )

        return path

    except subprocess.TimeoutExpired as e:
        raise GitOperationError(f"Git operation timed out: {e}") from e
    except Exception as e:
        raise GitOperationError(f"Failed to create test Git repository: {e}") from e


def add_test_remote(
    repo_path: Path,
    name: str,
    url: str,
    force: bool = False,
) -> bool:
    """Add a remote to a test Git repository.

    Args:
        repo_path: Path to the Git repository
        name: Remote name (e.g., "origin", "upstream")
        url: Remote URL
        force: Whether to force update if remote exists

    Returns:
        True if successful, False otherwise
    """
    try:
        repo_path = Path(repo_path).resolve()

        # Check if remote already exists
        result = subprocess.run(
            ["git", "remote", "get-url", name],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )

        if result.returncode == 0:
            if force:
                # Update existing remote
                subprocess.run(
                    ["git", "remote", "set-url", name, url],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=True,
                )
            else:
                return False  # Remote exists and force is False
        else:
            # Add new remote
            subprocess.run(
                ["git", "remote", "add", name, url],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=10,
                check=True,
            )

        return True

    except subprocess.CalledProcessError:
        return False
    except Exception:
        return False


def remove_test_remote(repo_path: Path, name: str) -> bool:
    """Remove a remote from a test Git repository.

    Args:
        repo_path: Path to the Git repository
        name: Remote name to remove

    Returns:
        True if successful, False otherwise
    """
    try:
        repo_path = Path(repo_path).resolve()

        result = subprocess.run(
            ["git", "remote", "remove", name],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )

        return result.returncode == 0

    except Exception:
        return False


def create_test_commit(
    repo_path: Path,
    message: str,
    files: Optional[dict[str, str]] = None,
    allow_empty: bool = False,
) -> Optional[str]:
    """Create a test commit in a Git repository.

    Args:
        repo_path: Path to the Git repository
        message: Commit message
        files: Dictionary mapping file paths to content (relative to repo_path)
        allow_empty: Whether to allow empty commits

    Returns:
        Commit hash if successful, None otherwise
    """
    try:
        repo_path = Path(repo_path).resolve()

        # Add files if provided
        if files:
            for file_path, content in files.items():
                file_full_path = repo_path / file_path
                file_full_path.parent.mkdir(parents=True, exist_ok=True)
                file_full_path.write_text(content, encoding="utf-8")
                subprocess.run(
                    ["git", "add", file_path],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )

        # Create commit
        commit_args = ["git", "commit", "-m", message]
        if allow_empty:
            commit_args.append("--allow-empty")

        result = subprocess.run(
            commit_args,
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )

        if result.returncode != 0:
            return None

        # Get commit hash
        hash_result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )

        if hash_result.returncode == 0:
            return hash_result.stdout.strip()

        return None

    except Exception:
        return None


def create_test_branch(repo_path: Path, branch_name: str, checkout: bool = True) -> bool:
    """Create a test branch in a Git repository.

    Args:
        repo_path: Path to the Git repository
        branch_name: Name of the branch to create
        checkout: Whether to checkout the branch after creating it

    Returns:
        True if successful, False otherwise
    """
    try:
        repo_path = Path(repo_path).resolve()

        if checkout:
            result = subprocess.run(
                ["git", "checkout", "-b", branch_name],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=10,
            )
        else:
            result = subprocess.run(
                ["git", "branch", branch_name],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=10,
            )

        return result.returncode == 0

    except Exception:
        return False


def checkout_branch(repo_path: Path, branch_name: str) -> bool:
    """Checkout a branch in a Git repository.

    Args:
        repo_path: Path to the Git repository
        branch_name: Name of the branch to checkout

    Returns:
        True if successful, False otherwise
    """
    try:
        repo_path = Path(repo_path).resolve()

        result = subprocess.run(
            ["git", "checkout", branch_name],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )

        return result.returncode == 0

    except Exception:
        return False


def get_repo_status(repo_path: Path) -> dict[str, Any]:
    """Get Git repository status information.

    Args:
        repo_path: Path to the Git repository

    Returns:
        Dictionary with status information including:
        - is_git_repo: Whether it's a valid Git repository
        - current_branch: Current branch name
        - remotes: Dictionary of remote names to URLs
        - has_uncommitted_changes: Whether there are uncommitted changes
        - commit_count: Number of commits
    """
    status: dict[str, Any] = {
        "is_git_repo": False,
        "current_branch": None,
        "remotes": {},
        "has_uncommitted_changes": False,
        "commit_count": 0,
    }

    try:
        repo_path = Path(repo_path).resolve()

        # Check if it's a Git repository
        git_dir = repo_path / ".git"
        if not git_dir.exists():
            return status

        status["is_git_repo"] = True

        # Get current branch
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            status["current_branch"] = result.stdout.strip()

        # Get remotes
        result = subprocess.run(
            ["git", "remote", "-v"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            for line in result.stdout.strip().split("\n"):
                if line:
                    parts = line.split()
                    if len(parts) >= 2:
                        remote_name = parts[0]
                        remote_url = parts[1]
                        status["remotes"][remote_name] = remote_url

        # Check for uncommitted changes
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            status["has_uncommitted_changes"] = bool(result.stdout.strip())

        # Get commit count
        result = subprocess.run(
            ["git", "rev-list", "--count", "HEAD"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            try:
                status["commit_count"] = int(result.stdout.strip())
            except ValueError:
                pass

    except Exception:
        pass

    return status


def has_uncommitted_changes(repo_path: Path) -> bool:
    """Check if repository has uncommitted changes.

    Args:
        repo_path: Path to the Git repository

    Returns:
        True if there are uncommitted changes, False otherwise
    """
    try:
        repo_path = Path(repo_path).resolve()

        result = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )

        return bool(result.stdout.strip())

    except Exception:
        return False


def setup_upstream_remote(
    repo_path: Path,
    upstream_url: str,
    fork_url: Optional[str] = None,
) -> bool:
    """Set up upstream remote for testing.

    Args:
        repo_path: Path to the Git repository
        upstream_url: URL of the upstream repository
        fork_url: Optional URL of the fork (added as "origin")

    Returns:
        True if successful, False otherwise
    """
    try:
        repo_path = Path(repo_path).resolve()

        # Add fork as origin if provided
        if fork_url:
            add_test_remote(repo_path, "origin", fork_url, force=True)

        # Add upstream remote
        return add_test_remote(repo_path, "upstream", upstream_url, force=True)

    except Exception:
        return False


def create_test_file(repo_path: Path, file_path: str, content: str) -> Path:
    """Create a test file in a Git repository.

    Args:
        repo_path: Path to the Git repository
        file_path: Relative path to the file
        content: File content

    Returns:
        Path to the created file
    """
    repo_path = Path(repo_path).resolve()
    file_full_path = repo_path / file_path
    file_full_path.parent.mkdir(parents=True, exist_ok=True)
    file_full_path.write_text(content, encoding="utf-8")
    return file_full_path


def get_current_branch(repo_path: Path) -> Optional[str]:
    """Get the current branch name.

    Args:
        repo_path: Path to the Git repository

    Returns:
        Current branch name or None if not a Git repo
    """
    try:
        repo_path = Path(repo_path).resolve()

        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )

        if result.returncode == 0:
            return result.stdout.strip()

        return None

    except Exception:
        return None


def get_remotes(repo_path: Path) -> dict[str, str]:
    """Get all remotes for a Git repository.

    Args:
        repo_path: Path to the Git repository

    Returns:
        Dictionary mapping remote names to URLs
    """
    remotes: dict[str, str] = {}

    try:
        repo_path = Path(repo_path).resolve()

        result = subprocess.run(
            ["git", "remote", "-v"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )

        if result.returncode == 0:
            for line in result.stdout.strip().split("\n"):
                if line:
                    parts = line.split()
                    if len(parts) >= 2:
                        remote_name = parts[0]
                        remote_url = parts[1]
                        # Only store first occurrence (fetch URL)
                        if remote_name not in remotes:
                            remotes[remote_name] = remote_url

    except Exception:
        pass

    return remotes


def stash_changes(repo_path: Path, message: Optional[str] = None) -> Optional[str]:
    """Stash changes in a Git repository.

    Args:
        repo_path: Path to the Git repository
        message: Optional stash message

    Returns:
        Stash reference (e.g., "stash@{0}") or None if failed
    """
    try:
        repo_path = Path(repo_path).resolve()

        stash_args = ["git", "stash", "push"]
        if message:
            stash_args.extend(["-m", message])

        result = subprocess.run(
            stash_args,
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )

        if result.returncode == 0:
            # Get the stash reference
            list_result = subprocess.run(
                ["git", "stash", "list", "--format=%gd"],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if list_result.returncode == 0 and list_result.stdout.strip():
                return list_result.stdout.strip().split("\n")[0]

        return None

    except Exception:
        return None


def restore_stash(repo_path: Path, stash_ref: str = "stash@{0}") -> bool:
    """Restore a stash in a Git repository.

    Args:
        repo_path: Path to the Git repository
        stash_ref: Stash reference (default: "stash@{0}")

    Returns:
        True if successful, False otherwise
    """
    try:
        repo_path = Path(repo_path).resolve()

        result = subprocess.run(
            ["git", "stash", "apply", stash_ref],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
        )

        return result.returncode == 0

    except Exception:
        return False


def create_test_repo_with_commits(
    path: Path,
    commit_count: int = 3,
    branch: str = "main",
) -> Path:
    """Create a test Git repository with multiple commits.

    Args:
        path: Path where the repository should be created
        commit_count: Number of commits to create
        branch: Branch name

    Returns:
        Path to the created repository
    """
    repo_path = create_test_git_repo(path, initial_commit=True, branch=branch)

    # Create additional commits
    for i in range(1, commit_count):
        files = {f"file_{i}.txt": f"Content of file {i}\n"}
        create_test_commit(repo_path, f"Commit {i}", files=files)

    return repo_path


def create_test_repo_with_branches(
    path: Path,
    branches: list[str],
    initial_branch: str = "main",
) -> Path:
    """Create a test Git repository with multiple branches.

    Args:
        path: Path where the repository should be created
        branches: List of branch names to create
        initial_branch: Initial branch name

    Returns:
        Path to the created repository
    """
    repo_path = create_test_git_repo(path, initial_commit=True, branch=initial_branch)

    # Create additional branches
    for branch_name in branches:
        if branch_name != initial_branch:
            create_test_branch(repo_path, branch_name, checkout=False)

    return repo_path


def create_test_repo_with_remotes(
    path: Path,
    remotes: dict[str, str],
    branch: str = "main",
) -> Path:
    """Create a test Git repository with remotes configured.

    Args:
        path: Path where the repository should be created
        remotes: Dictionary mapping remote names to URLs
        branch: Branch name

    Returns:
        Path to the created repository
    """
    repo_path = create_test_git_repo(path, initial_commit=True, branch=branch)

    # Add remotes
    for remote_name, remote_url in remotes.items():
        add_test_remote(repo_path, remote_name, remote_url)

    return repo_path


def is_git_repository(path: Path) -> bool:
    """Check if a path is a valid Git repository.

    Args:
        path: Path to check

    Returns:
        True if it's a Git repository, False otherwise
    """
    try:
        path = Path(path).resolve()
        git_dir = path / ".git"

        if not git_dir.exists():
            return False

        # Verify it's a valid Git repo by checking for HEAD
        result = subprocess.run(
            ["git", "rev-parse", "--git-dir"],
            cwd=path,
            capture_output=True,
            text=True,
            timeout=10,
        )

        return result.returncode == 0

    except Exception:
        return False

