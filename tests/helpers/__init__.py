"""Test helper utilities for GitCo tests.

This package provides helper functions and utilities to reduce code duplication
and improve test consistency across the test suite.
"""

from .git_helpers import (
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

__all__ = [
    # Git repository creation
    "create_test_git_repo",
    "create_test_repo_with_commits",
    "create_test_repo_with_branches",
    "create_test_repo_with_remotes",
    # Git operations
    "add_test_remote",
    "remove_test_remote",
    "create_test_commit",
    "create_test_branch",
    "checkout_branch",
    "create_test_file",
    "setup_upstream_remote",
    # Git status and queries
    "get_repo_status",
    "get_current_branch",
    "get_remotes",
    "has_uncommitted_changes",
    "is_git_repository",
    # Stash operations
    "stash_changes",
    "restore_stash",
]
